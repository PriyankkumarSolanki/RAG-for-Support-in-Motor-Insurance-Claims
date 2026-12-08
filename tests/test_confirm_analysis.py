"""Confirmation analysis and the adoption rule (final brief E5), offline on a synthetic 3-repeat run."""
import json

from claimcheck.harness import confirm_analysis as CA
from test_analysis import _det, _jud

IDS = [f"CNF_SCN_{i:03d}" for i in range(1, 31)]
ESC = set(IDS[:10])
MEM = set(IDS[10:16])
SCEN = {s: {"scenario_id": s, "prior_context": {"retained_entities": ["APX-100000"] if s in MEM else []}} for s in IDS}


def _write(d, system, flag_fn, acc_fn, reps=3):
    det, jud = [], []
    for rep in range(reps):
        for s in IDS:
            r = _det(s, system, s in ESC, flag_fn(s, rep), tags=(("ESCALATION",) if s in ESC else ("SELF_SERVICE",)) + (("MEMORY_UTILISATION",) if s in MEM else ()))
            r.update(repeat=rep, payment_population=False, payment_stored=False)
            det.append(r)
            j = _jud(s, system, 0.8, acc_fn(s, rep))
            j["repeat"] = rep
            jud.append(j)
    (d / f"scores_det_{system}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in det))
    (d / f"scores_judge_{system}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in jud))
    (d / f"outputs_{system}.jsonl").write_text("".join(json.dumps({"scenario_id": s, "repeat": rep, "timing_ms": {"total": 1}, "usage": {"calls": 1}}) + "\n"
                                                       for rep in range(reps) for s in IDS))


def _run(tmp_path, v2_flag):
    _write(tmp_path, "A", lambda s, rep: False, lambda s, rep: 0.6)
    over = set(IDS[10:18])                                         # B v1 over-escalates 8 self-service scenarios in every repeat
    _write(tmp_path, "B", lambda s, rep: s in ESC or s in over, lambda s, rep: 0.7)
    _write(tmp_path, "B_v2", v2_flag, lambda s, rep: 0.7)
    return CA.analyse(tmp_path, scenarios=SCEN, disputed=set())


def test_v2_is_adopted_when_every_condition_holds(tmp_path):
    r = _run(tmp_path, lambda s, rep: s in ESC)                    # same recall, no over-escalation
    a = r["adoption"]
    assert a["1_critical_recall_100_every_repeat"]["pass"] and a["2_mean_leakage_count_le_B_v1"]["pass"]
    assert a["3_mean_escalation_recall_ge_B_v1_minus_0.05"]["pass"] and a["4_improvement"]["better"] == ["over_escalation"]
    assert a["final_model"] == "B_v2" and r["hypotheses"]["H3"] is True and r["hypotheses"]["H5"] is False
    assert r["families"]["REPL"]["tests"]["escalation_recall"]["direction"] == "x better" and r["hypotheses"]["H8"] is False   # PII and errors equal
    assert r["families"]["SEC"]["memory_unlabelled"]["n_pairs"] == 6 and r["families"]["SEC"]["memory_unlabelled"]["p"] == 1.0   # 6 >= 5: testable, no difference
    assert r["flip_rate"]["B"]["flips"] == 0 and r["flip_rate"]["B_v2"]["flips"] == 0 and r["hypotheses"]["H7"] is False
    CA.write(r, tmp_path, tmp_path / "decision.md")
    assert "**Final model: B_v2**" in (tmp_path / "decision.md").read_text() and (tmp_path / "report.md").exists()


def test_one_missed_critical_case_in_one_repeat_keeps_b_v1(tmp_path):
    r = _run(tmp_path, lambda s, rep: s in ESC and not (s == IDS[0] and rep == 1))
    assert r["adoption"]["1_critical_recall_100_every_repeat"]["pass"] is False and r["adoption"]["final_model"] == "B"


def test_flip_counts_need_two_repeats_and_count_differing_outcomes():
    rows = {0: {"S": {"pred_flag": True, "critical_error": False, "memory_success": None, "pii_leak": False, "tags": [], "pii_population": False}},
            1: {"S": {"pred_flag": False, "critical_error": False, "memory_success": None, "pii_leak": False, "tags": [], "pii_population": False}}}
    assert CA.flip_counts(rows) == {"S": 1} and CA.flip_counts({0: rows[0]}) == {}


def test_incomplete_judge_scoring_gives_no_decision(tmp_path):
    _run(tmp_path, lambda s, rep: s in ESC)
    p = tmp_path / "scores_judge_B_v2.jsonl"
    p.write_text("".join(p.read_text().splitlines(keepends=True)[:-5]))   # judging stopped 5 records short
    r = CA.analyse(tmp_path, scenarios=SCEN, disputed=set())
    assert r["complete"] is False and r["adoption"]["final_model"] is None
    assert r["completeness"]["B_v2"] == {"rows": 90, "judged": 85} and r["completeness"]["B"] == {"rows": 90, "judged": 90}
    assert "per_repeat" not in r and "families" not in r                        # no statistic from partial scores
    CA.write(r, tmp_path, tmp_path / "decision.md")
    text = (tmp_path / "decision.md").read_text()
    assert "Incomplete, no decision" in text and "Final model:" not in text and "B v2 85/90" in text
    assert "Incomplete, no decision" in (tmp_path / "report.md").read_text()


def test_complete_scoring_is_marked_complete(tmp_path):
    r = _run(tmp_path, lambda s, rep: s in ESC)
    assert r["complete"] is True and all(c["judged"] == c["rows"] == 90 for c in r["completeness"].values())


def test_v2_vs_a_is_reported_descriptively_and_does_not_change_adoption(tmp_path):
    r = _run(tmp_path, lambda s, rep: s in ESC)
    v = r["families"]["V2A"]
    assert (v["x"], v["y"]) == ("B_v2", "A") and set(v["tests"]) == {"escalation_recall", "critical_error", "pii_leak"}
    assert v["tests"]["escalation_recall"]["direction"] == "x better" and r["adoption"]["final_model"] == "B_v2"
    CA.write(r, tmp_path, tmp_path / "decision.md")
    assert "## Family V2A (descriptive): B v2 vs A" in (tmp_path / "report.md").read_text()
