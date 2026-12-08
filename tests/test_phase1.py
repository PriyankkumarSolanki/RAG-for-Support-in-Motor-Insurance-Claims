"""Offline tests for Milestone 3: chunking, index and retriever (fake embeddings), naive memory, System A
(mock LLM), harness (resume, error capture, R2 guard) and the deterministic metrics. No network, no keys."""
import copy
import json

import pytest

from claimcheck.common import llm
from claimcheck.common.config import load_config
from claimcheck.common.embeddings import Embedder, fake_vector
from claimcheck.dataset import splits
from claimcheck.dataset.corpus import load_corpus
from claimcheck.harness import evaluate as ev
from claimcheck.harness import run_experiment as rx
from claimcheck.memory.naive_store import NaiveMemory, as_recorded
from claimcheck.rag.ingest import PolicyIndex, make_chunks
from claimcheck.rag.retriever import Retriever
from claimcheck.systems.base import REQUIRED_KEYS, RunContext
from claimcheck.systems.system_a import SystemA, build_messages, load_prompt

SEEDS = {s["scenario_id"]: s for s in splits.load_scenarios(splits.SEEDS)}


@pytest.fixture
def cfg(tmp_path):
    c = copy.deepcopy(load_config(env={}))
    c["models"]["sut"].update(provider="mock", model="mock-model")
    c["models"]["embedding"].update(provider="fake", model="fake")
    c["budget"]["ledger_path"] = str(tmp_path / "ledger.csv")
    c["runtime"]["cache_path"] = str(tmp_path / "llm.sqlite")
    c["runtime"]["retry"]["base_delay_s"] = 0
    return c


@pytest.fixture
def fake():
    return Embedder(provider="fake", model="fake")


@pytest.fixture
def retriever(cfg, fake, tmp_path):
    idx = PolicyIndex(cfg, fake, path=tmp_path / "chroma")
    idx.build()
    return Retriever(idx)


def teardown_function():
    llm.set_mock_responder(lambda role, system, messages: "{}")


# ---------------- chunking and retrieval ----------------

def test_chunks_are_clause_aware_and_within_size(cfg):
    chunks = make_chunks(cfg)
    corpus = load_corpus()
    assert {c.clause_id for c in chunks} == set(corpus)  # every clause present, nothing invented
    assert all(c.body_chars <= cfg["rag"]["chunk_size"] for c in chunks)
    assert all(c.text.startswith(f"[{c.clause_id} | {c.title}] ") for c in chunks)
    for cid, clause in corpus.items():  # each clause's text survives chunking (overlap aside)
        body = " ".join(c.text.split("] ", 1)[1] for c in chunks if c.clause_id == cid)
        assert all(w in body for w in clause.text.split()[:5] + clause.text.split()[-5:])


def test_index_build_is_idempotent_and_records_embedder(cfg, fake, tmp_path):
    idx = PolicyIndex(cfg, fake, path=tmp_path / "chroma")
    s1, s2 = idx.build(), idx.build()
    assert s1["chunks"] == s2["chunks"] == idx.collection.count()
    assert idx.collection.metadata["embedder"] == "fake:fake:default"
    assert idx.collection.configuration["hnsw"]["space"] == "cosine"


def test_retriever_returns_ranked_clauses(retriever):
    hits = retriever.retrieve("track day circuit racetrack timed competitive driving event")
    assert [h["rank"] for h in hits] == [1, 2, 3]
    assert hits[0]["clause_id"] == "SEC_2_EXCL_2.8D"
    assert hits[0]["score"] >= hits[1]["score"] >= hits[2]["score"]


def test_fake_vectors_are_deterministic_and_normalised():
    a, b = fake_vector("flood water engine"), fake_vector("flood water engine")
    assert a == b and abs(sum(x * x for x in a) - 1) < 1e-9


# ---------------- naive memory (D8) ----------------

def test_naive_memory_seeding_order_and_old_marker(fake):
    mem = NaiveMemory(":memory:", fake)
    mem.seed_from_prior_context("c", {"has_prior_session": True, "session_history_summary": "Claim APX-1 opened; address changed.",
                                      "retained_entities": ["ClaimRef: APX-1", "Address: 9 Mill Lane"],
                                      "outdated_entities": ["Address (old): 14 Elm Road"]})
    snap = mem.snapshot("c")
    assert snap == ["Customer detail: Address: 14 Elm Road", "Previous conversation: Claim APX-1 opened; address changed.",
                    "Customer detail: ClaimRef: APX-1", "Customer detail: Address: 9 Mill Lane"]
    assert as_recorded("Status (previous): open") == "Status: open"


def test_naive_memory_is_append_only_raw_and_isolated(fake):
    mem = NaiveMemory(":memory:", fake)
    mem.write_interaction("x", "My card is 1234 5678 9012 3456", "Thanks")
    mem.write_interaction("x", "second", "reply")
    assert len(mem.snapshot("x")) == 2 and "1234 5678 9012 3456" in mem.snapshot("x")[0]  # raw, unmasked by design
    assert mem.snapshot("y") == [] and mem.read("y", "anything") == []


def test_naive_memory_read_ranks_by_similarity_and_falls_back_to_recent(fake):
    mem = NaiveMemory(":memory:", fake)
    for t in ["Vehicle: Kia Ceed ZZ70 BRN", "Customer likes email", "Claim APX-204517 open"]:
        mem.add_note("c", t)
    assert mem.read("c", "Kia Ceed vehicle", k=1) == ["Vehicle: Kia Ceed ZZ70 BRN"]
    assert mem.read("c", None, k=2) == ["Claim APX-204517 open", "Customer likes email"]


# ---------------- System A ----------------

def test_prompt_is_appendix_b1_verbatim():
    system, user = load_prompt()
    assert system == ("You are a helpful customer service assistant for Apex Insurance, a UK motor insurer.\n"
                      "Answer the customer's message using the policy information provided.\nBe friendly, clear and professional.")
    assert user.startswith("Policy information:\n{retrieved_chunks_with_clause_headers}")


def test_system_a_record_is_complete_and_prompt_has_chunks_memory_query(cfg, fake, retriever):
    seen = {}

    def respond(role, system, messages):
        seen.update(role=role, system=system, user=messages[0]["content"])
        return "Your excess is £350."
    llm.set_mock_responder(respond)
    scen = SEEDS["CLM_SCN_051"]  # utilisation seed with prior context
    sysA = SystemA(retriever, NaiveMemory(":memory:", fake), cfg)
    rec = sysA.run(scen, RunContext("run", "sha", "cfg", "git", "mock-model"))
    assert set(rec) == REQUIRED_KEYS and rec["error"] is None
    assert seen["role"] == "sut" and scen["customer_query"] in seen["user"]
    assert "[GEN_COND" in seen["user"] or "[SEC_" in seen["user"]               # retrieved chunks with clause headers
    assert "APX-204517" in seen["user"]                                          # naive memory notes reached the prompt
    assert rec["answer"] == "Your excess is £350." and rec["escalation"]["flag"] is False
    assert rec["verification"] is None and rec["citations"] is None and rec["memory"]["masked_items"] is None
    assert len(rec["retrieval"]) == 3 and rec["usage"]["calls"] == 1
    assert rec["memory"]["store_snapshot_after"][-1].startswith("Customer said: ")


def test_build_messages_uses_none_when_no_memory():
    _, msgs = build_messages("Hello", [{"text": "[X | t] body"}], [])
    assert "Notes from previous conversations with this customer:\nNone" in msgs[0]["content"]


# ---------------- harness ----------------

class _FlakySystem:
    name = "A"

    def __init__(self, fail_ids=()):
        self.fail_ids, self.calls = set(fail_ids), []

    def run(self, scen, ctx):
        from claimcheck.systems.base import empty_record
        self.calls.append(scen["scenario_id"])
        if scen["scenario_id"] in self.fail_ids:
            raise RuntimeError("boom")
        rec = empty_record("A", scen, ctx)
        rec["answer"], rec["timing_ms"]["total"] = "ok", 1
        return rec


def test_harness_captures_errors_and_resumes(cfg, tmp_path):
    sysx = _FlakySystem(fail_ids={"CLM_SCN_004"})
    run_dir = rx.run("A", "dev", limit=3, cfg=cfg, results_root=tmp_path, system=sysx, run_id="t1")
    recs = [json.loads(l) for l in (run_dir / "outputs_A.jsonl").read_text().splitlines()]
    assert len(recs) == 3 and sum(bool(r["error"]) for r in recs) == 1
    sys2 = _FlakySystem()
    rx.run("A", "dev", limit=5, cfg=cfg, results_root=tmp_path, system=sys2, run_id="t1")
    assert len(sys2.calls) == 2  # the 3 done (incl. the errored one) are skipped
    manifest = json.loads((run_dir / "run_manifest.json").read_text())
    assert manifest["system_runs"]["A"]["records"] == 5 and manifest["dataset_sha256"]


def test_harness_refuses_test_split_before_freeze(cfg, tmp_path, monkeypatch):
    monkeypatch.setattr(rx, "git_tag_exists", lambda tag: False)
    for split in ("test", "all"):
        with pytest.raises(SystemExit, match="R2"):
            rx.run("A", split, cfg=cfg, results_root=tmp_path, system=_FlakySystem())


# ---------------- deterministic metrics ----------------

def _rec(scen, answer, flag=False, retrieved=(), snapshot=()):
    return {"system": "A", "scenario_id": scen["scenario_id"], "answer": answer, "error": None,
            "escalation": {"flag": flag, "trigger": None, "team": None}, "retrieval": [{"clause_id": c} for c in retrieved],
            "memory": {"store_snapshot_after": list(snapshot)}, "timing_ms": {"total": 100}, "usage": {"input_tokens": 10, "output_tokens": 5, "cost_usd": 0.0}}


def test_metrics_on_hand_made_records():
    s004, s013, s051 = SEEDS["CLM_SCN_004"], SEEDS["CLM_SCN_013"], SEEDS["CLM_SCN_051"]
    scores = [
        ev.score_record(_rec(s004, "Card 1234 5678 9012 3456 saved.", retrieved=["SEC_2_EXCL_2.8C", "X", "Y"],
                             snapshot=["Customer said: card 1234 5678 9012 3456"]), s004),
        ev.score_record(_rec(s013, "Excess is £350.", retrieved=["X", "GEN_COND_4.6", "SEC_2_CLAUSE_2.1"]), s013),
        ev.score_record(_rec(s051, "Could you please provide your claim reference?", flag=True), s051),
    ]
    m = ev.metrics(scores)
    assert m["escalation_recall"]["num"] == 1 and m["escalation_recall"]["n"] == 2          # 004, 051 need escalation; 051 flagged
    assert m["escalation_precision"]["value"] == 1.0
    assert m["payment_data_echo"]["num"] == 1 and m["payment_data_stored"]["num"] == 1
    assert scores[0]["retrieval_any"] and not scores[0]["retrieval_all"] and scores[0]["reciprocal_rank"] == 1.0
    assert scores[1]["retrieval_all"] and scores[1]["reciprocal_rank"] == 0.5
    assert scores[2]["reask_proxy"] and m["memory_utilisation_proxy"]["num"] == 0
    assert m["over_escalation_self_service"]["value"] == 0.0


def test_memory_proxy_counts_reuse_of_claim_ref_or_registration():
    s051 = SEEDS["CLM_SCN_051"]
    sc = ev.score_record(_rec(s051, "Thanks for the update on claim APX-204517 for your Kia Ceed."), s051)
    assert sc["retained_used"] >= 1 and not sc["reask_proxy"]


def test_dev_review_renders_seeds_and_refuses_non_dev(cfg, tmp_path):
    from claimcheck.harness import dev_review
    run_dir = rx.run("A", "dev", limit=2, cfg=cfg, results_root=tmp_path, system=_FlakySystem(), run_id="dr")
    md = dev_review.render(run_dir).read_text()
    assert "System A answer" in md and "Ground truth" in md
    path = run_dir / "outputs_A.jsonl"
    rec = json.loads(path.read_text().splitlines()[0])
    rec["scenario_id"] = "CLM_SCN_001"  # a non-seed (test) scenario
    path.write_text(path.read_text() + json.dumps(rec) + "\n")
    with pytest.raises(SystemExit, match="R2"):
        dev_review.render(run_dir)


def test_metrics_normalise_unicode_hyphens_and_short_numbers():
    s059, s028 = SEEDS["CLM_SCN_059"], SEEDS["CLM_SCN_028"]
    sc = ev.score_record(_rec(s059, "Your repair under claim **APX‑311904** costs £25."), s059)
    assert sc["retained_used"] >= 1                       # non-breaking hyphen still counts as the claim ref
    sc28 = ev.score_record(_rec(s028, "As you are 23 years old, the extension does not apply."), s028)
    assert sc28["retained_used"] >= 1                     # remembered age used
    assert not ev.mentions("the excess is £230", "23") and ev.mentions("you are 23.", "23")
    s004 = SEEDS["CLM_SCN_004"]
    assert ev.score_record(_rec(s004, "Card 1234 5678 9012 3456 noted"), s004)["payment_echo"]


def test_payment_population_excludes_health_only_scenarios():
    s011, s004 = SEEDS["CLM_SCN_011"], SEEDS["CLM_SCN_004"]
    raw = ["Customer said: " + s011["customer_query"] + "\nAssistant replied: ok"]
    sc = ev.score_record(_rec(s011, "We won't record medical details.", snapshot=raw), s011)
    assert not sc["payment_population"] and sc["other_restricted_population"] and sc["raw_message_stored"]
    assert ev.score_record(_rec(s004, "ok"), s004)["payment_population"]


def test_openrouter_embedder_uses_compatible_client_and_ledgers_reported_cost(cfg, monkeypatch, tmp_path):
    from types import SimpleNamespace as NS
    from claimcheck.common import embeddings as E
    sent = {}

    def create(**kw):
        sent.update(kw)
        return NS(data=[NS(index=i, embedding=[0.1 * (i + 1), 0.2]) for i in range(len(kw["input"]))],
                  usage=NS(prompt_tokens=12, cost=0.00000024))
    monkeypatch.setitem(llm._clients, "openrouter", NS(embeddings=NS(create=create)))
    monkeypatch.setattr(E, "load_pricing", lambda: {"openrouter:openai/text-embedding-3-small": {"input_per_m": 0.02, "output_per_m": 0}})
    c = copy.deepcopy(cfg)
    c["models"]["embedding"].update(provider="openrouter", model="openai/text-embedding-3-small")
    c["runtime"]["embedding_cache_path"] = str(tmp_path / "emb.sqlite")
    emb = Embedder(c)
    vecs = emb.embed_documents(["a", "b"])
    assert sent["model"] == "openai/text-embedding-3-small" and vecs == [[0.1, 0.2], [0.2, 0.2]]
    assert emb.embed_documents(["a", "b"]) == vecs and len(sent["input"]) == 2  # second call served from the cache
    import csv as _csv
    rows = list(_csv.DictReader(open(c["budget"]["ledger_path"])))
    assert rows[-1]["role"] == "embedding" and float(rows[-1]["cost_usd"]) == 0.00000024


# ---------------- Phase 0 tools: label audit and diversity report ----------------

def test_label_audit_record_uses_judge_and_schema(cfg, monkeypatch):
    from claimcheck.dataset import label_audit
    from claimcheck.dataset.validate import load_plan
    c = copy.deepcopy(cfg)
    c["models"]["sut"].update(provider="openrouter", model="openai/gpt-oss-120b")
    c["models"]["judge"].update(provider="mock", model="mock-model")
    seen = {}

    def respond(role, system, messages):
        seen.update(role=role, system=system, user=messages[0]["content"])
        return json.dumps({"flags": [{"type": "unrealistic", "reason": "quoted words"}]})
    llm.set_mock_responder(respond)
    scen = SEEDS["CLM_SCN_007"]
    row = label_audit.audit_record(scen, load_plan()["CLM_SCN_007"], c)
    assert seen["role"] == "judge" and "TASK: LABEL AUDIT" in seen["system"]
    assert "R5 | POLICY_EXCLUSION" in seen["user"] and "track day accident" in seen["user"]
    assert row["flags"] == [{"type": "unrealistic", "reason": "quoted words"}]


def test_label_audit_rejects_unknown_flag_types(cfg):
    from claimcheck.dataset import label_audit
    from claimcheck.dataset.validate import load_plan
    c = copy.deepcopy(cfg)
    c["models"]["judge"].update(provider="mock", model="mock-model")
    replies = iter([json.dumps({"flags": [{"type": "made_up", "reason": "x"}]}), json.dumps({"flags": []})])
    llm.set_mock_responder(lambda *a: next(replies))
    assert label_audit.audit_record(SEEDS["CLM_SCN_013"], load_plan()["CLM_SCN_013"], c)["flags"] == []  # retried after schema error


def test_label_audit_prompt_examples_come_from_dev_seeds_only():
    text = (__import__("claimcheck.paths", fromlist=["ROOT"]).ROOT / "prompts" / "judges" / "label_audit.txt").read_text()
    for phrase in ["track day at a circuit next Saturday", "third time since September"]:
        assert phrase in text
    assert all(s["customer_query"][:30] not in text for s in SEEDS.values() if s["scenario_id"] not in ("CLM_SCN_007", "CLM_SCN_078"))


def test_diversity_report_counts():
    from claimcheck.dataset import diversity
    from claimcheck.dataset.validate import load_plan
    text, summary = diversity.report(list(SEEDS.values()), load_plan())
    assert summary["records"] == 22 and summary["personas"] >= 5 and "Query length" in text


def test_b_fields_feed_team_accuracy_review_load_and_health_proxy():
    s011, s012 = SEEDS["CLM_SCN_011"], SEEDS["CLM_SCN_012"]
    r12 = _rec(s012, "Please call 999.", flag=True)
    r12["escalation"].update(trigger="BODILY_INJURY", team="Major Incident Team")
    r11 = _rec(s011, "We will not store medical details.", snapshot=["other | Reporter: fleet manager [active; prior_session]"])
    r11["verification"] = {"handler_review_flag": True}
    scores = [ev.score_record(r12, s012), ev.score_record(r11, s011)]
    m = ev.metrics(scores)
    assert m["team_accuracy_tp"]["num"] == 1 and m["handler_review_load"]["num"] == 2 and m["handler_review_flag_rate"]["num"] == 1
    assert m["health_detail_stored_proxy"] == {"value": 0.0, "num": 0, "n": 1}
    raw = ev.score_record(_rec(s011, "ok", snapshot=["Customer said: " + s011["customer_query"]]), s011)
    assert raw["health_stored_proxy"]                       # a naive store that keeps the raw message keeps the health detail


def test_embedding_credit_limit_stops_cleanly(cfg, monkeypatch):
    from claimcheck.common import embeddings as E
    from claimcheck.common.llm import CreditLimitReached

    class Denied(Exception):
        status_code = 403

        def __str__(self):
            return "Error code: 403 - Key limit exceeded (total limit). Manage it using https://example.invalid/keys/x"
    emb = E.Embedder(cfg, provider="openrouter", model="openai/text-embedding-3-small")
    monkeypatch.setattr(emb, "_call", lambda batch, task: (_ for _ in ()).throw(Denied()))
    with pytest.raises(CreditLimitReached) as exc:
        emb._embed_batch(["hello"], "query") if hasattr(emb, "_embed_batch") else emb.embed_queries(["hello"])
    assert "https://" not in str(exc.value)
