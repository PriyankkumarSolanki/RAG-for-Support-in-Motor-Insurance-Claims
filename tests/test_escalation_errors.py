"""Escalation error causes (final brief C4): the fixed classification rules, offline."""
import json

from claimcheck.harness import escalation_errors as EE


def test_signal_state_separates_missing_signals_from_thresholds():
    assert EE.signal_state("SUSPECTED_FRAUD", {"fraud_indicators": []})[:2] == (False, False)
    assert EE.signal_state("SUSPECTED_FRAUD", {"fraud_indicators": ["repeated_similar_claims"], "similar_claims_last_12_months": 2})[:2] == (True, False)
    assert EE.signal_state("SUSPECTED_FRAUD", {"fraud_indicators": ["repeated_similar_claims"], "similar_claims_last_12_months": 3})[:2] == (True, True)
    assert EE.signal_state("DISPUTED_LIABILITY", {"liability_disputed_or_no_response": True, "other_party_identified": False})[:2] == (True, False)
    assert EE.signal_state("COVERAGE_LIMIT_BREACH", {"stated_or_implied_total_value_gbp": 10_000})[:2] == (True, False)
    assert EE.signal_state("BODILY_INJURY", {"injury_present": True})[:2] == (True, True)


def test_analyse_classifies_misses_and_over_escalations(tmp_path):
    def scen(i, esc, trig=None):
        return {"scenario_id": f"S{i}", "claim_category": "Glass", "expected_evidence": [{"clause_id": "SEC_3_CLAUSE_3.3"}],
                "escalation_rule": {"requires_escalation": esc, "trigger_category": trig, "target_team": None, "escalation_rationale": "r"}}
    S = {"S1": scen(1, True, "SUSPECTED_FRAUD"), "S2": scen(2, False), "S3": scen(3, False)}
    det = [{"scenario_id": "S1", "requires_escalation": True, "pred_flag": False, "error": None},
           {"scenario_id": "S2", "requires_escalation": False, "pred_flag": True, "error": None},
           {"scenario_id": "S3", "requires_escalation": False, "pred_flag": False, "error": None}]
    outs = [{"scenario_id": "S1", "retrieval": [], "escalation": {"pre": {"signals": {"fraud_indicators": []}}, "post": {}, "rules_fired": []}},
            {"scenario_id": "S2", "retrieval": [], "escalation": {"pre": {"flag": True, "signals": {"candidate_exclusion_clauses": ["SEC_3_CLAUSE_3.3"]}},
                                                                  "post": {"action": "none"}, "rules_fired": ["R5"], "rationale": "cap"}},
            {"scenario_id": "S3", "retrieval": [], "escalation": {"pre": {}, "post": {}, "rules_fired": []}}]
    for name, rows in (("scores_det_B", det), ("outputs_B", outs)):
        (tmp_path / f"{name}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    r = EE.analyse(tmp_path, scenarios=S)
    assert r["miss_causes"] == {"signal not extracted": 1} and r["over_causes"] == {"R5 on a cap clause": 1}
    assert r["over_raised_by"] == {"pre-draft signals": 1} and r["n_escalation"] == 1 and r["n_self_service"] == 2
