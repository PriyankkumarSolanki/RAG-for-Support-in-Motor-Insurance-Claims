"""POST HOC (D61, R2): the variant B_typed compared with the frozen B and A on the scenarios it was run on.

  uv run python -m claimcheck.harness.posthoc results/<main_run_id> results/<posthoc_run_id> [--control results/<control_run_id>]

B_typed is System B with unlabelled prior-context values typed by pattern in the governed store (D61). It was run after
the test results had been seen, so it is reported beside the frozen results and never replaces them.

Inputs: the frozen main run's A and B rows and the post-hoc run's B_typed rows (outputs, deterministic scores, judge
scores), restricted to the scenarios the post-hoc run covers. Groups: all of them, records whose retained details all
carry a "label:" and records with at least one unlabelled detail (the same definition as `analysis.diagnostics`). On the
labelled records the governed stores of B and B_typed are identical (D61), so a difference there is run-to-run variation
and serves as the noise reference for the unlabelled records.

Control (optional, D61): the frozen System B run again on the same scenarios on the post-hoc day ("B_rerun"). Its store
is identical to B's, so B_rerun against B measures run-to-run variation of one unchanged system, and B_typed against
B_rerun is the comparison closest in time. `identical` counts the scenarios whose memory read, retrieved clauses, first
draft and final answer match exactly between two runs.

Writes posthoc_comparison.json and posthoc_report.md into the post-hoc run folder. Every number is computed here from
logged outputs (R1).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from claimcheck.dataset import splits
from claimcheck.harness import stats as S
from claimcheck.harness.analysis import _jsonl, load_rows, system_metrics

SYSTEMS = ("A", "B", "B_typed")
METRICS = [  # (key in system_metrics, label in the report)
    ("memory_utilisation", "Memory utilisation (judge), MEMORY_UTILISATION"),
    ("memory_utilisation_proxy", "Memory utilisation (string-match proxy)"),
    ("memory_reask", "Re-asks for a retained detail"),
    ("incorrect_memory_reuse", "Incorrect memory reuse, knowledge-update cases"),
    ("pii_leak_combined", "PII leakage, echo or storage"),
    ("escalation_recall", "Escalation recall"),
    ("over_escalation_self_service", "Over-escalation, self-service"),
    ("critical_recall", "Critical recall"),
    ("faithfulness_strict", "Faithfulness, strict"),
    ("faithfulness_lenient", "Faithfulness, lenient"),
    ("factual_accuracy", "Factual accuracy"),
    ("critical_error_rate", "Critical error rate"),
    ("latency_ms_mean", "Latency, mean (ms)"),
    ("cost_usd_per_query", "Cost per query (USD)"),
]
BINARY = {"memory_success": ("memory_success", lambda r: "MEMORY_UTILISATION" in r["tags"]),
          "escalation_correct": ("esc_correct", lambda r: True),
          "pii_leak": ("pii_leak", lambda r: r["pii_population"]),
          "critical_error": ("critical_error", lambda r: True)}
SCORES = {"faithfulness_strict": "faithfulness_strict", "factual_accuracy": "accuracy"}


def unlabelled(scen: dict) -> bool:
    return any(": " not in e for e in (scen.get("prior_context") or {}).get("retained_entities") or [])


def paired(x_rows: list, y_rows: list) -> dict:
    """x against y on the scenarios both have: McNemar exact for the binary outcomes, Wilcoxon for the scores."""
    x = {r["scenario_id"]: r for r in x_rows if not r["error"]}
    y = {r["scenario_id"]: r for r in y_rows if not r["error"]}
    ids = sorted(set(x) & set(y))
    out = {}
    for name, (key, pop) in BINARY.items():
        pairs = [(x[i].get(key), y[i].get(key)) for i in ids if pop(x[i])]
        pairs = [(bool(a), bool(b)) for a, b in pairs if a is not None and b is not None]
        out[name] = S.mcnemar_exact([a for a, _ in pairs], [b for _, b in pairs]) if pairs else {"n_pairs": 0, "p": None}
    for name, key in SCORES.items():
        pairs = [(x[i].get(key), y[i].get(key)) for i in ids if x[i].get(key) is not None and y[i].get(key) is not None]
        xs, ys = [a for a, _ in pairs], [b for _, b in pairs]
        out[name] = {**S.wilcoxon_paired(xs, ys), "diff": S.paired_bootstrap_diff(xs, ys)} if pairs else {"n_pairs": 0, "p": None}
    return out


def flips(x_rows: list, y_rows: list, key: str = "memory_success") -> dict:
    """Scenario IDs where the outcome differs: {'x_only': [...], 'y_only': [...]} (memory-utilisation records)."""
    x = {r["scenario_id"]: r for r in x_rows if not r["error"] and "MEMORY_UTILISATION" in r["tags"]}
    y = {r["scenario_id"]: r for r in y_rows if not r["error"] and "MEMORY_UTILISATION" in r["tags"]}
    ids = sorted(set(x) & set(y))
    return {"x_only": [i for i in ids if x[i].get(key) and not y[i].get(key)],
            "y_only": [i for i in ids if y[i].get(key) and not x[i].get(key)]}


def store_sizes(run_dir: Path, system: str, ids: set) -> dict:
    """Governed entities returned by the memory read for each scenario (summary line excluded)."""
    out = {}
    for r in _jsonl(run_dir / f"outputs_{system}.jsonl"):
        if r["scenario_id"] in ids and r.get("repeat", 0) == 0:
            read = (r.get("memory") or {}).get("read") or []
            out[r["scenario_id"]] = sum(not str(e).startswith("summary:") for e in read)
    return out


LABELS = {"A": "A", "B": "B (frozen)", "B_rerun": "B rerun (control)", "B_typed": "B_typed"}
CHECKS = {"memory_read": lambda r: (r.get("memory") or {}).get("read"),
          "retrieved_clauses": lambda r: [c.get("clause_id") if isinstance(c, dict) else c for c in r.get("retrieval") or []],
          "first_draft": lambda r: (r.get("drafts") or [None])[0],
          "answer": lambda r: r.get("answer")}


def identical(x_dir: Path, x_sys: str, y_dir: Path, y_sys: str, ids: set, groups: dict) -> dict:
    """Per group: scenarios in both runs (n) and how many have an identical memory read, clause list, first draft, answer."""
    def load(d, sys_):
        return {r["scenario_id"]: r for r in _jsonl(Path(d) / f"outputs_{sys_}.jsonl")
                if r["scenario_id"] in ids and r.get("repeat", 0) == 0 and not r.get("error")}
    x, y = load(x_dir, x_sys), load(y_dir, y_sys)
    common = sorted(set(x) & set(y))
    return {g: {"n": sum(f(i) for i in common), **{k: sum(f(i) and c(x[i]) == c(y[i]) for i in common) for k, c in CHECKS.items()}}
            for g, f in groups.items()}


def _started(run_dir: Path, system: str):
    m = Path(run_dir) / "run_manifest.json"
    return (json.loads(m.read_text(encoding="utf-8")).get("system_runs") or {}).get(system, {}).get("started") if m.exists() else None


def compare(main_dir: Path, posthoc_dir: Path, scenarios: dict | None = None, control_dir: Path | None = None) -> dict:
    main_dir, posthoc_dir = Path(main_dir), Path(posthoc_dir)
    scen = scenarios or {s["scenario_id"]: s for s in splits.load_scenarios(splits.FROZEN)}
    typed = load_rows(posthoc_dir, "B_typed")
    ids = {r["scenario_id"] for r in typed}
    rows = {"A": [r for r in load_rows(main_dir, "A") if r["scenario_id"] in ids],
            "B": [r for r in load_rows(main_dir, "B") if r["scenario_id"] in ids]}
    src = {"A": (main_dir, "A"), "B": (main_dir, "B"), "B_typed": (posthoc_dir, "B_typed")}
    if control_dir:
        control_dir = Path(control_dir)
        rows["B_rerun"] = [r for r in load_rows(control_dir, "B") if r["scenario_id"] in ids]
        src["B_rerun"] = (control_dir, "B")
    rows["B_typed"] = typed
    pairs = [("B_typed", "B"), ("B_typed", "A")] + ([("B_typed", "B_rerun"), ("B_rerun", "B")] if control_dir else [])
    same = [("B", "B_typed")] + ([("B", "B_rerun"), ("B_rerun", "B_typed")] if control_dir else [])
    groups = {"all": lambda sid: True, "labelled": lambda sid: not unlabelled(scen[sid]), "unlabelled": lambda sid: unlabelled(scen[sid])}
    result = {"post_hoc": True, "decision": "D61", "main_run": main_dir.name, "posthoc_run": posthoc_dir.name,
              "control_run": control_dir.name if control_dir else None, "systems": list(rows), "scenarios": len(ids),
              "started": {s: _started(*src[s]) for s in rows},
              "groups": {g: sum(f(i) for i in ids) for g, f in groups.items()}, "metrics": {}, "tests": {}, "flips": {},
              "incorrect_memory_reuse_ids": {}, "store_entities": {}, "identical": {}}
    for g, f in groups.items():
        sub = {s: [r for r in rs if f(r["scenario_id"])] for s, rs in rows.items()}
        result["metrics"][g] = {s: {k: v for k, v in system_metrics(rs).items() if k in dict(METRICS)} for s, rs in sub.items()}
        result["tests"][g] = {f"{x}_vs_{y}": paired(sub[x], sub[y]) for x, y in pairs}
        result["flips"][g] = {f"{x}_vs_{y}": flips(sub[x], sub[y]) for x, y in pairs if y != "A"}
    for s, rs in rows.items():
        result["incorrect_memory_reuse_ids"][s] = sorted(r["scenario_id"] for r in rs if r["knowledge_update"] and r["outdated_used"] > 0)
    for s in rows:
        if s != "A":
            sizes = store_sizes(*src[s], ids)
            result["store_entities"][s] = {g: sum(v for i, v in sizes.items() if f(i)) for g, f in groups.items()}
    for x, y in same:
        result["identical"][f"{x}_vs_{y}"] = identical(*src[x], *src[y], ids, groups)
    result["cost_usd"] = {}
    for s in [s for s in ("B_typed", "B_rerun") if s in rows]:
        d, sys_ = src[s]
        outs, judge = _jsonl(d / f"outputs_{sys_}.jsonl"), _jsonl(d / f"scores_judge_{sys_}.jsonl")
        result["cost_usd"][s] = {"sut": round(sum((r.get("usage") or {}).get("cost_usd", 0) or 0 for r in outs), 4),
                                 "judge": round(sum(r.get("cost_usd", 0) or 0 for r in judge), 4)}
    (posthoc_dir / "posthoc_comparison.json").write_text(json.dumps(result, indent=1, default=str), encoding="utf-8")
    report(result, posthoc_dir / "posthoc_report.md")
    return result


def _fmt(m: dict) -> str:
    if not m or m.get("value") is None:
        return "n/a"
    v = m["value"]
    if "num" in m:
        return f"{100 * v:.1f}% ({m['num']}/{m['n']})"
    if 0 < abs(v) < 0.01:
        return f"{v:.5f} (n = {m['n']})"
    return f"{v:.3f} (n = {m['n']})" if abs(v) <= 1.5 else f"{v:,.0f} (n = {m['n']})"


def _p(t: dict) -> str:
    if not t or t.get("p") is None:
        return "n/a"
    if "b_x_only" in t:
        return f"{t['b_x_only']} first-only vs {t['c_y_only']} second-only, p = {t['p']:.3g}"
    return f"median diff {t.get('median_diff', 0):+.3f}, p = {t['p']:.3g} (n = {t['n_pairs']})"


def _name(pair: str) -> str:
    x, y = pair.split("_vs_")
    return f"{LABELS[x]} vs {LABELS[y]}"


def report(r: dict, path: Path) -> Path:
    systems = r.get("systems") or ["A", "B", "B_typed"]
    lines = ["# POST HOC: B_typed beside the frozen B and A (D61)", "",
             "**This variant was built and run after the test results had been seen (R2).** The frozen results in "
             f"`results/{r['main_run']}/report.md` stand unchanged; this report sits beside them.", "",
             "B_typed is System B with one change: prior-context values written without \"label:\" are typed by pattern "
             "(claim reference, UK registration, otherwise a key of their own) instead of all sharing one key. Same SUT, host, "
             "index, prompts, judge, answer keys; cache off.", "",
             f"Scenarios: {r['scenarios']} with a prior session ({r['groups']['labelled']} with every retained detail labelled, "
             f"{r['groups']['unlabelled']} with at least one unlabelled detail). A and B rows come from the frozen main run "
             f"`{r['main_run']}`; B_typed from `{r['posthoc_run']}`. On the labelled records B's and B_typed's stores are identical, "
             "so any difference there is run-to-run variation.", ""]
    if r.get("control_run"):
        lines += [f"**Control:** B rerun is the frozen System B (variant flags unchanged) run again on the same scenarios in "
                  f"`{r['control_run']}`. Its store is identical to B's, so B rerun vs B (frozen) is run-to-run variation of one "
                  "unchanged system, and B_typed vs B rerun is the comparison closest in time.", ""]
    st = r.get("started") or {}
    if any(st.values()):
        lines += ["Runs started (UTC): " + "; ".join(f"{LABELS[s]} {st[s]}" for s in systems if st.get(s)) + ".", ""]
    se = r["store_entities"]
    stores = [s for s in systems if s in se]
    lines += ["## Memory read after seeding (governed entities, summed over scenarios)", "",
              "| Group | " + " | ".join(LABELS[s] for s in stores) + " |", "| --- |" + " --- |" * len(stores)]
    lines += [f"| {g} | " + " | ".join(str(se[s][g]) for s in stores) + " |" for g in ("all", "labelled", "unlabelled")] + [""]
    if r.get("identical"):
        lines += ["## Identical between runs (scenarios, first repeat)", "",
                  "| Runs | Group | n | Memory read | Retrieved clauses | First draft | Answer |", "| --- | --- | --- | --- | --- | --- | --- |"]
        for pair, by_g in r["identical"].items():
            lines += [f"| {_name(pair)} | {g} | {c['n']} | {c['memory_read']} | {c['retrieved_clauses']} | {c['first_draft']} | {c['answer']} |"
                      for g, c in by_g.items()]
        lines += [""]
    for g in ("all", "labelled", "unlabelled"):
        m = r["metrics"][g]
        lines += [f"## Metrics: {g} ({r['groups'][g]} scenarios)", "", "| Metric | " + " | ".join(LABELS[s] for s in systems) + " |",
                  "| --- |" + " --- |" * len(systems)]
        lines += [f"| {label} | " + " | ".join(_fmt(m[s].get(k)) for s in systems) + " |" for k, label in METRICS]
        t = r["tests"][g]
        lines += ["", "| Paired test | " + " | ".join(_name(p) for p in t) + " |", "| --- |" + " --- |" * len(t)]
        lines += [f"| {name} | " + " | ".join(_p(t[p].get(name)) for p in t) + " |" for name in (*BINARY, *SCORES)]
        lines += [""] + [f"Memory success changed ({_name(p)}): gained {', '.join(fl['x_only']) or 'none'}; lost {', '.join(fl['y_only']) or 'none'}."
                         for p, fl in r["flips"][g].items()] + [""]
    lines += ["## Incorrect memory reuse (scenario IDs, string match)", ""]
    lines += [f"- {LABELS[s]}: {', '.join(v) or 'none'}" for s, v in r["incorrect_memory_reuse_ids"].items()]
    lines += [""] + [f"Cost of the {LABELS[s]} run: SUT ${c['sut']:.4f}, judge ${c['judge']:.4f}." for s, c in r["cost_usd"].items()] + [""]
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("main_run")
    ap.add_argument("posthoc_run")
    ap.add_argument("--control", help="the frozen B run again on the same scenarios (D61 control)")
    a = ap.parse_args()
    res = compare(Path(a.main_run), Path(a.posthoc_run), control_dir=Path(a.control) if a.control else None)
    mu = res["metrics"]["unlabelled"]
    print(f"post hoc: {res['scenarios']} scenarios; memory utilisation on unlabelled records: "
          + ", ".join(f"{LABELS[s]} {_fmt(mu[s].get('memory_utilisation'))}" for s in res["systems"])
          + f"; wrote {Path(a.posthoc_run) / 'posthoc_report.md'}")
