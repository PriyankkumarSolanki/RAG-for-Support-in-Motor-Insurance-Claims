"""Run-to-run variance helpers (final brief C6), offline."""
from claimcheck.harness import variance as V


def _row(flag, crit, acc, mem=None):
    return {"pred_flag": flag, "esc_correct": not flag, "critical_error": crit, "memory_success": mem, "pii_leak": False,
            "tags": ["MEMORY_UTILISATION"] if mem is not None else [], "pii_population": False, "accuracy": acc, "faithfulness_strict": 0.5}


def test_flips_count_scenarios_that_differ_in_any_run():
    runs = [{"S1": _row(True, False, 0.5, True), "S2": _row(False, False, 1.0)},
            {"S1": _row(False, False, 0.5, False), "S2": _row(False, True, 0.75)}]
    f = V.flips(runs)
    assert f["escalation flag"] == {"n": 2, "flipped": 1, "rate": 0.5, "ids": ["S1"]}
    assert f["critical error"]["ids"] == ["S2"] and f["memory success"]["n"] == 1 and f["memory success"]["flipped"] == 1
    assert f["factual accuracy"]["differ"] == 1


def test_stage_identity_and_attribution():
    def out(summary, flag, draft):
        return {"memory": {"read": ["Vehicle: X", f"summary: {summary}"]}, "retrieval": [{"clause_id": "C1"}],
                "escalation": {"pre": {"signals": {"x": flag}, "flag": flag, "trigger": None, "rules_fired": []}, "post": {"action": "none"}},
                "drafts": [draft], "verification": {"removed_sentences": []}, "answer": draft}
    outs = [{"S1": out("a", True, "d1")}, {"S1": out("b", False, "d2")}]
    st = V.stage_identity(outs)
    assert st["memory entities (store)"]["rate"] == 1 and st["governed summary (SUT)"]["rate"] == 0 and st["retrieved clauses"]["rate"] == 1
    assert set(V.stage_identity(outs, "A")) == set(V.A_STAGES)
    fl = {"escalation flag": {"ids": ["S1"]}, "memory success": {"ids": ["S1"]}}
    a = V.attribution(outs, fl)
    assert a["with_pre_draft_rule_decision_differing"] == 1 and a["with_governed_summary_differing"] == 1
