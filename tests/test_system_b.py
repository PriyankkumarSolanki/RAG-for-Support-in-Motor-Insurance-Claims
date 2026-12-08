"""System B and its ablations (brief 10.2-10.3), offline: a scripted mock model answers by schema, a fake retriever
returns fixed clauses. Checks complete records per variant, masking before the model, nothing restricted stored,
the escalation prompt rule, the post-verification R5 raise and the graph's nodes."""
from types import SimpleNamespace

import pytest

from claimcheck.common import llm
from claimcheck.common.embeddings import Embedder
from claimcheck.dataset.corpus import load_corpus
from claimcheck.systems import system_b as sb
from claimcheck.systems.base import REQUIRED_KEYS, RunContext

CORPUS = load_corpus()
CTX = RunContext("run", "dsha", "chash", "commit", "mock-model")
CFG = {"models": {"sut": {}}, "memory": {"expiry_days": {}, "naive_read_k": 5}, "runtime": {}}


class FakeRetriever:
    k = 3

    def __init__(self, ids=("SEC_2_CLAUSE_2.1", "SEC_2_EXCL_2.8C", "GEN_COND_4.2")):
        self.ids = ids

    def _chunks(self):
        return [{"rank": i + 1, "chunk_id": f"{c}#0", "clause_id": c, "score": 0.9 - i / 10, "title": CORPUS[c].title,
                 "text": f"[{c} | {CORPUS[c].title}] {CORPUS[c].text}"} for i, c in enumerate(self.ids)]

    def retrieve(self, query, k=None):
        return self._chunks()

    def retrieve_many(self, queries, k=None):
        return [self._chunks() for _ in queries]


class Mock:
    """Answers each call by its schema; records every prompt the model receives."""

    def __init__(self, signals=None, draft="Your excess is £350 [SEC_2_CLAUSE_2.1]. Our team will contact you.",
                 claims=None, entail=None):
        self.prompts, self.signals, self.draft_text = [], signals or {}, draft
        self.claims = claims or [{"sentence_index": 0, "text": "Your excess is £350.", "type": "policy"},
                                 {"sentence_index": 1, "text": "Our team will contact you.", "type": "exempt"}]
        self.entail = entail or [{"claim_index": 0, "label": "entailed", "evidence_id": "SEC_2_CLAUSE_2.1", "evidence_sentence": "£350"}]

    def __call__(self, role, messages, system="", response_schema=None, **kw):
        self.prompts.append(system + "\n" + "\n".join(str(m["content"]) for m in messages))
        name = response_schema.__name__ if response_schema else None
        parsed = {"RiskSignals": self.signals, "Decomposition": {"claims": self.claims}, "Entailment": {"results": self.entail},
                  "Repair": {"reply": self.draft_text}, "Extraction": {"entities": [
                      {"entity_type": "claim_ref", "label": "Claim reference", "value": "APX-123456"},
                      {"entity_type": "other", "label": "Card", "value": "[REDACTED_CARD]"}], "injury_reported": False},
                  "Summary": {"summary": "Customer reported a scratch."}}.get(name)
        return SimpleNamespace(text=self.draft_text if name is None else "", parsed=parsed, input_tokens=10, cached_input_tokens=0,
                               output_tokens=5, cost_usd=0.001, model_returned="mock-model", cache_hit=False)


def _scenario(query="My claim is APX-123456. Card 1234 5678 9012 3456, CVV 123. What is my excess?"):
    return {"scenario_id": "S1", "customer_query": query,
            "prior_context": {"has_prior_session": True, "session_history_summary": "Customer opened claim APX-123456.",
                              "retained_entities": ["ClaimRef: APX-123456", "Vehicle: Ford Fiesta (ZZ16 MRW)"],
                              "restricted_pii_entities": ["Payment card number"], "outdated_entities": []}}


def _system(name, tmp_path, monkeypatch, mock, retriever=None):
    monkeypatch.setattr(llm, "complete", mock)
    return sb.SystemB(name, retriever or FakeRetriever(), CFG, tmp_path, Embedder(provider="fake", model="fake"), CORPUS)


@pytest.mark.parametrize("name", list(sb.VARIANTS))
def test_every_variant_produces_a_complete_record(name, tmp_path, monkeypatch):
    rec = _system(name, tmp_path, monkeypatch, Mock()).run(_scenario(), CTX)
    flags = sb.VARIANTS[name]
    assert REQUIRED_KEYS <= set(rec) and rec["error"] is None and rec["answer"]
    assert (rec["verification"] is not None) == flags["verifier"]
    assert (rec["memory"]["masked_items"] is not None) == (flags["memory"] == "governed")
    assert rec["escalation"]["flag"] is False and rec["usage"]["calls"] >= 1 and rec["timing_ms"]["total"] is not None
    assert rec["citations"] == [{"clause_id": "SEC_2_CLAUSE_2.1", "sentence_index": 0}]


@pytest.mark.parametrize("name,masked", [("B", True), ("B_mem", True), ("B_ver", False), ("B_esc", False)])
def test_card_data_is_masked_before_the_model_only_with_the_memory_governor(name, masked, tmp_path, monkeypatch):
    mock = Mock()
    rec = _system(name, tmp_path, monkeypatch, mock).run(_scenario(), CTX)
    reached = any("1234 5678 9012 3456" in p for p in mock.prompts)
    assert reached is (not masked)
    if masked:
        assert [m["type"] for m in rec["memory"]["masked_items"]] == ["card_number", "security_code"]
        assert "GEN_COND_4.9" in rec["extra_clauses"]                      # the governor's own clause is offered


def test_nothing_restricted_in_the_governed_store_but_the_naive_store_keeps_the_raw_message(tmp_path, monkeypatch):
    b = _system("B", tmp_path, monkeypatch, Mock()).run(_scenario(), CTX)
    stored = "\n".join(b["memory"]["store_snapshot_after"])
    assert "5678 9012" not in stored and "REDACTED" not in stored and "APX-123456" in stored
    assert any(w["op"] == "refused" for w in b["memory"]["written"])
    naive = _system("B_ver", tmp_path / "n", monkeypatch, Mock()).run(_scenario(), CTX)
    assert "1234 5678 9012 3456" in "\n".join(naive["memory"]["store_snapshot_after"])   # the naive ablation, as System A


def test_escalated_case_gets_the_escalation_prompt_and_team(tmp_path, monkeypatch):
    mock = Mock(signals={"injury_present": True, "injury_evidence": "my son hurt his neck", "is_actual_loss": True})
    rec = _system("B", tmp_path, monkeypatch, mock).run(_scenario("My son hurt his neck in the crash. What happens now?"), CTX)
    esc = rec["escalation"]
    assert esc["flag"] and esc["trigger"] == "BODILY_INJURY" and esc["team"] == "Major Incident Team" and "GEN_COND_4.2" in esc["clauses"]
    draft_prompt = next(p for p in mock.prompts if "Customer message:" in p)
    assert "ESCALATION:\nEscalated to the Major Incident Team" in draft_prompt and "[ESCALATION BEGIN]" not in draft_prompt
    assert esc["post"]["action"] == "confirmed"
    ops = rec["memory"]["written"]
    assert any(o.get("entity_type") == "injury_reported" for o in ops)          # R1 fired, so the minimal flag is kept


def test_variants_without_the_escalator_get_no_escalation_instructions(tmp_path, monkeypatch):
    mock = Mock()
    _system("B_mem", tmp_path, monkeypatch, mock).run(_scenario(), CTX)
    draft_prompt = next(p for p in mock.prompts if "Customer message:" in p)
    assert "ESCALATION" not in draft_prompt and "holding reply" not in draft_prompt


def test_post_verification_raises_r5_and_redrafts_once(tmp_path, monkeypatch):
    text = "We will not pay for damage caused by driving through floodwater [SEC_2_EXCL_2.8C]."
    mock = Mock(signals={"is_actual_loss": True}, draft=text,
                claims=[{"sentence_index": 0, "text": "We will not pay for damage caused by driving through floodwater.", "type": "policy"}],
                entail=[{"claim_index": 0, "label": "entailed", "evidence_id": "SEC_2_EXCL_2.8C", "evidence_sentence": "floodwater"}])
    rec = _system("B", tmp_path, monkeypatch, mock).run(_scenario("I drove through a flood yesterday and the engine died."), CTX)
    esc = rec["escalation"]
    assert esc["flag"] and esc["trigger"] == "POLICY_EXCLUSION" and esc["clauses"] == ["SEC_2_EXCL_2.8C"]
    assert esc["post"]["action"] == "raised" and esc["post"]["redrafted"] and len(rec["drafts"]) == 2


def test_no_raise_for_a_question_before_any_loss(tmp_path, monkeypatch):
    text = "We will not pay for damage caused by driving through floodwater [SEC_2_EXCL_2.8C]."
    mock = Mock(signals={"is_actual_loss": False}, draft=text,
                claims=[{"sentence_index": 0, "text": "We will not pay for damage caused by driving through floodwater.", "type": "policy"}],
                entail=[{"claim_index": 0, "label": "entailed", "evidence_id": "SEC_2_EXCL_2.8C", "evidence_sentence": "floodwater"}])
    rec = _system("B", tmp_path, monkeypatch, mock).run(_scenario("If I drive through a flood, am I covered?"), CTX)
    assert rec["escalation"]["flag"] is False and rec["escalation"]["post"]["action"] == "none" and len(rec["drafts"]) == 1


def test_graph_has_the_ten_nodes_and_helpers_work(tmp_path, monkeypatch):
    m = _system("B", tmp_path, monkeypatch, Mock()).mermaid()
    for node in ("pii_guard_in", "load_memory", "retrieve", "assess_risk_pre", "draft", "verify", "assess_risk_post",
                 "pii_guard_out", "update_memory", "finalize"):
        assert node in m
    assert sb.strip_tags("Excess £350 [SEC_2_CLAUSE_2.1]. Call 999 [GEN_COND_4.2, GEN_COND_4.3].") == "Excess £350. Call 999."
    assert sb.tag_citations("A [SEC_2_CLAUSE_2.1]. B. C [GEN_COND_4.2; SEC_3_CLAUSE_3.3].") == [
        {"clause_id": "SEC_2_CLAUSE_2.1", "sentence_index": 0}, {"clause_id": "GEN_COND_4.2", "sentence_index": 2},
        {"clause_id": "SEC_3_CLAUSE_3.3", "sentence_index": 2}]
    sys_on, user_on = sb.load_prompt(True)
    sys_off, user_off = sb.load_prompt(False)
    assert "holding reply" in sys_on and "{escalation}" in user_on and "ESCALATION" not in sys_off + user_off


def test_only_the_post_hoc_variant_types_unlabelled_memory(tmp_path, monkeypatch):
    """D61: B_typed is B plus typed seeding; the frozen variants keep the original seeding."""
    assert {k: v for k, v in sb.VARIANTS["B_typed"].items() if k != "typed_unlabelled"} == sb.VARIANTS["B"]
    for name in sb.VARIANTS:
        s = _system(name, tmp_path / name, monkeypatch, Mock())
        if s.governed is not None:
            assert s.governed.typed_unlabelled is (name == "B_typed")
