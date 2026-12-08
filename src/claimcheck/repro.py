"""Offline reproduction (final brief G1): rebuild every metric, table, figure and report from saved outputs and score
files, with no API key, and check that the rebuilt files match the committed ones.

  uv run python -m claimcheck.repro --offline

**Steps.** The model outputs and judge scores are copied into a temporary folder; nothing committed is overwritten.
1. The sampling plans (v1 md5; the confirmation plan, if committed) and the frozen dataset's SHA-256.
2. Phase 4, main run and stability run: deterministic scores, then analysis (metrics, tests, tables), then figures,
   then report.md and the failure gallery.
3. Post hoc (D61) and its control (D62): the comparison and its report.
4. Phase C analyses: escalation errors (C4), variance (C6), completeness (C5). For C5 the first-draft key-point labels
   are taken from the committed per-scenario rows, so no judge call is made.
5. Cross-model judge agreement (D72): rebuilt from the committed second-judge score files and the cost ledger.

JSON is compared after rounding floats to 9 decimal places; every other file is compared byte for byte. Writes
`reports/repro_check.md` and exits 1 on any mismatch.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import shutil
import sys
import tempfile
from pathlib import Path

from claimcheck.paths import ROOT

MAIN = ROOT / "results" / "20261122-2349_e5e1ea7_p4main"
STAB = ROOT / "results" / "20261122-2349_e5e1ea7_p4stab"
POSTHOC = ROOT / "results" / "20261123-0820_d58dfd0_p4posthoc"
CONTROL = ROOT / "results" / "20261123-1111_8c8a326_p4control"
DATASET_SHA = "bc0c8cdc7f38bd1e3abc827ea7fb049705cea093b0d170ccec102606017f2cee"
CONFIRM_SHA = "a42be1b1f6aba73d37f0283f2f314960cf131a341191bbf774362b2738945e0a"   # tag dataset-confirm-v1 (D66)
PLAN_MD5 = "a28d69fcffae8c632e714add5a69c426"
INPUTS = ("outputs_*.jsonl", "scores_judge_*.jsonl", "run_manifest.json", "judge_agreement.json")


def _round(x):
    if isinstance(x, float):
        return "NaN" if x != x else round(x, 9)   # NaN equals NaN here (undefined odds ratios in the fairness table)
    if isinstance(x, dict):
        return {k: _round(v) for k, v in x.items()}
    if isinstance(x, list):
        return [_round(v) for v in x]
    return x


def same(a: Path, b: Path) -> bool:
    if not (a.exists() and b.exists()):
        return False
    if a.suffix == ".json":
        return _round(json.loads(a.read_text(encoding="utf-8"))) == _round(json.loads(b.read_text(encoding="utf-8")))
    return a.read_bytes() == b.read_bytes()


def copy_inputs(src: Path, dst: Path) -> Path:
    dst.mkdir(parents=True, exist_ok=True)
    for pat in INPUTS:
        for f in src.glob(pat):
            shutil.copy2(f, dst / f.name)
    return dst


class Check:
    def __init__(self):
        self.rows = []

    def add(self, item: str, ok: bool, note: str = "") -> None:
        self.rows.append((item, ok, note))
        print(f"{'ok  ' if ok else 'FAIL'} {item}{(' (' + note + ')') if note else ''}", flush=True)

    def compare_dir(self, label: str, committed: Path, rebuilt: Path, names: list) -> None:
        for n in names:
            self.add(f"{label}/{n}", same(committed / n, rebuilt / n))

    @property
    def failed(self) -> list:
        return [r for r in self.rows if not r[1]]


def _plans(chk: Check) -> None:
    from claimcheck.dataset import build_plan
    buf = io.StringIO(newline="")
    w = csv.DictWriter(buf, fieldnames=build_plan.ORIGINAL_COLUMNS, extrasaction="ignore")
    w.writeheader()
    w.writerows(build_plan.build())
    chk.add("sampling plan, original 14 columns (md5)", hashlib.md5(buf.getvalue().encode()).hexdigest() == PLAN_MD5)
    conf = ROOT / "data" / "confirm_plan.csv"
    if conf.exists():
        rows = build_plan.build(8005, 100, "CNF_SCN")
        fields = ["scenario_id"] + [k for k in rows[0] if k != "scenario_id"]
        buf = io.StringIO(newline="")
        w = csv.DictWriter(buf, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
        chk.add("confirmation plan (data/confirm_plan.csv)", conf.read_bytes() == buf.getvalue().encode("utf-8"))
    ds = ROOT / "data" / "motor_claims_rag_eval_200.json"
    chk.add("dataset SHA-256 (dataset-v1.0)", hashlib.sha256(ds.read_bytes()).hexdigest() == DATASET_SHA)
    cf = ROOT / "data" / "confirm_100.json"
    if cf.exists():
        chk.add("confirmation set SHA-256 (dataset-confirm-v1)", hashlib.sha256(cf.read_bytes()).hexdigest() == CONFIRM_SHA)


def _phase4(chk: Check, tmp: Path) -> tuple:
    from claimcheck.harness import analysis, evaluate, figures, gallery, report
    main, stab = copy_inputs(MAIN, tmp / MAIN.name), copy_inputs(STAB, tmp / STAB.name)
    evaluate.evaluate(main)
    evaluate.evaluate(stab)
    det = sorted(p.name for p in MAIN.glob("scores_det_*.jsonl"))
    chk.compare_dir("main", MAIN, main, det + ["metrics_det.json"])
    chk.compare_dir("stability", STAB, stab, sorted(p.name for p in STAB.glob("scores_det_*.jsonl")) + ["metrics_det.json"])
    analysis.analyse(main, stab)
    chk.compare_dir("main", MAIN, main, ["analysis.json", "metrics.json"])
    chk.compare_dir("main/tables", MAIN / "tables", main / "tables", sorted(p.name for p in (MAIN / "tables").iterdir()))
    figures.make(main)
    chk.compare_dir("main/figures", MAIN / "figures", main / "figures", sorted(p.name for p in (MAIN / "figures").iterdir()))
    report.build(main)
    chk.compare_dir("main", MAIN, main, ["report.md"])
    gallery.build(main)
    chk.compare_dir("main", MAIN, main, ["failure_gallery.md"])
    return main, stab


def _posthoc(chk: Check, tmp: Path, main: Path) -> Path | None:
    if not (POSTHOC.exists() and CONTROL.exists()):
        return None
    from claimcheck.harness import evaluate, posthoc
    ph, ct = copy_inputs(POSTHOC, tmp / POSTHOC.name), copy_inputs(CONTROL, tmp / CONTROL.name)
    evaluate.evaluate(ph)
    evaluate.evaluate(ct)
    posthoc.compare(main, ph, control_dir=ct)
    # the report names its folders; the rebuilt ones sit in a temporary directory with the same names
    chk.compare_dir("posthoc", POSTHOC, ph, ["posthoc_comparison.json", "posthoc_report.md"])
    return ct


def _phase_c(chk: Check, main: Path, stab: Path, control: Path | None) -> None:
    from claimcheck.harness import completeness, escalation_errors, variance
    esc = escalation_errors.analyse(main)
    chk.add("reports/escalation_errors_v1.json", _round(json.loads(json.dumps(esc))) ==
            _round(json.loads((ROOT / "reports" / "escalation_errors_v1.json").read_text(encoding="utf-8"))))
    if control is not None:
        var = variance.analyse(main, stab, control)
        committed = json.loads((ROOT / "reports" / "variance_v1.json").read_text(encoding="utf-8"))
        chk.add("reports/variance_v1.json", _round(json.loads(json.dumps(var))) == _round(committed))
    comp = json.loads((ROOT / "reports" / "completeness_v1.json").read_text(encoding="utf-8"))
    chk.add("reports/completeness_v1.json (length vs coverage)", _round(completeness.length_vs_coverage(main)) == _round(comp["length_vs_coverage"]))
    keys = json.loads((ROOT / "data" / "answer_keys.json").read_text(encoding="utf-8"))["keys"]
    for system, res in comp["omitted"].items():
        stored = {r["scenario_id"]: r["draft"] for r in res["per_scenario"] if r["draft_differs"] and r["draft"] is not None}
        again = completeness.omitted_breakdown(main, system, keys, _StoredJudge(main, system, stored))
        chk.add(f"reports/completeness_v1.json (omitted, {system})", again["groups"] == res["groups"] and again["drafts_judged"] == res["drafts_judged"])



def _crossmodel(chk: Check, tmp: Path) -> None:
    committed = ROOT / "reports" / "judge_crossmodel.json"
    if not committed.exists():
        return
    from claimcheck.harness import judge_crossmodel as X
    out = tmp / "judge_crossmodel.md"
    X.agree(out_md=out)
    chk.add("reports/judge_crossmodel.json", same(committed, out.with_suffix(".json")))
    chk.add("reports/judge_crossmodel.md", same(committed.with_suffix(".md"), out))


class _StoredJudge:
    """Replays the committed first-draft key-point labels in scenario order (offline C5 check)."""

    def __init__(self, run_dir: Path, system: str, stored: dict):
        from claimcheck.harness.analysis import _jsonl
        judged = sorted(r["scenario_id"] for r in _jsonl(run_dir / f"scores_judge_{system}.jsonl") if r.get("repeat", 0) == 0)
        self.queue = [stored[s] for s in judged if s in stored]

    def __call__(self, text, points):
        return self.queue.pop(0)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--offline", action="store_true", required=True, help="rebuild from saved outputs only (no API key needed)")
    ap.parse_args()
    chk = Check()
    with tempfile.TemporaryDirectory(prefix="claimcheck_repro_") as d:
        tmp = Path(d)
        _plans(chk)
        main_dir, stab_dir = _phase4(chk, tmp)
        control = _posthoc(chk, tmp, main_dir)
        _phase_c(chk, main_dir, stab_dir, control)
        _crossmodel(chk, tmp)
    lines = ["# Offline reproduction check (final brief G1)", "", "`uv run python -m claimcheck.repro --offline` rebuilt every artefact below from "
             "saved outputs and judge scores, with no API key, in a temporary folder, and compared it with the committed file.", "",
             f"Result: **{len(chk.rows) - len(chk.failed)} of {len(chk.rows)} match**.", "", "| Artefact | Match |", "| --- | --- |"]
    lines += [f"| {i} | {'yes' if ok else '**NO**'}{(' (' + n + ')') if n else ''} |" for i, ok, n in chk.rows]
    (ROOT / "reports" / "repro_check.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\n{len(chk.rows) - len(chk.failed)} of {len(chk.rows)} artefacts match; report: reports/repro_check.md")
    return 1 if chk.failed else 0


if __name__ == "__main__":
    sys.exit(main())
