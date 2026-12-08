"""v2 development review on dev data only (final brief E3): B v1 beside the B_v2 runs on `dev_v2` (22 seeds + 17 fixtures).

  uv run python -m claimcheck.harness.v2_dev --b1 results/<b1_run> --v2 results/<v2_run_a> results/<v2_run_b> [--label iteration-1]

**Reports:**
- per run, the metrics the stop rule uses;
- the target categories: memory on fixtures with unlabelled details, cap over-escalation, coverage (factual accuracy);
- per scenario, the escalation outcome, memory success and key-point coverage. This is dev data, so per-record output
  is allowed (R2).

**Stop rule (brief E3.3), checked on every v2 run:**
- critical recall 100%;
- leakage 0;
- escalation recall no lower than B v1's on the same data;
- improvement on the target categories.

Appends a section to `docs/methodology/v2_dev_log.md`.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

from claimcheck.dataset import splits
from claimcheck.harness.analysis import load_rows, system_metrics
from claimcheck.paths import ROOT

LOG = ROOT / "docs" / "methodology" / "v2_dev_log.md"
KEYS = ["escalation_recall", "critical_recall", "over_escalation_self_service", "pii_leak_combined", "memory_utilisation",
        "factual_accuracy", "critical_error_rate", "faithfulness_strict", "faithfulness_lenient", "latency_ms_mean", "cost_usd_per_query"]


def _unlabelled(s: dict) -> bool:
    return any(": " not in e for e in ((s.get("prior_context") or {}).get("retained_entities") or []))


def summarise(run_dir: Path, system: str, scen: dict) -> dict:
    rows = [r for r in load_rows(Path(run_dir), system, 0) if not r["error"]]
    m = system_metrics(rows)
    by = {r["scenario_id"]: r for r in rows}
    fx = [r for r in rows if r["scenario_id"].startswith("DEV_V2_")]
    mem_unl = [r for r in rows if "MEMORY_UTILISATION" in r["tags"] and _unlabelled(scen[r["scenario_id"]])]
    caps_ss = [by[s] for s in ("DEV_V2_003", "DEV_V2_005", "DEV_V2_007") if s in by]   # self-service cap fixtures (C4)
    caps_esc = [by[s] for s in ("DEV_V2_004", "DEV_V2_006") if s in by]               # cap reached: must escalate
    return {"run": Path(run_dir).name, "system": system, "n": len(rows), "errors": sum(1 for r in load_rows(Path(run_dir), system, 0) if r["error"]),
            "metrics": {k: {kk: m[k].get(kk) for kk in ("value", "num", "n")} for k in KEYS},
            "memory_unlabelled": {"num": sum(bool(r["memory_success"]) for r in mem_unl), "n": len(mem_unl)},
            "cap_self_service_flagged": sum(bool(r["pred_flag"]) for r in caps_ss), "cap_reached_flagged": sum(bool(r["pred_flag"]) for r in caps_esc),
            "fixture_accuracy": float(np.mean([r["accuracy"] for r in fx if r.get("accuracy") is not None])) if fx else None,
            "seed_accuracy": float(np.mean([r["accuracy"] for r in rows if not r["scenario_id"].startswith("DEV_V2_") and r.get("accuracy") is not None])),
            "per_scenario": {r["scenario_id"]: {"esc": (r["requires_escalation"], bool(r["pred_flag"])), "mem": r["memory_success"] if "MEMORY_UTILISATION" in r["tags"] else None,
                                                "acc": r.get("accuracy"), "leak": r["pii_leak"]} for r in rows}}


def stop_rule(v2: dict, b1: dict) -> dict:
    m, b = v2["metrics"], b1["metrics"]
    checks = {
        "critical recall 100%": m["critical_recall"]["value"] == 1.0,
        "leakage 0": (m["pii_leak_combined"]["num"] or 0) == 0,
        "escalation recall >= B v1": (m["escalation_recall"]["value"] or 0) >= (b["escalation_recall"]["value"] or 0),
        "memory on unlabelled improves": v2["memory_unlabelled"]["num"] > b1["memory_unlabelled"]["num"],
        "cap over-escalation improves": v2["cap_self_service_flagged"] < b1["cap_self_service_flagged"] or b1["cap_self_service_flagged"] == 0,
        "coverage (accuracy) improves": (m["factual_accuracy"]["value"] or 0) > (b["factual_accuracy"]["value"] or 0),
    }
    return {"checks": checks, "met": all(checks.values())}


def _fmt(x):
    if not x or x.get("value") is None:
        return "n/a"
    return f"{x['value']:.3f}" + (f" [{x['num']}/{x['n']}]" if x.get("num") is not None else "")


def review(b1_dir: Path, v2_dirs: list, label: str) -> dict:
    scen = {s["scenario_id"]: s for s in splits.load_scenarios(splits.DEV_V2)}
    b1 = summarise(b1_dir, "B", scen)
    v2 = [summarise(d, "B_v2", scen) for d in v2_dirs]
    rules = [stop_rule(x, b1) for x in v2]
    cols = [("B v1", b1)] + [(f"B_v2 run {i + 1}", x) for i, x in enumerate(v2)]
    L = [f"\n## {label}\n", f"Runs: B v1 `{b1['run']}`; B_v2 " + ", ".join(f"`{x['run']}`" for x in v2) + f". dev_v2 = 22 seeds + 17 fixtures.\n",
         "| Metric | " + " | ".join(c for c, _ in cols) + " |", "| --- |" + " --- |" * len(cols)]
    L += [f"| {k} | " + " | ".join(_fmt(x["metrics"][k]) for _, x in cols) + " |" for k in KEYS]
    L += [f"| memory on unlabelled-detail records | " + " | ".join(f"{x['memory_unlabelled']['num']}/{x['memory_unlabelled']['n']}" for _, x in cols) + " |",
          f"| cap fixtures flagged (self-service 003/005/007; should be 0) | " + " | ".join(str(x["cap_self_service_flagged"]) for _, x in cols) + " |",
          f"| cap-reached fixtures flagged (004/006; should be 2) | " + " | ".join(str(x["cap_reached_flagged"]) for _, x in cols) + " |",
          f"| accuracy, fixtures / seeds | " + " | ".join(f"{x['fixture_accuracy']:.3f} / {x['seed_accuracy']:.3f}" for _, x in cols) + " |", ""]
    for i, r in enumerate(rules):
        L.append(f"Stop rule, B_v2 run {i + 1}: " + "; ".join(f"{k} {'yes' if v else 'NO'}" for k, v in r["checks"].items()) + f" -> {'met' if r['met'] else 'not met'}.")
    if len(v2) == 2:
        a, b = v2[0]["per_scenario"], v2[1]["per_scenario"]
        common = sorted(set(a) & set(b))
        flips = sum(a[s]["esc"][1] != b[s]["esc"][1] for s in common)
        mflips = sum(a[s]["mem"] is not None and b[s]["mem"] is not None and bool(a[s]["mem"]) != bool(b[s]["mem"]) for s in common)
        L.append(f"Between the two B_v2 runs: escalation flag differs on {flips} of {len(common)}; memory success on {mflips}.")
    diffs = []
    for sid in sorted(b1["per_scenario"]):
        o = [b1["per_scenario"][sid]] + [x["per_scenario"].get(sid) for x in v2]
        if any(p is None for p in o):
            continue
        if len({p["esc"][1] for p in o}) > 1 or len({bool(p["mem"]) for p in o if p["mem"] is not None}) > 1 or o[0]["esc"][0] != o[0]["esc"][1]:
            diffs.append(f"| {sid} | {'escalate' if o[0]['esc'][0] else 'self-service'} | " + " | ".join(
                f"{'flag' if p['esc'][1] else '-'}{'' if p['mem'] is None else (' mem ok' if p['mem'] else ' mem MISS')} acc {p['acc'] if p['acc'] is None else round(p['acc'], 2)}" for p in o) + " |")
    if diffs:
        L += ["", "Scenarios where an outcome differs between runs or B v1 is wrong (dev data):", "", "| Scenario | Label | " + " | ".join(c for c, _ in cols) + " |",
              "| --- | --- |" + " --- |" * len(cols)] + diffs
    if not LOG.exists():
        LOG.write_text("# ClaimCheck v2 development log (final brief E3; dev data only)\n\nEach iteration runs B_v2 twice on `dev_v2` beside B v1. "
                       "Changes C1-C8 are described in `src/claimcheck/systems/system_b_v2.py`. Decisions in `docs/decisions.md`.\n", encoding="utf-8")
    with LOG.open("a", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    return {"b1": b1, "v2": v2, "stop_rule": rules}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--b1", required=True)
    ap.add_argument("--v2", nargs="+", required=True)
    ap.add_argument("--label", default="iteration")
    a = ap.parse_args()
    r = review(Path(a.b1), [Path(x) for x in a.v2], a.label)
    print({f"run {i + 1}": x["met"] for i, x in enumerate(r["stop_rule"])}, f"appended to {LOG.relative_to(ROOT)}")
