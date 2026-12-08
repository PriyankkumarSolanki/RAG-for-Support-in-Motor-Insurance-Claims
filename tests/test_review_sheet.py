"""Checkpoint 0B review sheet: priority order, reproducible sample, refusal on stale audit rows (offline)."""
import pytest

from claimcheck.dataset.label_audit import record_sha
from claimcheck.dataset.review_sheet import ANSWER, BATCH_DEFAULT, BATCH_ON, build_rows, choose_sample, priority_of


def _flags(*types):
    return [{"type": t, "reason": "r"} for t in types]


def test_priority_groups_follow_the_most_serious_flag():
    assert priority_of({"escalation_signal_missing_or_wrong", "unrealistic", ANSWER}) == "1"
    assert priority_of({"self_service_trap_declines_actual_claim"}) == "1"
    assert priority_of({"unrealistic", ANSWER}) == "2"
    assert priority_of({"utilisation_query_restates_memory", ANSWER}) == "3"
    assert priority_of({ANSWER}) == "answer"
    assert priority_of(set()) is None
    with pytest.raises(ValueError):
        priority_of({"a_new_flag_type"})


def test_sample_takes_up_to_five_per_batch_and_is_reproducible():
    answer_only = {f"A{i:02d}": BATCH_ON for i in range(12)} | {f"B{i}": BATCH_DEFAULT for i in range(3)}
    first, second = choose_sample(answer_only), choose_sample(answer_only)
    assert first == second
    assert sum(answer_only[s] == BATCH_ON for s in first) == 5
    assert {s for s in first if answer_only[s] == BATCH_DEFAULT} == {"B0", "B1", "B2"}


def _rec(sid):
    return {"scenario_id": sid, "body": sid.lower()}


def test_rows_are_ordered_by_priority_then_id_and_unflagged_records_are_left_out():
    recs = {s: _rec(s) for s in ("S1", "S2", "S3", "S4", "S5")}
    flags = {"S1": _flags(ANSWER), "S2": _flags("unrealistic"), "S3": [], "S4": _flags("self_service_has_escalation_signal"),
             "S5": _flags("utilisation_query_restates_memory")}
    audit = [{"scenario_id": s, "record_sha": record_sha(r), "flags": flags[s]} for s, r in recs.items()]
    rows = build_rows(recs, audit, plan={}, regen_ids={"S1"})
    assert [(r["scenario_id"], r["priority"]) for r in rows] == [("S4", "1"), ("S2", "2"), ("S5", "3"), ("S1", "4")]
    assert rows[-1]["batch"] == BATCH_ON


def test_a_record_without_a_current_audit_row_is_refused():
    recs = {"S1": _rec("S1")}
    stale = [{"scenario_id": "S1", "record_sha": record_sha({"scenario_id": "S1", "body": "older version"}), "flags": []}]
    with pytest.raises(ValueError, match="no current label-audit row"):
        build_rows(recs, stale, plan={}, regen_ids=set())


def test_d46_rules_fill_every_decision_and_list_the_regenerations():
    from claimcheck.dataset.review_sheet import decide
    rows = [{"scenario_id": "CLM_SCN_078", "priority": "S", "sub_type": ""},
            {"scenario_id": "G1", "priority": "1", "sub_type": "x"},
            {"scenario_id": "G2", "priority": "2", "sub_type": "catalytic converter theft damage"},
            {"scenario_id": "G3", "priority": "2", "sub_type": "panoramic roof cracked"},
            {"scenario_id": "G4", "priority": "3", "sub_type": "x"},
            {"scenario_id": "G5", "priority": "4", "sub_type": "x"},
            {"scenario_id": "G6", "priority": "5", "sub_type": "x"}]
    triage = {"G5": {"decision": "regenerate", "items": [{"kind": "policy_fact"}, {"kind": "procedural"}]},
              "G6": {"decision": "keep", "items": [{"kind": "procedural"}]}}
    out, regen = decide(rows, triage)
    assert [r["decision"] for r in out] == ["fix", "regenerate", "keep", "regenerate", "regenerate", "regenerate", "keep"]
    assert regen == ["G1", "G3", "G4", "G5"]
    assert out[5]["notes"] == "D46 triage: policy_fact 1, procedural 1"


def test_answer_only_record_without_a_triage_row_is_refused():
    from claimcheck.dataset.review_sheet import decide
    with pytest.raises(ValueError, match="no current answer-triage row"):
        decide([{"scenario_id": "G1", "priority": "5", "sub_type": "x"}], {})


def _slot(trap="", esc="False", sub="x"):
    return {"trap_theme": trap, "requires_escalation": esc, "sub_type": sub}


def test_round2_groups_separate_condition_traps_and_skip_settled_records():
    from claimcheck.dataset.review_sheet import round2_group
    cond, excl = "parked car flood damage is covered", "track day accident"     # kinds COND and EXCL in build_plan.TRAPS
    trap = {"self_service_trap_declines_actual_claim"}
    assert round2_group(trap | {ANSWER}, _slot(cond), None) == "1C"
    assert round2_group(trap, _slot(excl), None) == "1"                       # exclusion-kind trap: read individually
    assert round2_group(trap, _slot(cond, esc="True"), None) == "1"           # escalated slot is not a self-service trap
    assert round2_group({"unrealistic"}, _slot(sub="catalytic converter theft damage"), None) is None
    assert round2_group({"unrealistic"}, _slot(), None) == "2"
    assert round2_group({"utilisation_query_restates_memory"}, _slot(), None) == "3"
    assert round2_group({ANSWER}, _slot(), {"decision": "regenerate"}) == "P"
    assert round2_group({ANSWER}, _slot(), {"decision": "keep"}) is None
    assert round2_group(set(), _slot(), None) is None


def test_round2_rows_follow_the_group_order_then_id():
    from claimcheck.dataset.review_sheet import round2_rows
    plan = {s: _slot("parked car flood damage is covered" if s == "G3" else "") for s in ("G1", "G2", "G3", "G4")}
    cur = {"G1": {"flags": _flags(ANSWER)}, "G2": {"flags": _flags("unrealistic")},
           "G3": {"flags": _flags("self_service_trap_declines_actual_claim")}, "G4": {"flags": []}}
    triage = {"G1": {"decision": "regenerate", "items": []}}
    rows = round2_rows(["G4", "G2", "G1", "G3"], cur, triage, plan)
    assert [(r["scenario_id"], r["group"]) for r in rows] == [("G3", "1C"), ("G2", "2"), ("G1", "P")]


def test_round3_groups_cover_every_record_and_keep_the_catalytic_decision():
    from claimcheck.dataset.review_sheet import history_of, round3_group
    cat = _slot(sub="catalytic converter theft damage")
    assert round3_group({"unrealistic"}, cat, None) is None
    assert round3_group({"unrealistic", "utilisation_query_restates_memory"}, cat, None) == "3"
    assert round3_group({"unrealistic", ANSWER}, cat, {"decision": "regenerate"}) == "P"
    assert round3_group({"self_service_trap_declines_actual_claim"}, _slot("parked car flood damage is covered"), None) == "1"
    assert round3_group({ANSWER}, _slot(), {"decision": "keep"}) is None
    assert round3_group({ANSWER}, _slot(), {"decision": "regenerate"}, cleared=True) == "C"     # spot check comes before P
    assert round3_group({"escalation_signal_missing_or_wrong"}, _slot(), None, cleared=True) == "1"
    assert round3_group(set(), _slot(), None, cleared=True) == "C"
    assert history_of("A", {"A"}, {"A"}) == "regenerated once (D46); answer repaired once (D48)"
    assert history_of("B", set(), set()) == "as generated"
