"""Completeness analysis (final brief C5), offline with a stub judge."""
import json

from claimcheck.harness import completeness as C


def test_omitted_points_are_split_by_what_the_first_draft_had(tmp_path):
    outs = [{"scenario_id": "S1", "drafts": ["Excess is £150 [SEC_3_CLAUSE_3.3]. Cap is £250."], "answer_plain": "Excess is £150.", "verification": {"removed_sentences": ["Cap is £250."]}},
            {"scenario_id": "S2", "drafts": ["Same text."], "answer_plain": "Same text.", "verification": {}},
            {"scenario_id": "S3", "drafts": ["Wrong cap £500."], "answer_plain": "Fine.", "verification": {"removed_sentences": ["Wrong cap £500."]}}]
    jud = [{"scenario_id": "S1", "key_labels": ["correct", "omitted"], "accuracy": 0.5},
           {"scenario_id": "S2", "key_labels": ["omitted", "contradicted"], "accuracy": 0.0},
           {"scenario_id": "S3", "key_labels": ["omitted"], "accuracy": 0.0}]
    for name, rows in (("outputs_B", outs), ("scores_judge_B", jud)):
        (tmp_path / f"{name}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    calls = []

    def judge(text, points):
        calls.append(text)
        return {"Excess is £150. Cap is £250.": ["correct", "correct"], "Wrong cap £500.": ["contradicted"]}[text]
    r = C.omitted_breakdown(tmp_path, "B", {"S1": ["a", "b"], "S2": ["a", "b"], "S3": ["a"]}, judge)
    assert r["groups"] == {"removed by the verifier": 1, "never drafted": 1, "contradicted in the final answer": 1, "drafted wrongly, then removed": 1}
    assert r["drafts_judged"] == 2 and calls == ["Excess is £150. Cap is £250.", "Wrong cap £500."]   # S2 unchanged: no call
