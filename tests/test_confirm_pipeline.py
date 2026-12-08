"""Confirmation pipeline (final brief E1): the 0B rules applied automatically, offline with stub model calls."""
import csv
from collections import Counter

from claimcheck.dataset import answer_repair, answer_triage, generate, label_audit
from claimcheck.dataset import confirm_pipeline as CP

SLOTS = ["CNF_SCN_001", "CNF_SCN_002", "CNF_SCN_003", "CNF_SCN_004"]
V1_QUERIES = ["my windscreen cracked on the motorway can you fix it today please"]


def _setup(tmp_path, monkeypatch):
    plan = tmp_path / "plan.csv"
    with plan.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["scenario_id", "claim_category", "requires_escalation", "control_tags"])
        w.writeheader()
        for s in SLOTS:
            w.writerow({"scenario_id": s, "claim_category": "Glass & Windscreen", "requires_escalation": "False", "control_tags": "SELF_SERVICE"})
    d = tmp_path / "confirm"
    for name, val in (("PLAN", plan), ("WORKING", tmp_path / "working.jsonl"), ("DIR", d), ("GEN_LOG", d / "gen.jsonl"),
                      ("AUDIT", d / "audit.jsonl"), ("TRIAGE", d / "triage.jsonl"), ("REPAIR_LOG", d / "repair.jsonl"), ("STATE", d / "state.json")):
        monkeypatch.setattr(CP, name, val)
    gens = Counter()

    def fake_generate(slot, seeds, corpus, plan_, provider, model):
        sid = slot["scenario_id"]
        gens[sid] += 1
        stem = "abcdefgh"[SLOTS.index(sid)] + "xyzw"[gens[sid] - 1]   # letters only, so every slot and version has its own words
        q = V1_QUERIES[0] if (sid == "CNF_SCN_003" and gens[sid] == 1) else " ".join(stem * k for k in range(1, 7))
        return {"scenario_id": sid, "customer_query": q, "ground_truth_answer": "a", "version": gens[sid]}, 1, []

    def fake_audit(rec, slot, cfg, run_id="label-audit"):
        sid, v = rec["scenario_id"], rec["version"]
        flags = []
        if sid == "CNF_SCN_001":                       # stays unrealistic through every regeneration
            flags.append({"type": "unrealistic", "reason": "x"})
        if sid == "CNF_SCN_002" and v == 1:            # escalation-label flag cleared by one regeneration
            flags.append({"type": "self_service_has_escalation_signal", "reason": "x"})
        if sid == "CNF_SCN_004":                       # policy-fact answer
            flags.append({"type": "answer_not_supported_by_evidence", "reason": "x"})
        return {"scenario_id": sid, "record_sha": label_audit.record_sha(rec), "audit_version": label_audit.audit_version(), "flags": flags}

    def fake_triage(rec, reasons, corpus, cfg, run_id="answer-triage"):
        return [{"index": i, "kind": "policy_fact" if rec.get("repaired") is None else "procedural", "why": "y"} for i in range(len(reasons))]

    def fake_repair(rec, items, corpus, plan_, cfg=None, run_id="answer-repair"):
        return {**rec, "repaired": True}, 1, [], []
    monkeypatch.setattr(generate, "generate_slot", fake_generate)
    monkeypatch.setattr(label_audit, "audit_record", fake_audit)
    monkeypatch.setattr(answer_triage, "triage", fake_triage)
    monkeypatch.setattr(answer_repair, "repair_record", fake_repair)
    monkeypatch.setattr(CP, "check_record", lambda rec, corpus, plan_: ([], []))   # stub records carry no full schema
    ctx = {"cfg": {}, "provider": "mock", "model": "m", "seeds": [], "corpus": {}, "plan": CP.load_plan()}
    return ctx, gens


def test_pipeline_regenerates_at_most_twice_repairs_once_and_lists_disputed(tmp_path, monkeypatch):
    ctx, gens = _setup(tmp_path, monkeypatch)
    res = CP.run(ctx, V1_QUERIES)
    st = CP.state()
    assert gens["CNF_SCN_001"] == 3 and st["regenerations"]["CNF_SCN_001"] == 2      # first generation + 2 regenerations, still flagged
    assert gens["CNF_SCN_002"] == 2 and st["regenerations"]["CNF_SCN_002"] == 1      # cleared after one regeneration
    assert gens["CNF_SCN_003"] == 2                                                  # near-duplicate of a v1 query, regenerated once
    assert st["repaired"] == ["CNF_SCN_004"] and CP.records()["CNF_SCN_004"]["repaired"] is True
    assert st["disputed"]["unrealistic"] == ["CNF_SCN_001"] and st["disputed"]["escalation label"] == []
    assert st["disputed"]["near-duplicate"] == [] and st["disputed"]["policy-fact answer"] == []
    assert res["records"] == 4 and res["disputed_records"] == 1 and res["regenerations"] == 4


def test_pipeline_resume_does_not_repeat_completed_work(tmp_path, monkeypatch):
    ctx, gens = _setup(tmp_path, monkeypatch)
    CP.run(ctx, V1_QUERIES)
    before = dict(gens)
    CP.run(ctx, V1_QUERIES)
    assert dict(gens) == before   # rounds done, repair done: a re-run makes no new generation calls


def test_near_duplicates_against_v1_and_within_the_set():
    recs = {"CNF_SCN_001": {"customer_query": V1_QUERIES[0]}, "CNF_SCN_002": {"customer_query": "a b c d"},
            "CNF_SCN_003": {"customer_query": "a b c d"}}
    assert CP.near_duplicate_ids(recs, V1_QUERIES) == {"CNF_SCN_001", "CNF_SCN_003"}


def test_parallel_generation_fills_every_slot_once(tmp_path, monkeypatch):
    ctx, gens = _setup(tmp_path, monkeypatch)
    out = CP.generate_slots(SLOTS, ctx["plan"], "generate", {**ctx, "workers": 3})
    assert out == {"ok": 4} and set(CP.records()) == set(SLOTS) and all(v == 1 for v in gens.values())
    assert not (tmp_path / "working.jsonl.tmp").exists()   # atomic write leaves no temporary file
