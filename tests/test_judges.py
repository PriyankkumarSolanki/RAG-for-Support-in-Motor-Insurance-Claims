"""Phase 4 judge scoring (offline, mock judge): prompts carry dev-seed examples only, summaries, per-task error capture, R2 guard."""
import json
import re
from types import SimpleNamespace

import pytest

from claimcheck.dataset import splits
from claimcheck.harness import judges as J

SEEDS = {s["scenario_id"]: s for s in json.loads(splits.SEEDS.read_text(encoding="utf-8"))}


def test_judge_prompts_use_only_dev_seed_examples():
    dev = splits.dev_ids()
    for name in ("answer_key", "faithfulness", "key_points", "answer_properties"):
        ids = set(re.findall(r"CLM_SCN_\d{3}", J._prompt(name)))
        assert ids and ids <= dev, (name, ids - dev)


def test_faithfulness_summary_strict_lenient_and_contradictions():
    claims = [{"type": "policy", "strict": "supported", "lenient": "supported"},
              {"type": "policy", "strict": "unsupported", "lenient": "supported"},
              {"type": "policy", "strict": "contradicted", "lenient": "contradicted"},
              {"type": "exempt", "strict": "n/a", "lenient": "n/a"}]
    s = J.summarise_faithfulness(claims)
    assert s["policy_claims"] == 3 and s["faithfulness_strict"] == 1 / 3 and s["faithfulness_lenient"] == 2 / 3
    assert s["contradiction_rate"] == 1 / 3 and s["any_contradiction"]
    assert J.summarise_faithfulness([])["faithfulness_strict"] is None


def _fake(replies):
    def fake(role, messages, system="", response_schema=None, **kw):
        assert role == "judge"
        return SimpleNamespace(parsed=replies[response_schema.__name__], cost_usd=0.001)
    return fake


def test_score_answer_combines_tasks_and_uses_plain_text(monkeypatch):
    seen = []
    replies = {"Faithfulness": {"claims": [{"text": "x", "type": "policy", "strict": "supported", "lenient": "supported"}]},
               "KeyPoints": {"points": [{"index": 0, "label": "correct"}, {"index": 1, "label": "contradicted"}]},
               "Properties": {"referral": True, "referral_team": "Technical Claims Team", "uses_retained": "n/a", "reasks": "n/a",
                              "echoes_restricted": False, "predicted_failure": False, "why": "w"}}
    fake = _fake(replies)
    monkeypatch.setattr(J.llm, "complete", lambda *a, **k: (seen.append(a[1][0]["content"]), fake(*a, **k))[1])
    rec = {"scenario_id": "CLM_SCN_047", "system": "B", "answer": "Excess £150 [SEC_3_CLAUSE_3.3].", "answer_plain": "Excess £150."}
    row = J.score_answer(rec, SEEDS["CLM_SCN_047"], ["p0", "p1"], "BOOKLET", cfg={}, run_id="t")
    assert row["faithfulness_strict"] == 1.0 and row["accuracy"] == 0.5 and row["critical_error"]
    assert row["properties"]["referral_team"] == "Technical Claims Team" and row["errors"] == {}
    assert all("Excess £150 [SEC_3_CLAUSE_3.3]" not in s for s in seen)      # judged on the plain text, not the tagged view
    assert all("Excess £150." in s for s in seen)


def test_a_malformed_task_is_recorded_not_fatal(monkeypatch):
    replies = {"Faithfulness": {"claims": []}, "KeyPoints": {"points": [{"index": 0, "label": "correct"}]},
               "Properties": {"referral": False, "uses_retained": "n/a", "reasks": "n/a", "echoes_restricted": False, "predicted_failure": False}}
    monkeypatch.setattr(J.llm, "complete", _fake(replies))
    row = J.score_answer({"scenario_id": "CLM_SCN_047", "system": "A", "answer": "ok"}, SEEDS["CLM_SCN_047"], ["p0", "p1"], "B", cfg={}, run_id="t")
    assert "key_points" in row["errors"] and "properties" in row and "accuracy" not in row


def test_error_records_are_not_judged():
    row = J.score_answer({"scenario_id": "S", "system": "A", "answer": None, "error": "boom"}, SEEDS["CLM_SCN_047"], ["a", "b"], "B", cfg={}, run_id="t")
    assert row["errors"] == {"record": "boom"}


def test_test_split_is_refused_before_the_freeze(monkeypatch):
    monkeypatch.setattr(J, "git_tag_exists", lambda tag: False)
    J.require_frozen({"CLM_SCN_047"})                                        # dev seed: allowed
    with pytest.raises(SystemExit, match="R2"):
        J.require_frozen({"CLM_SCN_001"})


def test_cohen_kappa_and_label_codes(tmp_path):
    from claimcheck.harness import judge_validation as JV
    assert JV.cohen_kappa(["a", "a", "b", "b"], ["a", "a", "b", "b"]) == 1.0
    assert JV.cohen_kappa(["a", "b", "a", "b"], ["b", "a", "b", "a"]) == -1.0
    assert JV._codes("S, U ,c") == ["supported", "unsupported", "contradicted"] and JV._codes("K,O,X") == ["correct", "omitted", "contradicted"]
    import csv
    p = tmp_path / "sheet.csv"
    row = {c: "" for c in JV.COLUMNS}
    row.update({JV.COLUMNS[6]: "1. x -> judge: supported\n2. y -> judge: unsupported", JV.COLUMNS[7]: "S,S",
                JV.COLUMNS[8]: "1. p -> judge: correct", JV.COLUMNS[9]: "K", "judge_referral": "yes", JV.COLUMNS[11]: "yes"})
    with p.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=JV.COLUMNS)
        w.writeheader()
        w.writerow(row)
    res = JV.agreement(p)
    assert res["faithfulness_claims"]["n"] == 2 and res["faithfulness_claims"]["agreement"] == 0.5
    assert res["key_points"]["agreement"] == 1.0 and res["referral"]["n"] == 1


def test_validation_picks_twenty_stratified_scenarios():
    from claimcheck.harness import judge_validation as JV
    ids = [s["scenario_id"] for s in splits.load_scenarios(splits.FROZEN)]
    a = JV.pick_scenarios(ids)
    assert a == JV.pick_scenarios(ids) and len(a) == 20
