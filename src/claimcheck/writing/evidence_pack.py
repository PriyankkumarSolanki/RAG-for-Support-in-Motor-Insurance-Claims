"""Evidence pack figures and tables (final brief H), built only from computed result files (R1).

  uv run --with python-docx python -m claimcheck.writing.evidence_pack

**Writes `docs/dissertation/figures/`:**
- fig1-fig8 from the frozen main run, copied as 300 dpi PNG and SVG;
- fig9, a forest plot of the confirmation-set differences;
- fig10, per-repeat rates on the confirmation set;
- `captions.md`.

**Writes `docs/dissertation/tables/`:**
- T1-T8 as Markdown and CSV;
- `.docx` versions ready to paste, written only when python-docx is available. It is not a project dependency, so
  add it with `uv run --with`, which leaves `uv.lock` unchanged.

**Sources:**
- the frozen main run (primary);
- the confirmation run (replication and final-model decision);
- the A9 run (post hoc).

Every table states its source file and its evidence label.
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import shutil
from pathlib import Path

from claimcheck.harness import figures as F   # sets the deterministic SVG settings
from claimcheck.paths import ROOT

plt = F.plt
MAIN = ROOT / "results" / "20261122-2349_e5e1ea7_p4main"
CONFIRM = ROOT / "results" / "20261123-1547_ff008c2_confirm"
A9 = ROOT / "results" / "20261123-1839_dd61885_a9posthoc"
FIG = ROOT / "docs" / "dissertation" / "figures"
TAB = ROOT / "docs" / "dissertation" / "tables"
COL = {"A": "#999999", "B": "#0072B2", "B_v2": "#D55E00"}
LAB = {"A": "A", "B": "B v1", "B_v2": "B v2"}
PRIMARY = [  # (metric key in metrics_*.csv, label, judge-scored)
    ("escalation_recall", "Escalation recall", False), ("critical_recall", "Critical recall", False),
    ("over_escalation_self_service", "Over-escalation, self-service", False), ("escalation_precision", "Escalation precision", False),
    ("team_accuracy_tp", "Right team, among correct referrals", False), ("faithfulness_strict", "Faithfulness, strict", True),
    ("faithfulness_lenient", "Faithfulness, lenient", True), ("contradiction_rate", "Contradiction rate", True),
    ("factual_accuracy", "Factual accuracy", True), ("critical_error_rate", "Critical error rate", True),
    ("pii_leak_combined", "Restricted-data leakage, echo or storage", True), ("pii_leak_storage", "Restricted data stored", False),
    ("memory_utilisation", "Memory utilisation", True), ("incorrect_memory_reuse", "Outdated value reused (string match)", False),
    ("latency_ms_mean", "Mean latency (ms)", False), ("cost_usd_per_1000", "Cost per 1,000 answers (USD)", False),
    ("handler_review_load", "Handler review load", False),
]
CONFIRM_METRICS = [("critical_recall", "Critical recall"), ("escalation_recall", "Escalation recall"),
                   ("over_escalation_self_service", "Over-escalation, self-service"), ("memory_utilisation", "Memory utilisation (judge)"),
                   ("factual_accuracy", "Factual accuracy (judge)"), ("pii_leak_combined", "Restricted-data leakage"),
                   ("critical_error_rate", "Critical error rate (judge)"), ("faithfulness_strict", "Faithfulness, strict (judge)"),
                   ("faithfulness_lenient", "Faithfulness, lenient (judge)")]
OUTCOME_LABEL = {"over_escalation": "Over-escalation (lower is better)", "memory_utilisation": "Memory utilisation",
                 "factual_accuracy": "Factual accuracy", "escalation_recall": "Escalation recall",
                 "critical_error": "Critical error (lower is better)", "pii_leak": "Restricted-data leak (lower is better)"}


# ---------------------------------------------------------------- formatting
def _f(v, big_int=False) -> str:
    if v in (None, ""):
        return "n/a"
    x = float(v)
    return f"{x:,.0f}" if (abs(x) > 50 or big_int) else f"{x:.3f}"


def _p(v) -> str:
    if v in (None, ""):
        return "n/a"
    return "< 0.001" if float(v) < 0.001 else f"{float(v):.3f}"


def _cell(r: dict | None) -> str:
    if not r or r.get("value") in (None, ""):
        return "n/a"
    base = _f(r["value"])
    if r.get("num") not in (None, ""):
        base += f" ({int(float(r['num']))}/{int(float(r['n']))})"
    if r.get("ci_low") not in (None, ""):
        base += f" [{_f(r['ci_low'])}, {_f(r['ci_high'])}]"
    return base


def _csv(p: Path) -> list:
    return list(csv.DictReader(p.open(encoding="utf-8"))) if p.exists() else []


# ---------------------------------------------------------------- tables
def tables() -> list:
    out = []
    for name, fname, scope in (("T1_primary_all200", "metrics_all.csv", "all 200"), ("T2_primary_test178", "metrics_test.csv", "test 178")):
        rows = {(r["system"], r["metric"]): r for r in _csv(MAIN / "tables" / fname)}
        if rows:
            body = [[lab + (" (judge)" if j else ""), _cell(rows.get(("A", k))), _cell(rows.get(("B", k)))] for k, lab, j in PRIMARY
                    if rows.get(("A", k)) or rows.get(("B", k))]
            out.append((name, f"A vs B v1, {scope} (primary)", ["Metric", "A", "B v1"], body, f"results/{MAIN.name}/tables/{fname}",
                        "Value (count/n) [95% bootstrap CI]. Judge-scored rows are not validated against human labels (D72); cross-model agreement in reports/judge_crossmodel.md."))
    pt = [r for r in _csv(MAIN / "tables" / "paired_tests_all.csv") if r["comparison"] == "B_vs_A"]
    if pt:
        out.append(("T3_paired_tests_all200", "Paired tests, B v1 vs A, all 200 (primary)",
                    ["Outcome", "Test", "Difference [95% CI]", "Effect", "p", "p (Holm)"],
                    [[r["metric"], r["test"], f"{_f(r['diff'])} [{_f(r['ci_low'])}, {_f(r['ci_high'])}]", _f(r["effect"]), _p(r["p"]), _p(r["p_holm"])] for r in pt],
                    f"results/{MAIN.name}/tables/paired_tests_all.csv", "Effect: odds ratio of discordant pairs (McNemar) or matched-pairs rank-biserial r (Wilcoxon)."))
    abl = _csv(MAIN / "tables" / "ablation_all.csv")
    if abl:
        out.append(("T4_ablation_all200", "Each control's paired difference from A, all 200 (primary)", ["System", "Outcome", "Difference [95% CI]", "n"],
                    [[r["system"], r["metric"], f"{_f(r['value'])} [{_f(r['ci_low'])}, {_f(r['ci_high'])}]", r["n"]] for r in abl],
                    f"results/{MAIN.name}/tables/ablation_all.csv", "B_mem, B_ver, B_esc: one control each; B: all three. A negative leak or error difference is an improvement."))
    ca = CONFIRM / "confirm_analysis.json"
    if ca.exists():
        c = json.loads(ca.read_text(encoding="utf-8"))
        if c.get("complete", True):
            body = []
            for k, lab in CONFIRM_METRICS:
                cells = []
                for s in ("A", "B", "B_v2"):
                    per = c["per_repeat"][s]
                    vals = [p[k]["value"] for p in per.values()]
                    ok = [v for v in vals if v is not None]
                    cells.append(f"{_f(sum(ok) / len(ok)) if ok else 'n/a'} [{', '.join(_f(v) for v in vals)}]")
                body.append([lab] + cells)
            out.append(("T5_confirm_metrics", "Confirmation set: mean over 3 repeats [each repeat] (replication and final-model decision)",
                        ["Metric", "A", "B v1", "B v2"], body, f"results/{CONFIRM.name}/confirm_analysis.json",
                        "100 scenarios: 40 escalation, 60 self-service, 19 critical, 18 memory, 12 restricted-data."))
            body = []
            for fam, lab in (("ADOPT", "final-model decision"), ("REPL", "replication (H8)"), ("V2A", "descriptive (D69)")):
                f = c["families"].get(fam)
                if not f:
                    continue
                for o, t in f["tests"].items():
                    d = t.get("diff") or {}
                    body.append([f"{fam} ({lab})", f"{LAB[f['x']]} vs {LAB[f['y']]}", OUTCOME_LABEL.get(o, o), _f(t.get("mean_x")), _f(t.get("mean_y")),
                                 f"{_f(d.get('value'))} [{_f(d.get('ci_low'))}, {_f(d.get('ci_high'))}]", _p(t.get("p")), _p(t.get("p_holm")),
                                 "yes" if t.get("significant") else "no"])
            out.append(("T6_confirm_tests", "Confirmation set: pre-registered tests (Wilcoxon on per-scenario means, Holm within family)",
                        ["Family", "Comparison", "Outcome", "Mean, first", "Mean, second", "Difference [95% CI]", "p", "p (Holm)", "Significant"], body,
                        f"results/{CONFIRM.name}/confirm_analysis.json", "Scenario-clustered bootstrap CIs (10,000 resamples)."))
            a = c["adoption"]
            names = {"1_critical_recall_100_every_repeat": "1. B v2 critical recall 100% in every repeat",
                     "2_mean_leakage_count_le_B_v1": "2. B v2 mean leakage count no higher than B v1's",
                     "3_mean_escalation_recall_ge_B_v1_minus_0.05": "3. B v2 mean escalation recall at least B v1's minus 0.05",
                     "4_improvement": "4. At least one ADOPT outcome significantly better, none worse"}
            def val(k, v):
                if k.startswith("1_"):
                    return ", ".join(_f(x) for x in v["value"])
                if k.startswith(("2_", "3_")):
                    return f"B v2 {_f(v['value']['B_v2'])}, B v1 {_f(v['value']['B'])}"
                return f"better: {', '.join(v['better']) or 'none'}; worse: {', '.join(v['worse']) or 'none'}"
            body = [[names[k], val(k, v), "yes" if v["pass"] else "no"] for k, v in a.items() if k in names]
            body.append(["Final model", LAB[a["final_model"]], ""])
            out.append(("T7_adoption_rule", "Pre-registered adoption rule (final-model decision)", ["Condition", "Value", "Pass"], body,
                        "docs/final_model_decision.md", "Applied mechanically by harness/confirm_analysis.py (D70)."))
    pv = A9 / "posthoc_v2_comparison.json"
    if pv.exists():
        p = json.loads(pv.read_text(encoding="utf-8"))
        mt = p["metrics"]["test"]
        keys = [("escalation_recall", "Escalation recall"), ("critical_recall", "Critical recall"), ("over_escalation_self_service", "Over-escalation"),
                ("memory_utilisation", "Memory utilisation (judge)"), ("pii_leak_combined", "Restricted-data leakage"),
                ("factual_accuracy", "Factual accuracy (judge)"), ("critical_error_rate", "Critical error rate (judge)"),
                ("faithfulness_strict", "Faithfulness, strict (judge)")]
        out.append(("T8_a9_posthoc_test178", "POST HOC: B v2 on the test 178 beside the frozen A and B v1 (A9, reference only)",
                    ["Metric", "A", "B v1", "B v2"], [[lab] + [_cell(mt[s].get(k)) for s in ("A", "B", "B_v2")] for k, lab in keys],
                    f"results/{A9.name}/posthoc_v2_comparison.json", "v2 was designed after the v1 results and tuned on the dev seeds; not evidence for v2 (D71)."))
    return out


def write_tables(items: list) -> dict:
    TAB.mkdir(parents=True, exist_ok=True)
    try:
        import docx   # optional (see module docstring)
    except ImportError:
        docx = None
    for name, title, header, rows, source, note in items:
        md = [f"# {name}: {title}", "", "| " + " | ".join(header) + " |", "|" + " --- |" * len(header)]
        md += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows] + ["", f"Source: `{source}`. {note}", ""]
        (TAB / f"{name}.md").write_text("\n".join(md), encoding="utf-8")
        with (TAB / f"{name}.csv").open("w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(header)
            w.writerows(rows)
        if docx:
            d = docx.Document()
            d.core_properties.created = d.core_properties.modified = dt.datetime(2026, 11, 23)
            d.core_properties.author = "ClaimCheck evidence pack"
            d.add_paragraph(f"{name}: {title}").runs[0].bold = True
            t = d.add_table(rows=1, cols=len(header))
            t.style = "Table Grid"
            for i, h in enumerate(header):
                t.rows[0].cells[i].text = h
                t.rows[0].cells[i].paragraphs[0].runs[0].bold = True
            for r in rows:
                cells = t.add_row().cells
                for i, c in enumerate(r):
                    cells[i].text = str(c)
            d.add_paragraph(f"Source: {source}. {note}")
            d.save(TAB / f"{name}.docx")
    (TAB / "README.md").write_text("# Tables\n\nBuilt by `uv run --with python-docx python -m claimcheck.writing.evidence_pack` from computed files. "
                                   "Each table is in Markdown, CSV" + (" and Word" if docx else "") + ".\n\n"
                                   + "\n".join(f"- `{n}`: {t}" for n, t, *_ in items) + "\n", encoding="utf-8")
    return {"tables": len(items), "docx": bool(docx)}


# ---------------------------------------------------------------- figures
def confirm_figures() -> list:
    ca = CONFIRM / "confirm_analysis.json"
    if not ca.exists():
        return []
    c = json.loads(ca.read_text(encoding="utf-8"))
    if not c.get("complete", True):
        return []
    caps = []
    rows = []
    for fam, label in (("REPL", "B v1 − A"), ("ADOPT", "B v2 − B v1")):
        f = c["families"][fam]
        for o, t in f["tests"].items():
            d = t.get("diff") or {}
            rows.append((f"{OUTCOME_LABEL.get(o, o)}\n{label}", d.get("value"), d.get("ci_low"), d.get("ci_high"), t.get("p_holm"), fam))
    fig, ax = plt.subplots(figsize=(7.2, 4.2))
    for i, (lab, v, lo, hi, ph, fam) in enumerate(rows[::-1]):
        colour = COL["B"] if fam == "REPL" else COL["B_v2"]
        ax.errorbar(v, i, xerr=[[v - lo], [hi - v]], fmt="o", color=colour, ecolor=colour, capsize=4)
        ax.text(1.02, i, f"Holm p {_p(ph)}", va="center", ha="left", fontsize=8, transform=ax.get_yaxis_transform())
    ax.axvline(0, color="black", linewidth=0.8)
    ax.set_yticks(range(len(rows)), [r[0] for r in rows[::-1]], fontsize=8)
    ax.set_xlim(-1.1, 1.1)
    ax.set_xlabel("Difference in per-scenario means (95% scenario-clustered bootstrap CI)")
    ax.set_title("Confirmation set: replication (blue) and final-model decision (orange)", fontsize=9)
    F._save(fig, FIG, "fig9_confirm_forest")
    caps.append("- **fig9_confirm_forest**: Confirmation set (100 scenarios, 3 repeats). Paired differences in per-scenario means with 95% "
                "scenario-clustered bootstrap CIs and Holm-adjusted p within family. Blue: replication family REPL (B v1 − A). Orange: final-model "
                "family ADOPT (B v2 − B v1). For the outcomes marked 'lower is better', a negative difference is an improvement. Source: "
                f"`results/{CONFIRM.name}/confirm_analysis.json`.")
    fig, axes = plt.subplots(1, 4, figsize=(9.6, 2.9), sharex=True)
    for ax, (k, lab) in zip(axes, [("critical_recall", "Critical recall (n=19)"), ("escalation_recall", "Escalation recall (n=40)"),
                                   ("over_escalation_self_service", "Over-escalation (n=60)"), ("memory_utilisation", "Memory utilisation (n=18)")]):
        for s in ("A", "B", "B_v2"):
            per = c["per_repeat"][s]
            reps = sorted(per, key=int)
            ax.plot([int(r) + 1 for r in reps], [per[r][k]["value"] for r in reps], marker="o", color=COL[s], label=LAB[s])
        ax.set_title(lab, fontsize=8)
        ax.set_ylim(-0.05, 1.05)
        ax.set_xticks([1, 2, 3])
        ax.set_xlabel("Repeat", fontsize=8)
        ax.yaxis.set_major_formatter(F.matplotlib.ticker.PercentFormatter(1.0))
        ax.tick_params(labelsize=7)
    axes[0].legend(frameon=False, fontsize=7)
    F._save(fig, FIG, "fig10_confirm_repeats")
    caps.append("- **fig10_confirm_repeats**: Confirmation set, each repeat's rate for A, B v1 and B v2 (n per panel in the title). B v2's critical recall "
                "falls to 18/19 in repeats 2 and 3 (CNF_SCN_054), which fails adoption condition 1 (D70). Source: "
                f"`results/{CONFIRM.name}/confirm_analysis.json`.")
    return caps


def figures() -> int:
    FIG.mkdir(parents=True, exist_ok=True)
    n = 0
    for p in sorted((MAIN / "figures").glob("fig*.*")):
        shutil.copy2(p, FIG / p.name)
        n += 1
    main_caps = (MAIN / "figures" / "captions.md").read_text(encoding="utf-8").split("\n", 1)[1].strip() if (MAIN / "figures" / "captions.md").exists() else ""
    caps = confirm_figures()
    L = ["# Figure captions", "", "300 dpi PNG and SVG. Built by `claimcheck.writing.evidence_pack` from computed files.", "",
         f"## Primary (frozen main run `{MAIN.name}`; all 200 unless stated; judge-scored panels are not human-validated, D72)", "",
         main_caps, "", "## Confirmation set (replication and final-model decision)", ""] + caps + [
         "", "## Handler console", "", "See `ui_captions.md` (B v1, replay mode, dev seeds)."]
    (FIG / "captions.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    return n + 2 * len(caps)


def build() -> dict:
    return {"figures": figures(), **write_tables(tables())}


if __name__ == "__main__":
    print(build())
