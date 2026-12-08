"""Answer-only repair (D48): prompt content, only the answer changes, retry on failed checks, one round only (offline, mock LLM)."""
import json
from types import SimpleNamespace

import pytest

from claimcheck.dataset import answer_repair as ar
from claimcheck.dataset.corpus import load_corpus
from claimcheck.dataset.generate import SEEDS
from claimcheck.dataset.validate import load_plan

CORPUS, PLAN = load_corpus(), load_plan()
SEED = {s["scenario_id"]: s for s in json.loads(SEEDS.read_text(encoding="utf-8"))}["CLM_SCN_008"]   # dev seed
ITEMS = [("The sentence \"repairs are guaranteed for five years\" is not stated.", "a specific guarantee")]
SHORTER = SEED["ground_truth_answer"].split(". ", 1)[1]          # the seed answer without its first sentence (still 30+ words)


def _replies(*answers):
    calls = []

    def fake(role, messages, **kw):
        calls.append((role, messages, kw))
        return SimpleNamespace(parsed={"ground_truth_answer": answers[len(calls) - 1]}, model_returned="gen-model", served_by="host",
                               input_tokens=10, output_tokens=5, reasoning_tokens=0, cost_usd=0.001)
    return fake, calls


def test_policy_fact_items_take_the_reason_from_the_audit_flag_position():
    audit = {"flags": [{"type": "unrealistic", "reason": "u"}, {"type": "answer_not_supported_by_evidence", "reason": "a"},
                       {"type": "answer_not_supported_by_evidence", "reason": "b"}]}
    triage = {"items": [{"flag_position": 1, "kind": "procedural", "why": "x"}, {"flag_position": 2, "kind": "policy_fact", "why": "y"}]}
    assert ar.policy_fact_items(audit, triage) == [("b", "y")]


def test_prompt_carries_rules_label_full_clauses_and_numbered_statements():
    user = ar.build_user(SEED, ITEMS, CORPUS)
    assert "R5 | POLICY_EXCLUSION" in user and "self-service" in user
    assert "If you choose a repairer outside our approved network" in user        # full text of SEC_2_CLAUSE_2.1
    assert "0. The sentence \"repairs are guaranteed for five years\" is not stated. (Reviewer's note: a specific guarantee)" in user


def test_only_the_answer_changes_and_the_generator_role_is_used(monkeypatch):
    fake, calls = _replies(SHORTER)
    monkeypatch.setattr(ar.llm, "complete", fake)
    new, attempts, errors, _ = ar.repair_record(SEED, ITEMS, CORPUS, PLAN, cfg={})
    assert (attempts, errors) == (1, [])
    assert new["ground_truth_answer"] == SHORTER
    assert {k: v for k, v in new.items() if k != "ground_truth_answer"} == {k: v for k, v in SEED.items() if k != "ground_truth_answer"}
    assert calls[0][0] == "generator" and calls[0][2]["use_cache"] is False


def test_a_failed_check_goes_back_with_the_errors_and_an_unchanged_answer_is_refused(monkeypatch):
    fake, calls = _replies("Thanks.", SEED["ground_truth_answer"], SHORTER)
    monkeypatch.setattr(ar.llm, "complete", fake)
    new, attempts, errors, results = ar.repair_record(SEED, ITEMS, CORPUS, PLAN, cfg={})
    assert attempts == 3 and new is not None and len(results) == 3
    second_feedback = calls[2][1][-1]["content"]
    assert "unchanged" in second_feedback


def test_three_failures_return_no_record(monkeypatch):
    fake, _ = _replies("Thanks.", "Thanks.", "Thanks.")
    monkeypatch.setattr(ar.llm, "complete", fake)
    new, attempts, errors, _ = ar.repair_record(SEED, ITEMS, CORPUS, PLAN, cfg={})
    assert new is None and attempts == 3 and errors


def test_replace_record_keeps_order_and_refuses_a_missing_id():
    lines = [json.dumps({"scenario_id": s, "v": 0}) for s in ("A", "B", "C")]
    out = ar.replace_record(lines, {"scenario_id": "B", "v": 1})
    assert [json.loads(l) for l in out] == [{"scenario_id": "A", "v": 0}, {"scenario_id": "B", "v": 1}, {"scenario_id": "C", "v": 0}]
    with pytest.raises(ValueError):
        ar.replace_record(lines, {"scenario_id": "Z"})


def test_a_record_repaired_once_is_not_repaired_again():
    assert ar.already_repaired([{"scenario_id": "A", "ok": True}, {"scenario_id": "B", "ok": False}]) == {"A"}
