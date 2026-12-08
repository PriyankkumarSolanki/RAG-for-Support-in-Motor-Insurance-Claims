"""Handler console logic (final brief Phase F), offline: replay loading with the R17 filter, the memory panel built from a
snapshot, the LangGraph interrupt workflow, approval writing approved memory, and erasure."""
import json

from claimcheck.app import review as R

REC = {"scenario_id": "CLM_SCN_900", "system": "B", "repeat": 0, "answer": "Your excess is £350 [SEC_2_CLAUSE_2.1].",
       "answer_plain": "Your excess is £350.", "citations": [{"clause_id": "SEC_2_CLAUSE_2.1", "sentence_index": 0}], "retrieval": [],
       "escalation": {"flag": False}, "timing_ms": {"total": 1200, "draft": 800}, "usage": {"calls": 4, "cost_usd": 0.004},
       "memory": {"store_snapshot_after": ["claim_ref | ClaimRef: APX-100000 [active; prior_session]",
                                           "address | Address: 1 New Street, ZZ1 1ZZ [pending_approval; customer_stated]",
                                           "summary: Customer opened claim APX-100000."]}}


def test_replay_hides_confirmation_records_until_r17_allows(tmp_path):
    rows = [dict(REC), dict(REC, scenario_id="CNF_SCN_001")]
    (tmp_path / "outputs_B.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    assert set(R.load_records(tmp_path, "B", allow_confirm=False)) == {"CLM_SCN_900"}
    assert set(R.load_records(tmp_path, "B", allow_confirm=True)) == {"CLM_SCN_900", "CNF_SCN_001"}


def test_review_workflow_pauses_then_approval_writes_approved_memory(tmp_path):
    mem = R.session_store(REC, tmp_path / "m.sqlite")
    statuses = {r["label"]: r["status"] for r in R.memory_rows(mem, "CLM_SCN_900")}
    assert statuses == {"ClaimRef": "active", "Address": "pending_approval"}
    graph = R.build_review_graph(lambda s: REC, lambda s: R.apply_decision(s, mem))
    cfg = R.new_thread()
    pending = R.start_review(graph, "CLM_SCN_900", cfg)
    assert pending["options"] == ["approve", "edit", "escalate", "request_info"] and pending["answer"] == "Your excess is £350."
    out = R.resume_review(graph, {"action": "edit", "text": "Edited reply."}, cfg)
    assert out["sent_reply"] == "Edited reply." and out["memory_approved"] == ["Address"]
    assert {r["label"]: r["status"] for r in R.memory_rows(mem, "CLM_SCN_900")}["Address"] == "active"


def test_escalate_request_info_and_erase(tmp_path):
    mem = R.session_store(REC, tmp_path / "m.sqlite")
    for action, key in (("escalate", "team"), ("request_info", "message")):
        g, cfg = R.build_review_graph(lambda s: REC, lambda s: R.apply_decision(s, mem)), R.new_thread()
        R.start_review(g, "CLM_SCN_900", cfg)
        out = R.resume_review(g, {"action": action, "text": "a photo of the damage", "team": "Technical Claims Team"}, cfg)
        assert out["action"] == action and out[key]
    assert mem.delete_customer("CLM_SCN_900") == 2 and R.memory_rows(mem, "CLM_SCN_900") == []
    assert any(a["op"] == "erased" for a in mem.audit_log("CLM_SCN_900"))


def test_default_system_is_b_v1_until_the_decision_exists():
    assert R.default_system() in ("B", "B_v2")
    assert R.timing_cost(REC)["total_ms"] == 1200
