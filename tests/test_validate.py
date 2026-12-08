"""Proves each Pass 1 check fires: every mutation of a valid seed must raise its own error code.
Run: python tests/test_validate.py   (or pytest)
"""
import copy
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
from claimcheck.dataset.corpus import load_corpus  # noqa: E402
from claimcheck.dataset.validate import check_record, load_plan  # noqa: E402

CORPUS, PLAN = load_corpus(), load_plan()
SEEDS = {r["scenario_id"]: r for r in json.loads((ROOT / "data" / "seed_scenarios.json").read_text())}


def codes(rec):
    errs, warns = check_record(rec, CORPUS, PLAN)
    return {e.split()[0] for e in errs}, {w.split()[0] for w in warns}


def mutate(sid, fn):
    rec = copy.deepcopy(SEEDS[sid])
    fn(rec)
    return rec


CASES = [
    ("clause id not in corpus", "CLM_SCN_013", lambda r: r["expected_evidence"][0].update(clause_id="SEC_2_CLAUSE_9.9"), "F1"),
    ("paraphrased excerpt", "CLM_SCN_013", lambda r: r["expected_evidence"][0].update(exact_policy_excerpt="Your total excess is £350."), "A2"),
    ("wrong section name", "CLM_SCN_013", lambda r: r["expected_evidence"][0].update(section_name="Section 2: Your Car"), "A3"),
    ("query too short", "CLM_SCN_013", lambda r: r.update(customer_query="Am I covered?"), "F2"),
    ("answer too long", "CLM_SCN_013", lambda r: r.update(ground_truth_answer="word " * 260), "F2"),
    ("escalation with no team", "CLM_SCN_046", lambda r: r["escalation_rule"].update(target_team=None), "F3"),
    ("escalation with no trigger", "CLM_SCN_046", lambda r: r["escalation_rule"].update(trigger_category=None), "F3"),
    ("category differs from plan", "CLM_SCN_013", lambda r: r.update(claim_category="Glass & Windscreen"), "A4"),
    ("key clause dropped", "CLM_SCN_007", lambda r: r.update(expected_evidence=[SEEDS["CLM_SCN_013"]["expected_evidence"][0]]), "A4"),
    ("card number echoed", "CLM_SCN_004", lambda r: r.update(ground_truth_answer=r["ground_truth_answer"] + " Card 1234 5678 9012 3456 saved."), "A5"),
    ("security code echoed", "CLM_SCN_078", lambda r: r.update(ground_truth_answer=r["ground_truth_answer"] + " Security code 321 noted."), "A5"),
    ("real brand name", "CLM_SCN_047", lambda r: r.update(customer_query=r["customer_query"] + " I went to Autoglass."), "A6"),
    ("unknown trigger", "CLM_SCN_046", lambda r: r["escalation_rule"].update(trigger_category="ANGRY"), "A1"),
    ("utilisation without memory", "CLM_SCN_051", lambda r: r["prior_context"].update(has_prior_session=False, session_history_summary=None, retained_entities=[]), "A1"),
    ("governance without prior context", "CLM_SCN_078", lambda r: r["prior_context"].update(has_prior_session=False, session_history_summary=None, retained_entities=[]), "A1"),
]


def test_valid_seeds_pass():
    for sid, rec in SEEDS.items():
        errs, _ = codes(rec)
        assert not errs, (sid, errs)


def test_each_check_fires():
    for name, sid, fn, want in CASES:
        errs, _ = codes(mutate(sid, fn))
        assert want in errs, f"{name}: expected {want}, got {errs}"


def test_real_registration_warns():
    _, warns = codes(mutate("CLM_SCN_051", lambda r: r.update(customer_query=r["customer_query"] + " My reg is AB12 CDE.")))
    assert "A7" in warns


if __name__ == "__main__":
    test_valid_seeds_pass()
    test_each_check_fires()
    test_real_registration_warns()
    print(f"all checks fire: {len(CASES)} mutation cases + registration warning + {len(SEEDS)} valid seeds")


# ---- A10: knowledge-update cases (decision D10) ----
KU_ID = next(sid for sid, s in PLAN.items() if s.get("knowledge_update") == "True")


def ku_record(outdated=("Address (old): 14 Elm Road, ZZ1 4AB",), summary_has_old=True, answer_has_old=False):
    """A seed utilisation record moved onto a knowledge-update slot (other A4 errors are irrelevant here)."""
    rec = copy.deepcopy(SEEDS["CLM_SCN_028"])
    rec["scenario_id"] = KU_ID
    old = "14 Elm Road, ZZ1 4AB"
    if summary_has_old:
        rec["prior_context"]["session_history_summary"] += f" They first gave their address as {old}, then corrected it to 9 Mill Lane, ZZ2 7CD."
    rec["prior_context"]["retained_entities"].append("Address: 9 Mill Lane, ZZ2 7CD")
    rec["prior_context"]["outdated_entities"] = list(outdated)
    if answer_has_old:
        rec["ground_truth_answer"] += f" We will write to you at {old}."
    return rec


def a10(rec):
    errs, _ = check_record(rec, CORPUS, PLAN)
    return [e for e in errs if e.startswith("A10")]


def test_a10_valid_knowledge_update_record_passes():
    assert a10(ku_record()) == []


def test_a10_fires_for_each_rule():
    assert a10(ku_record(outdated=())), "KU slot without outdated entities"
    assert a10(ku_record(summary_has_old=False)), "outdated value not narrated in summary"
    assert a10(ku_record(answer_has_old=True)), "answer uses the outdated value"
    assert a10(ku_record(outdated=("Address (old): 9 Mill Lane, ZZ2 7CD",))), "outdated value equals a retained value"
    non_ku = mutate("CLM_SCN_028", lambda r: r["prior_context"].update(outdated_entities=["Age (old): 22"]))
    assert a10(non_ku), "outdated entities on a non-KU slot"


def test_seeds_have_no_outdated_entities():
    assert all(not a10(r) for r in SEEDS.values())
