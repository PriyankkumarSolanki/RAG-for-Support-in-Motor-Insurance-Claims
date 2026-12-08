"""POST HOC (final brief A9, E5 step 4): B v2 run once on the original 200, beside the frozen A and B v1.

  uv run python -m claimcheck.harness.posthoc_v2 results/<main_run_id> results/<a9_run_id>

**What it is:**
- A reference only. v2 was designed after the v1 test results had been seen (C1-C8 address v1's failures on the 200)
  and was developed on the 22 dev seeds.
- So this comparison never counts as evidence for v2. That is the confirmation set's job (E5, D70).
- The frozen main-run results stand unchanged.

**Inputs:**
- A and B rows: the frozen main run, repeat 0.
- B_v2 rows: the A9 run.
- All rows carry outputs, deterministic scores and judge scores, on the same scenarios.

**Groups:**
- `all`: the 200;
- `test`: the 178 not used in development;
- `dev`: the 22 seeds, which v2 was tuned on (shown for completeness);
- `unlabelled`: records with at least one unlabelled retained detail (as in `posthoc.unlabelled`).

**Tests:**
- B v2 vs B v1 and B v2 vs A: McNemar exact on the binary outcomes, Wilcoxon on the scores (`posthoc.paired`).
- p values are unadjusted and descriptive: post hoc, no significance claim.
- Single runs on different days: run-to-run variation of an unchanged system is in `reports/variance_v1.md` and the
  D62 control.

**Writes:** `posthoc_v2_comparison.json` and `posthoc_v2_report.md` into the A9 run folder. Every number is computed here
from logged outputs (R1).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from claimcheck.common.config import load_config
from claimcheck.dataset import splits
from claimcheck.harness.analysis import _jsonl, is_critical, load_rows, system_metrics
from claimcheck.harness.posthoc import METRICS, _fmt, _p, paired, unlabelled

LABELS = {"A": "A (frozen)", "B": "B v1 (frozen)", "B_v2": "B v2 (post hoc)"}
EXTRA = [("escalation_precision", "Escalation precision"), ("contradiction_rate", "Contradiction rate")]


def compare(main_dir: Path, a9_dir: Path, scenarios: dict | None = None, dev_ids: set | None = None) -> dict:
    main_dir, a9_dir = Path(main_dir), Path(a9_dir)
    scen = scenarios or {s["scenario_id"]: s for s in splits.load_scenarios(splits.FROZEN)}
    dev = dev_ids if dev_ids is not None else set(splits.dev_ids(load_config()))
    v2 = [r for r in load_rows(a9_dir, "B_v2") if r["scenario_id"] in scen]
    ids = {r["scenario_id"] for r in v2}
    rows = {"A": [r for r in load_rows(main_dir, "A") if r["scenario_id"] in ids],
            "B": [r for r in load_rows(main_dir, "B") if r["scenario_id"] in ids], "B_v2": v2}
    groups = {"all": lambda sid: True, "test": lambda sid: sid not in dev, "dev": lambda sid: sid in dev,
              "unlabelled": lambda sid: unlabelled(scen[sid])}
    keys = dict(METRICS + EXTRA)
    res = {"post_hoc": True, "decision": "D71", "main_run": main_dir.name, "a9_run": a9_dir.name, "systems": list(rows),
           "scenarios": len(ids), "errors": {s: sum(bool(r["error"]) for r in rs) for s, rs in rows.items()},
           "judged": {s: sum(bool(r.get("judged")) for r in rs if not r["error"]) for s, rs in rows.items()},
           "groups": {g: sum(f(i) for i in ids) for g, f in groups.items()}, "metrics": {}, "tests": {}, "critical_misses": {}}
    for g, f in groups.items():
        sub = {s: [r for r in rs if f(r["scenario_id"])] for s, rs in rows.items()}
        res["metrics"][g] = {s: {k: v for k, v in system_metrics(rs).items() if k in keys} for s, rs in sub.items()}
        res["tests"][g] = {"B_v2_vs_B": paired(sub["B_v2"], sub["B"]), "B_v2_vs_A": paired(sub["B_v2"], sub["A"])}
    for s, rs in rows.items():
        res["critical_misses"][s] = sorted(r["scenario_id"] for r in rs if not r["error"] and is_critical(r) and not r["pred_flag"])
    outs, judge = _jsonl(a9_dir / "outputs_B_v2.jsonl"), _jsonl(a9_dir / "scores_judge_B_v2.jsonl")
    res["cost_usd"] = {"sut": round(sum((r.get("usage") or {}).get("cost_usd", 0) or 0 for r in outs), 4),
                       "judge": round(sum(r.get("cost_usd", 0) or 0 for r in judge), 4)}
    (a9_dir / "posthoc_v2_comparison.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    report(res, a9_dir / "posthoc_v2_report.md")
    return res


def report(r: dict, path: Path) -> Path:
    sys_ = r["systems"]
    L = ["# POST HOC: B v2 on the original 200, beside the frozen A and B v1 (final brief A9; D71)", "",
         "**Reference only.** v2 was designed after the v1 test results had been seen and was developed on the 22 dev seeds, so "
         "this comparison is not evidence for v2. The pre-registered decision on the confirmation set keeps B v1 as the final model "
         f"(D70). The frozen results in `results/{r['main_run']}/report.md` stand unchanged.", "",
         f"Runs: A and B v1 from the frozen main run `{r['main_run']}` (repeat 0); B v2 from `{r['a9_run']}` (one run, cache off, same SUT "
         "host, index, judge and answer keys). The runs are a day apart, and single runs vary (`reports/variance_v1.md`, D62), "
         "so small differences are not interpreted. p values are unadjusted and descriptive.", "",
         f"Scenarios: {r['scenarios']} (test {r['groups']['test']}, dev seeds {r['groups']['dev']}, "
         f"with an unlabelled retained detail {r['groups']['unlabelled']}). Errors: "
         + ", ".join(f"{LABELS[s]} {n}" for s, n in r["errors"].items()) + ". Judge-scored: "
         + ", ".join(f"{LABELS[s]} {n}" for s, n in r["judged"].items()) + ".", ""]
    for g, title in (("test", "Test {n} (not used in development; the fairer view)"), ("all", "All {n}"),
                     ("unlabelled", "Records with an unlabelled retained detail ({n})"), ("dev", "Dev seeds ({n}; v2 was tuned on these)")):
        if not r["groups"].get(g):
            continue
        title = title.format(n=r["groups"][g])
        m = r["metrics"][g]
        L += [f"## {title}", "", "| Metric | " + " | ".join(LABELS[s] for s in sys_) + " |", "| --- |" + " --- |" * len(sys_)]
        for k, label in METRICS + EXTRA:
            if any(m[s].get(k) for s in sys_):
                L.append(f"| {label} | " + " | ".join(_fmt(m[s].get(k)) for s in sys_) + " |")
        L += ["", "| Paired test | " + " | ".join(r["tests"][g]["B_v2_vs_B"]) + " |", "| --- |" + " --- |" * len(r["tests"][g]["B_v2_vs_B"])]
        for pair, label in (("B_v2_vs_B", "B v2 vs B v1"), ("B_v2_vs_A", "B v2 vs A")):
            L.append(f"| {label} | " + " | ".join(_p(t) for t in r["tests"][g][pair].values()) + " |")
        L.append("")
    L += ["## Critical cases not escalated", ""] + [f"- {LABELS[s]}: {', '.join(v) if v else 'none'}" for s, v in r["critical_misses"].items()]
    L += ["", f"Cost of the A9 run: SUT USD {r['cost_usd']['sut']}, judge USD {r['cost_usd']['judge']}.", ""]
    path.write_text("\n".join(L) + "\n", encoding="utf-8")
    return path


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("main_run")
    ap.add_argument("a9_run")
    a = ap.parse_args()
    out = compare(Path(a.main_run), Path(a.a9_run))
    print(f"wrote {Path(a.a9_run) / 'posthoc_v2_report.md'}; scenarios {out['scenarios']}; errors {out['errors']}; judged {out['judged']}")
