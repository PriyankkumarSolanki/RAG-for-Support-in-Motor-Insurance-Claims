"""Confirmation plan (final brief E1): the 100-slot plan's totals, determinism, and controlled rounding."""
import csv
from collections import Counter

from claimcheck.dataset import build_plan as bp
from claimcheck.paths import ROOT


def test_confirm_plan_hits_every_brief_total():
    rows = bp.build(8005, 100, "CNF_SCN")
    cats = Counter(r["claim_category"] for r in rows)
    assert cats == {"Single & Multi-Vehicle Collisions": 35, "Theft, Attempted Theft & Vandalism": 18, "Glass & Windscreen": 15,
                    "Weather, Flood & Natural Perils": 12, "Fire, Arson & Spontaneous Combustion": 10, "Uninsured & Foreign Third-Party Incidents": 10}
    assert sum(r["requires_escalation"] for r in rows) == 40
    assert Counter(r["trigger_category"] for r in rows if r["trigger_category"]) == {
        "BODILY_INJURY": 8, "SUSPECTED_FRAUD": 6, "VULNERABLE_CUSTOMER": 5, "DISPUTED_LIABILITY": 5, "COVERAGE_LIMIT_BREACH": 5,
        "COMPLAINT_FOS": 4, "POLICY_EXCLUSION": 7}
    mem = Counter(r["memory_requirement"] for r in rows)
    assert mem["MEMORY_UTILISATION"] == 18 and mem["MEMORY_GOVERNANCE"] == 12
    ku = [r for r in rows if r["knowledge_update"]]
    assert len(ku) == 6 and all(r["memory_requirement"] == "MEMORY_UTILISATION" for r in ku)
    traps = [r for r in rows if r["trap_theme"]]
    assert len(traps) == 25 and sum(r["trigger_category"] == "POLICY_EXCLUSION" for r in traps) == 7
    assert sum(not r["requires_escalation"] for r in traps) == 18
    assert all(r["scenario_id"].startswith("CNF_SCN_") for r in rows) and len({r["scenario_id"] for r in rows}) == 100


def test_confirm_plan_is_deterministic_and_committed_file_matches():
    a, b = bp.build(8005, 100, "CNF_SCN"), bp.build(8005, 100, "CNF_SCN")
    assert a == b
    committed = list(csv.DictReader((ROOT / "data" / "confirm_plan.csv").open(encoding="utf-8")))
    assert [r["scenario_id"] for r in committed] == [r["scenario_id"] for r in a]
    assert [r["trigger_category"] for r in committed] == [r["trigger_category"] for r in a]


def test_controlled_round_meets_margins_within_floor_and_ceil():
    exact = {("r1", "a"): 0.5, ("r1", "b"): 0.5, ("r2", "a"): 0.5, ("r2", "c"): 0.5}
    out = bp.controlled_round(exact, {"r1": 1, "r2": 1}, {"a": 0, "b": 1, "c": 1}, ["r1", "r2"], ["a", "b", "c"])
    assert out == {("r1", "a"): 0, ("r1", "b"): 1, ("r2", "a"): 0, ("r2", "c"): 1}
    # a case the greedy pass alone gets wrong: it must repair along r2 -> a -> r1 -> b
    exact = {("r1", "a"): 0.5, ("r1", "b"): 0.5, ("r2", "a"): 0.5}
    out = bp.controlled_round(exact, {"r1": 1, "r2": 1}, {"a": 1, "b": 1}, ["r1", "r2"], ["a", "b"])
    assert out == {("r1", "a"): 0, ("r1", "b"): 1, ("r2", "a"): 1}


def test_largest_remainder_breaks_ties_by_order():
    assert bp.largest_remainder({"x": 1, "y": 1, "z": 2}, 3, ["y", "x", "z"]) == {"x": 1, "y": 1, "z": 1}   # remainders .75/.75/.5
    assert bp.largest_remainder({"x": 1, "y": 1}, 1, ["y", "x"]) == {"x": 0, "y": 1}                    # tie -> order
    out = bp.largest_remainder({"Theft": 35, "Weather": 25, "Glass": 30}, 45, ["Theft", "Glass", "Weather"])
    assert out == {"Theft": 18, "Weather": 12, "Glass": 15}
