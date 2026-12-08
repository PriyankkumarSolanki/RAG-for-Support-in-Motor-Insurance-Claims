"""Post-hoc comparison (D61) on a synthetic run (offline): groups, paired tests, flips, report banner."""
import json

from claimcheck.harness import posthoc as PH
from test_analysis import _det, _jud

LAB, UNL = ["CLM_SCN_201", "CLM_SCN_202"], ["CLM_SCN_203", "CLM_SCN_204"]
SCEN = {**{s: {"prior_context": {"retained_entities": ["ClaimRef: APX-100000"]}} for s in LAB},
        **{s: {"prior_context": {"retained_entities": ["APX-100000", "ZZ19 ABC"]}} for s in UNL}}


def _write(d, system, success):
    d.mkdir(parents=True, exist_ok=True)
    det = [_det(s, system, False, False, tags=("MEMORY_UTILISATION",)) for s in success]
    jud = []
    for s, ok in success.items():
        j = _jud(s, system, 0.8, 0.7)
        j["properties"]["uses_retained"] = "yes" if ok else "no"
        jud.append(j)
    out = [{"scenario_id": s, "repeat": 0, "timing_ms": {"total": 1}, "usage": {"calls": 1, "cost_usd": 0.004},
            "memory": {"read": ["Claim reference: APX-100000"] * (2 if (system == "B_typed" and s in UNL) else 1) + ["summary: x"]}}
           for s in success]
    for name, rows in (("scores_det", det), ("scores_judge", jud), ("outputs", out)):
        (d / f"{name}_{system}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))


def test_posthoc_compare_groups_tests_and_report(tmp_path):
    main, post = tmp_path / "main", tmp_path / "post"
    _write(main, "A", {s: True for s in LAB + UNL})
    _write(main, "B", {**{s: True for s in LAB}, **{s: False for s in UNL}})
    _write(post, "B_typed", {s: True for s in LAB + UNL})
    r = PH.compare(main, post, scenarios=SCEN)
    assert r["post_hoc"] and r["groups"] == {"all": 4, "labelled": 2, "unlabelled": 2}
    mu = r["metrics"]["unlabelled"]
    assert mu["B"]["memory_utilisation"]["num"] == 0 and mu["B_typed"]["memory_utilisation"]["num"] == 2
    t = r["tests"]["unlabelled"]["B_typed_vs_B"]["memory_success"]
    assert t["b_x_only"] == 2 and t["c_y_only"] == 0
    assert r["flips"]["unlabelled"]["B_typed_vs_B"] == {"x_only": UNL, "y_only": []}
    assert r["flips"]["labelled"]["B_typed_vs_B"] == {"x_only": [], "y_only": []}
    assert r["store_entities"] == {"B": {"all": 4, "labelled": 2, "unlabelled": 2}, "B_typed": {"all": 6, "labelled": 2, "unlabelled": 4}}
    md = (post / "posthoc_report.md").read_text()
    assert md.startswith("# POST HOC") and "after the test results had been seen" in md


def test_posthoc_control_run_adds_rerun_contrasts_and_identity_counts(tmp_path):
    main, post, ctrl = tmp_path / "main", tmp_path / "post", tmp_path / "ctrl"
    _write(main, "A", {s: True for s in LAB + UNL})
    _write(main, "B", {**{s: True for s in LAB}, **{s: False for s in UNL}})
    _write(post, "B_typed", {s: True for s in LAB + UNL})
    _write(ctrl, "B", {LAB[0]: True, LAB[1]: False, **{s: False for s in UNL}})   # the same system, one labelled record lost
    out = ctrl / "outputs_B.jsonl"   # give the rerun a different first draft on one scenario
    rows = [json.loads(line) for line in out.read_text().splitlines()]
    for r in rows:
        r["drafts"] = ["other words" if r["scenario_id"] == LAB[1] else None]
    out.write_text("".join(json.dumps(r) + "\n" for r in rows))
    r = PH.compare(main, post, scenarios=SCEN, control_dir=ctrl)
    assert r["systems"] == ["A", "B", "B_rerun", "B_typed"] and r["control_run"] == "ctrl"
    assert set(r["tests"]["all"]) == {"B_typed_vs_B", "B_typed_vs_A", "B_typed_vs_B_rerun", "B_rerun_vs_B"}
    assert r["flips"]["labelled"]["B_rerun_vs_B"] == {"x_only": [], "y_only": [LAB[1]]}
    assert r["flips"]["unlabelled"]["B_typed_vs_B_rerun"] == {"x_only": UNL, "y_only": []}
    assert r["store_entities"]["B_rerun"] == r["store_entities"]["B"]
    ident = r["identical"]["B_vs_B_rerun"]["labelled"]
    assert ident["n"] == 2 and ident["memory_read"] == 2 and ident["first_draft"] == 1
    assert set(r["cost_usd"]) == {"B_typed", "B_rerun"}
    md = (post / "posthoc_report.md").read_text()
    assert "B rerun (control)" in md and "**Control:**" in md and "B rerun (control) vs B (frozen)" in md
