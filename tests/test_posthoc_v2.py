"""A9 post-hoc comparison (B v2 on the original 200) on a synthetic run (offline): groups, tests, critical misses, banner."""
import json

from claimcheck.harness import posthoc_v2 as P
from test_analysis import _det, _jud

IDS = [f"CLM_SCN_{i:03d}" for i in range(1, 9)]
DEV = {"CLM_SCN_001", "CLM_SCN_002"}
ESC = {"CLM_SCN_003", "CLM_SCN_004"}
SCEN = {s: {"prior_context": {"retained_entities": ["APX-100000"] if s == "CLM_SCN_005" else ["ClaimRef: APX-1"]}} for s in IDS}


def _write(d, system, flag_fn):
    d.mkdir(parents=True, exist_ok=True)
    det = [_det(s, system, s in ESC, flag_fn(s)) for s in IDS]
    jud = [_jud(s, system, 0.8, 0.7) for s in IDS]
    out = [{"scenario_id": s, "repeat": 0, "timing_ms": {"total": 1}, "usage": {"calls": 1, "cost_usd": 0.004}} for s in IDS]
    for name, rows in (("scores_det", det), ("scores_judge", jud), ("outputs", out)):
        (d / f"{name}_{system}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))


def test_posthoc_v2_groups_tests_misses_and_banner(tmp_path):
    main, a9 = tmp_path / "main", tmp_path / "a9"
    _write(main, "A", lambda s: False)
    _write(main, "B", lambda s: s in ESC)
    _write(a9, "B_v2", lambda s: s == "CLM_SCN_003")                  # misses one critical case
    r = P.compare(main, a9, scenarios=SCEN, dev_ids=DEV)
    assert r["post_hoc"] and r["groups"] == {"all": 8, "test": 6, "dev": 2, "unlabelled": 1}
    assert r["critical_misses"] == {"A": ["CLM_SCN_003", "CLM_SCN_004"], "B": [], "B_v2": ["CLM_SCN_004"]}
    assert r["metrics"]["test"]["B_v2"]["critical_recall"]["num"] == 1 and r["metrics"]["test"]["B"]["critical_recall"]["num"] == 2
    t = r["tests"]["all"]["B_v2_vs_B"]["escalation_correct"]
    assert t["b_x_only"] == 0 and t["c_y_only"] == 1
    assert r["errors"] == {"A": 0, "B": 0, "B_v2": 0} and r["judged"]["B_v2"] == 8 and r["cost_usd"]["sut"] == 0.032
    text = (a9 / "posthoc_v2_report.md").read_text()
    assert text.startswith("# POST HOC") and "Reference only." in text and "## Test 6 (not used in development" in text
