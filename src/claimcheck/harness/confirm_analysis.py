"""Confirmation analysis and the final-model decision (final brief E5), exactly as pre-registered in
docs/preregistration_v2.md (tag prereg-v2). Written and tested before any confirmation output existed.

  uv run python -m claimcheck.harness.confirm_analysis results/<confirm_run_id>

**Input:** one run folder with A, B (v1) and B_v2 on the confirmation set, all repeats, with deterministic and judge
scores. Every metric is the frozen definition (`analysis.system_metrics`).

**Per repeat:** the rate metrics. "Mean" means averaged over the completed repeats.

**Per scenario:** each outcome's mean over repeats.

**Tests (`claimcheck.harness.stats`):**
- Wilcoxon signed-rank on paired per-scenario means, or McNemar exact when both systems have a single repeat;
- α = 0.05, two-sided;
- Holm within each family:
  - **ADOPT:** B_v2 vs B, on over-escalation, memory utilisation and factual accuracy;
  - **REPL:** B vs A, on escalation recall, critical error rate and PII leakage;
  - **SEC:** B_v2 vs B, on memory utilisation on unlabelled-entity records and the per-scenario flip count;
  - **V2A** (descriptive, pre-registration section 6.2; D69): B_v2 vs A on the H8 set (escalation recall, critical error
    rate, PII leakage). It plays no part in the adoption rule.
- CIs: scenario-clustered bootstrap over per-scenario means (10,000 resamples, seed 7005).

**Adoption rule (brief Appendix C, verbatim in the pre-registration), applied mechanically:**
1. B_v2's critical recall is 100% in every repeat.
2. B_v2's mean leakage count is at most B v1's.
3. B_v2's mean escalation recall is at least B v1's minus 0.05.
4. In family ADOPT, at least one metric is significantly better for B_v2 and none is significantly worse.

**Writes:**
- `confirm_analysis.json` and `report.md` in the run folder;
- `docs/final_model_decision.md`.

**Input check (D68, added after the first E4 analysis ran on incomplete judge scores):** every system's error-free records
must all be judge-scored. Otherwise no statistic is computed, the three files say "incomplete, no decision" with the
counts, and the command exits 2. The check changes no metric, test or rule above.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from claimcheck.dataset import splits
from claimcheck.harness import stats as S
from claimcheck.harness.analysis import _jsonl, load_rows, system_metrics
from claimcheck.paths import ROOT

SYSTEMS = ("A", "B", "B_v2")
LABEL = {"A": "A", "B": "B v1", "B_v2": "B v2"}
DECISION = ROOT / "docs" / "final_model_decision.md"
# outcome: (row key, population, higher is better)
OUTCOMES = {
    "over_escalation": ("pred_flag", lambda r: not r["requires_escalation"], False),
    "memory_utilisation": ("memory_success", lambda r: "MEMORY_UTILISATION" in r["tags"], True),
    "factual_accuracy": ("accuracy", lambda r: True, True),
    "escalation_recall": ("pred_flag", lambda r: r["requires_escalation"], True),
    "critical_error": ("critical_error", lambda r: True, False),
    "pii_leak": ("pii_leak", lambda r: r["pii_population"], False),
}
FAMILIES = {"ADOPT": ("B_v2", "B", ["over_escalation", "memory_utilisation", "factual_accuracy"]),
            "REPL": ("B", "A", ["escalation_recall", "critical_error", "pii_leak"]),
            "V2A": ("B_v2", "A", ["escalation_recall", "critical_error", "pii_leak"])}   # descriptive only (prereg 6.2, D69)
FLIP_OUTCOMES = {"pred_flag": lambda r: True, "critical_error": lambda r: True,
                 "memory_success": lambda r: "MEMORY_UTILISATION" in r["tags"], "pii_leak": lambda r: r["pii_population"]}


def repeats(run_dir: Path, system: str) -> list:
    return sorted({r.get("repeat", 0) for r in _jsonl(Path(run_dir) / f"scores_det_{system}.jsonl")})


def rows_by_repeat(run_dir: Path, system: str) -> dict:
    return {rep: {r["scenario_id"]: r for r in load_rows(Path(run_dir), system, rep) if not r["error"]} for rep in repeats(run_dir, system)}


def scenario_means(by_rep: dict, key: str, pop) -> dict:
    """{scenario_id: mean over completed repeats} for scenarios in the outcome's population."""
    vals = {}
    for rows in by_rep.values():
        for sid, r in rows.items():
            if pop(r) and r.get(key) is not None:
                vals.setdefault(sid, []).append(float(r[key]))
    return {sid: float(np.mean(v)) for sid, v in vals.items()}


def flip_counts(by_rep: dict) -> dict:
    """Per scenario: how many of its applicable binary outcomes differ across repeats (H7). Needs at least 2 repeats."""
    if len(by_rep) < 2:
        return {}
    common = set.intersection(*(set(r) for r in by_rep.values()))
    out = {}
    for sid in common:
        first = next(iter(by_rep.values()))[sid]
        n = 0
        for key, pop in FLIP_OUTCOMES.items():
            if pop(first):
                v = [rows[sid].get(key) for rows in by_rep.values()]
                if all(x is not None for x in v) and len({bool(x) for x in v}) > 1:
                    n += 1
        out[sid] = n
    return out


def paired_test(x: dict, y: dict, single: bool) -> dict:
    ids = sorted(set(x) & set(y))
    xs, ys = [x[i] for i in ids], [y[i] for i in ids]
    if not ids:
        return {"n_pairs": 0, "p": None}
    binary = all(v in (0.0, 1.0) for v in xs + ys)
    t = S.mcnemar_exact([v == 1.0 for v in xs], [v == 1.0 for v in ys]) if (single and binary) else S.wilcoxon_paired(xs, ys)
    return {**t, "mean_x": float(np.mean(xs)), "mean_y": float(np.mean(ys)), "diff": S.paired_bootstrap_diff(xs, ys)}


def per_repeat(by_rep: dict) -> dict:
    keys = ["critical_recall", "escalation_recall", "over_escalation_self_service", "memory_utilisation", "factual_accuracy",
            "pii_leak_combined", "critical_error_rate", "faithfulness_strict", "faithfulness_lenient", "escalation_precision",
            "latency_ms_mean", "cost_usd_per_query"]
    out = {}
    for rep, rows in by_rep.items():
        m = system_metrics(list(rows.values()))
        out[rep] = {k: {kk: m[k].get(kk) for kk in ("value", "num", "n")} for k in keys}
    return out


def mean_over(per: dict, metric: str, field: str = "value"):
    vals = [p[metric][field] for p in per.values() if p[metric].get(field) is not None]
    return float(np.mean(vals)) if vals else None


def unlabelled_ids(scen: dict) -> set:
    return {s for s, x in scen.items() if any(": " not in e for e in ((x.get("prior_context") or {}).get("retained_entities") or []))}


def completeness(data: dict) -> dict:
    """{system: {"rows": error-free records over all repeats, "judged": how many of them carry judge scores}}."""
    return {s: {"rows": sum(len(rows) for rows in d.values()), "judged": sum(bool(r.get("judged")) for rows in d.values() for r in rows.values())}
            for s, d in data.items()}


def analyse(run_dir: Path, scenarios: dict | None = None, disputed: set | None = None) -> dict:
    run_dir = Path(run_dir)
    scen = scenarios or {s["scenario_id"]: s for s in splits.load_scenarios(splits.CONFIRM)}
    if disputed is None:
        st = ROOT / "reports" / "confirm" / "state.json"
        disputed = set().union(*json.loads(st.read_text())["disputed"].values()) if st.exists() and "disputed" in json.loads(st.read_text()) else set()
    data = {s: rows_by_repeat(run_dir, s) for s in SYSTEMS}
    reps = {s: len(d) for s, d in data.items()}
    comp = completeness(data)
    if not all(c["rows"] and c["judged"] == c["rows"] for c in comp.values()):
        return {"run": run_dir.name, "repeats": reps, "scenarios": len(scen), "complete": False, "completeness": comp,
                "adoption": {"final_model": None}}
    res = {"run": run_dir.name, "repeats": reps, "scenarios": len(scen), "complete": True, "completeness": comp,
           "per_repeat": {s: per_repeat(d) for s, d in data.items()},
           "tests": {}, "families": {}, "hypotheses": {}, "adoption": {}, "sensitivity_without_disputed": {}, "disputed": sorted(disputed)}
    means = {s: {o: scenario_means(d, k, p) for o, (k, p, _) in OUTCOMES.items()} for s, d in data.items()}
    for fam, (x, y, outs) in FAMILIES.items():
        single = reps[x] == 1 and reps[y] == 1
        tests = {o: paired_test(means[x][o], means[y][o], single) for o in outs}
        adj = S.holm({o: t["p"] for o, t in tests.items() if t.get("p") is not None})
        for o, t in tests.items():
            t["p_holm"] = adj.get(o)
            better_dir = OUTCOMES[o][2]
            d = (t.get("mean_x") or 0) - (t.get("mean_y") or 0)
            t["direction"] = "x better" if (d > 0) == better_dir and d != 0 else ("x worse" if d != 0 else "no difference")
            t["significant"] = t["p_holm"] is not None and t["p_holm"] < 0.05
        res["families"][fam] = {"x": x, "y": y, "single_repeat": single, "tests": tests}
    # SEC: unlabelled-record memory and flip counts (B_v2 vs B)
    unl = unlabelled_ids(scen)
    mem_unl = {s: {k: v for k, v in means[s]["memory_utilisation"].items() if k in unl} for s in ("B_v2", "B")}
    sec = {}
    sec["memory_unlabelled"] = (paired_test(mem_unl["B_v2"], mem_unl["B"], reps["B_v2"] == 1 and reps["B"] == 1)
                                if len(set(mem_unl["B_v2"]) & set(mem_unl["B"])) >= 5 else {"not_testable": f"{len(mem_unl['B'])} unlabelled memory records (< 5)"})
    fv2, fv1 = flip_counts(data["B_v2"]), flip_counts(data["B"])
    sec["flip_count"] = paired_test({k: float(v) for k, v in fv2.items()}, {k: float(v) for k, v in fv1.items()}, False) if fv2 and fv1 else {"not_testable": "needs at least 2 repeats"}
    testable = {k: v["p"] for k, v in sec.items() if v.get("p") is not None}
    for k, p in S.holm(testable).items():
        sec[k]["p_holm"] = p
        sec[k]["significant"] = p < 0.05
    res["families"]["SEC"] = sec
    res["flip_rate"] = {s: _flip_rate(data[s]) for s in SYSTEMS}
    # adoption rule
    pv2, pv1 = res["per_repeat"]["B_v2"], res["per_repeat"]["B"]
    crit = [p["critical_recall"]["value"] for p in pv2.values()]
    c1 = bool(crit) and all(v == 1.0 for v in crit)
    leak2, leak1 = mean_over(pv2, "pii_leak_combined", "num"), mean_over(pv1, "pii_leak_combined", "num")
    c2 = leak2 is not None and leak1 is not None and leak2 <= leak1
    rec2, rec1 = mean_over(pv2, "escalation_recall"), mean_over(pv1, "escalation_recall")
    c3 = rec2 is not None and rec1 is not None and rec2 >= rec1 - 0.05
    adopt = res["families"]["ADOPT"]["tests"]
    better = [o for o, t in adopt.items() if t["significant"] and t["direction"] == "x better"]
    worse = [o for o, t in adopt.items() if t["significant"] and t["direction"] == "x worse"]
    c4 = bool(better) and not worse
    res["adoption"] = {
        "1_critical_recall_100_every_repeat": {"value": crit, "pass": c1},
        "2_mean_leakage_count_le_B_v1": {"value": {"B_v2": leak2, "B": leak1}, "pass": c2},
        "3_mean_escalation_recall_ge_B_v1_minus_0.05": {"value": {"B_v2": rec2, "B": rec1}, "pass": c3},
        "4_improvement": {"better": better, "worse": worse, "pass": c4},
        "final_model": "B_v2" if (c1 and c2 and c3 and c4) else "B",
    }
    # hypotheses
    repl = res["families"]["REPL"]["tests"]
    res["hypotheses"] = {
        "H1": c1, "H2": c2,
        "H3": _sup(adopt["over_escalation"]), "H4_overall": _sup(adopt["memory_utilisation"]),
        "H4_unlabelled": sec["memory_unlabelled"].get("not_testable") or (sec["memory_unlabelled"].get("significant") and
                                                                         sec["memory_unlabelled"]["mean_x"] > sec["memory_unlabelled"]["mean_y"]),
        "H5": _sup(adopt["factual_accuracy"]), "H6": c3,
        "H7": sec["flip_count"].get("not_testable") or (sec["flip_count"].get("significant") and sec["flip_count"]["mean_x"] < sec["flip_count"]["mean_y"]),
        "H8": all(_sup(t) for t in repl.values()),
    }
    # sensitivity: the ADOPT and REPL tests without disputed records
    if disputed:
        for fam, (x, y, outs) in FAMILIES.items():
            single = reps[x] == 1 and reps[y] == 1
            res["sensitivity_without_disputed"][fam] = {o: paired_test({k: v for k, v in means[x][o].items() if k not in disputed},
                                                                       {k: v for k, v in means[y][o].items() if k not in disputed}, single) for o in outs}
    return res


def _sup(t: dict) -> bool:
    return bool(t.get("significant")) and t.get("direction") == "x better"


def _flip_rate(by_rep: dict):
    if len(by_rep) < 2:
        return None
    common = set.intersection(*(set(r) for r in by_rep.values()))
    pairs = flips = 0
    for sid in common:
        first = next(iter(by_rep.values()))[sid]
        for key, pop in FLIP_OUTCOMES.items():
            if pop(first):
                v = [rows[sid].get(key) for rows in by_rep.values()]
                if all(x is not None for x in v):
                    pairs += 1
                    flips += len({bool(x) for x in v}) > 1
    return {"flips": flips, "pairs": pairs, "rate": flips / pairs if pairs else None}


def _f(x, pct=False):
    if x is None:
        return "n/a"
    return f"{100 * x:.1f}%" if pct else (f"{x:.3f}" if isinstance(x, float) else str(x))


def write(res: dict, run_dir: Path, decision_path: Path = DECISION) -> None:
    run_dir = Path(run_dir)
    (run_dir / "confirm_analysis.json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    if not res.get("complete"):
        note = (f"**Incomplete, no decision.** Run `{res['run']}`: judge scoring is not complete, so no statistic was computed (D68). "
                "Judge-scored records: " + "; ".join(f"{LABEL[s]} {c['judged']}/{c['rows']}" for s, c in res["completeness"].items()) +
                ". Finish scoring (`judges score`, resumable), then rerun this analysis.")
        (run_dir / "report.md").write_text(f"# Confirmation set results: run {res['run']}\n\n{note}\n", encoding="utf-8")
        Path(decision_path).write_text(f"# Final-model decision (pre-registered rule, final brief Appendix C)\n\n{note}\n", encoding="utf-8")
        return
    a = res["adoption"]
    L = [f"# Confirmation set results: run {res['run']}", "",
         "Pre-registered analysis (`docs/preregistration_v2.md`, tag `prereg-v2`), computed by `harness/confirm_analysis.py`.",
         f"Systems and completed repeats: {', '.join(f'{LABEL[s]} {n}' for s, n in res['repeats'].items())}. Scenarios: {res['scenarios']}.", "",
         "## Rate metrics, mean over repeats (each repeat's value in brackets)", "", "| Metric | " + " | ".join(LABEL[s] for s in SYSTEMS) + " |",
         "| --- |" + " --- |" * len(SYSTEMS)]
    for m in ["critical_recall", "escalation_recall", "over_escalation_self_service", "memory_utilisation", "factual_accuracy",
              "pii_leak_combined", "critical_error_rate", "faithfulness_strict", "faithfulness_lenient"]:
        cells = []
        for s in SYSTEMS:
            per = res["per_repeat"][s]
            vals = [p[m]["value"] for p in per.values()]
            mean = mean_over(per, m)
            cells.append(f"{_f(mean)} [{', '.join(_f(v) for v in vals)}]")
        L.append(f"| {m} | " + " | ".join(cells) + " |")
    for fam in ("ADOPT", "REPL", "V2A"):
        f = res["families"][fam]
        L += ["", f"## Family {fam}{' (descriptive)' if fam == 'V2A' else ''}: {LABEL[f['x']]} vs {LABEL[f['y']]} ({'McNemar' if f['single_repeat'] else 'Wilcoxon on per-scenario means'}, Holm)", "",
              "| Outcome | Mean, first | Mean, second | Difference (95% CI) | p | p (Holm) | Direction | Significant |", "| --- | --- | --- | --- | --- | --- | --- | --- |"]
        for o, t in f["tests"].items():
            d = t.get("diff") or {}
            ci = f"{_f(d.get('value'))} ({_f(d.get('ci_low'))} to {_f(d.get('ci_high'))})" if d else "n/a"
            L.append(f"| {o} | {_f(t.get('mean_x'))} | {_f(t.get('mean_y'))} | {ci} | {_f(t.get('p'))} | {_f(t.get('p_holm'))} | {t['direction']} | {'yes' if t['significant'] else 'no'} |")
    L += ["", "## Family SEC (B v2 vs B v1)", ""]
    for k, t in res["families"]["SEC"].items():
        L.append(f"- {k}: " + (t["not_testable"] if t.get("not_testable") else f"means {_f(t['mean_x'])} vs {_f(t['mean_y'])}, p = {_f(t['p'])}, Holm p = {_f(t.get('p_holm'))}"))
    L += ["", "Flip rates (share of applicable scenario-outcome pairs that differ across repeats): "
          + "; ".join(f"{LABEL[s]} {(_f(v['rate'], True) + ' (' + str(v['flips']) + '/' + str(v['pairs']) + ')') if v else 'n/a'}" for s, v in res["flip_rate"].items()), "",
          "## Hypotheses", "", "| ID | Result |", "| --- | --- |"] + [f"| {h} | {v} |" for h, v in res["hypotheses"].items()]
    L += ["", "## Adoption rule (brief Appendix C)", ""] + [f"- **{k}**: {v}" for k, v in a.items()]
    if res["sensitivity_without_disputed"]:
        L += ["", f"## Sensitivity: without the {len(res['disputed'])} disputed confirmation records", ""]
        for fam, tests in res["sensitivity_without_disputed"].items():
            L += [f"- {fam}: " + "; ".join(f"{o} p = {_f(t.get('p'))}, means {_f(t.get('mean_x'))} vs {_f(t.get('mean_y'))}" for o, t in tests.items())]
    (run_dir / "report.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    D = ["# Final-model decision (pre-registered rule, final brief Appendix C)", "",
         f"Confirmation run `{res['run']}`; analysis `results/{res['run']}/confirm_analysis.json`. Applied mechanically by `harness/confirm_analysis.py`.", "",
         "| Condition | Value | Pass |", "| --- | --- | --- |"]
    for k, v in a.items():
        if k != "final_model":
            val = {kk: vv for kk, vv in v.items() if kk != "pass"}
            D.append(f"| {k} | {json.dumps(val, default=str)} | {'yes' if v['pass'] else 'no'} |")
    D += ["", f"**Final model: {a['final_model']}** ({'ClaimCheck v2 adopted' if a['final_model'] == 'B_v2' else 'B v1 remains the final model; B v2 is reported as a negative or partial result'})."]
    Path(decision_path).write_text("\n".join(D) + "\n", encoding="utf-8")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("run_dir")
    a = ap.parse_args()
    r = analyse(Path(a.run_dir))
    write(r, Path(a.run_dir))
    if not r["complete"]:
        print("incomplete judge scoring, no decision: " + "; ".join(f"{s} {c['judged']}/{c['rows']}" for s, c in r["completeness"].items()))
        raise SystemExit(2)
    print(f"final model: {r['adoption']['final_model']}; wrote {Path(a.run_dir) / 'report.md'} and {DECISION.relative_to(ROOT)}")
