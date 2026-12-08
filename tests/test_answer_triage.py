"""Answer-flag triage (D46): flag selection, record rule, reply checks, calibration scoring (offline, mock judge)."""
from types import SimpleNamespace

import pytest

from claimcheck.dataset import answer_triage as at
from claimcheck.dataset.corpus import load_corpus

CORPUS = load_corpus()
REC = {"scenario_id": "S1", "ground_truth_answer": "Your excess is £350. Our team will contact you.",
       "expected_evidence": [{"clause_id": "SEC_2_CLAUSE_2.1", "section_name": "s", "exact_policy_excerpt": "giving a total accidental damage excess of £350."}],
       "escalation_rule": {"requires_escalation": False, "trigger_category": None, "target_team": None}}


def test_only_answer_flags_are_sent_with_their_positions():
    flags = [{"type": "unrealistic", "reason": "u"}, {"type": at.ANSWER, "reason": "a"}, {"type": at.ANSWER, "reason": "b"}]
    assert at.answer_flags(flags) == [(1, "a"), (2, "b")]


def test_any_policy_fact_means_regenerate():
    assert at.record_decision(["procedural", "policy_fact"]) == "regenerate"
    assert at.record_decision(["procedural", "supported_by_full_clause"]) == "keep"


def test_prompt_carries_the_full_clause_text_and_numbered_flags():
    user = at.build_user(REC, ["first reason", "second reason"], CORPUS)
    assert "If you choose a repairer outside our approved network" in user   # full clause, not just the excerpt
    assert "0. first reason" in user and "1. second reason" in user


def _fake(items):
    return lambda *a, **k: SimpleNamespace(parsed={"items": items})


def test_reply_that_skips_a_flag_is_refused(monkeypatch):
    monkeypatch.setattr(at.llm, "complete", _fake([{"index": 0, "kind": "procedural", "why": "w"}]))
    with pytest.raises(ValueError, match="indices"):
        at.triage(REC, ["r0", "r1"], CORPUS, cfg={})


def test_reply_is_returned_in_flag_order(monkeypatch):
    monkeypatch.setattr(at.llm, "complete", _fake([{"index": 1, "kind": "policy_fact", "why": "b"},
                                                   {"index": 0, "kind": "procedural", "why": "a"}]))
    assert [x["kind"] for x in at.triage(REC, ["r0", "r1"], CORPUS, cfg={})] == ["procedural", "policy_fact"]


def test_planted_case_appends_the_sentence_and_names_it_in_the_flag():
    rec, reason = at.planted_case(REC, "Your policy pays for a hire car for 30 days.")
    assert rec["ground_truth_answer"].endswith("Your policy pays for a hire car for 30 days.")
    assert REC["ground_truth_answer"].endswith("contact you.")          # the seed itself is untouched
    assert "hire car for 30 days" in reason


def test_calibration_score_ignores_borderline_cases_and_applies_the_bars():
    cal = {"bar": {"planted_min": 2, "harmless_min": 1}}
    rows = [{"case": "planted0:S", "expected": "policy_fact", "kind": "policy_fact"},
            {"case": "planted1:S", "expected": "policy_fact", "kind": "policy_fact"},
            {"case": "S#0", "expected": "procedural", "kind": "supported_by_full_clause"},
            {"case": "S#1", "expected": "procedural", "kind": "policy_fact", "borderline": True}]
    s = at.score_calibration(rows, cal)
    assert (s["planted_caught"], s["harmless_kept"], s["harmless"], s["passed"]) == (2, 1, 1, True)
    rows[1]["kind"] = "procedural"
    assert at.score_calibration(rows, cal)["passed"] is False
