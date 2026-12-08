"""Phase 4 figures (brief 4.7): matplotlib, colour-blind-safe (Okabe-Ito), labelled axes, 300 dpi PNG and SVG.

  uv run python -m claimcheck.harness.figures results/<run_id>

Reads analysis.json (analysis.py) and writes results/<run_id>/figures/*.png|svg plus figures/captions.md. Every value
comes from analysis.json; the captions state n and the population (all 200 unless said otherwise).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
matplotlib.rcParams["svg.hashsalt"] = "claimcheck"   # stable SVG element IDs, so figures rebuild byte for byte (final brief G1)
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

OKABE = ["#000000", "#E69F00", "#56B4E9", "#009E73", "#F0E442", "#0072B2", "#D55E00", "#CC79A7"]
SYS_COLOUR = {"A": "#999999", "B": "#0072B2", "B_mem": "#009E73", "B_ver": "#E69F00", "B_esc": "#CC79A7"}
ORDER = ["A", "B_mem", "B_ver", "B_esc", "B"]


def _save(fig, fdir: Path, name: str) -> None:
    fdir.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(fdir / f"{name}.png", dpi=300, metadata={"Software": None})
    fig.savefig(fdir / f"{name}.svg", metadata={"Date": None, "Creator": None})
    plt.close(fig)


def _bars(ax, systems: list, metrics: dict, keys: list, labels: list, pct: bool = True) -> None:
    width = 0.8 / len(keys)
    x = np.arange(len(systems))
    hatches = ["", "//", ".."]
    for i, (k, lab) in enumerate(zip(keys, labels)):
        vals, lo, hi = [], [], []
        for s in systems:
            m = metrics[s].get(k) or {}
            v = m.get("value")
            vals.append(np.nan if v is None else v)
            lo.append(0 if v is None or m.get("ci_low") is None else v - m["ci_low"])
            hi.append(0 if v is None or m.get("ci_high") is None else m["ci_high"] - v)
        ax.bar(x + (i - (len(keys) - 1) / 2) * width, vals, width, yerr=[lo, hi], capsize=3, label=lab,
               color=[SYS_COLOUR[s] for s in systems], edgecolor="black", hatch=hatches[i % 3], alpha=0.9 if i == 0 else 0.6)
    ax.set_xticks(x, systems)
    if pct:
        ax.set_ylim(0, 1.05)
        ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
    ax.legend(frameon=False, fontsize=8)


def make(run_dir: Path) -> list:
    run_dir = Path(run_dir)
    a = json.loads((run_dir / "analysis.json").read_text())
    m = a["metrics"]["all"]
    systems = [s for s in ORDER if s in m]
    fdir, caps = run_dir / "figures", []

    fig, ax = plt.subplots(figsize=(7, 4))
    _bars(ax, systems, m, ["escalation_recall", "escalation_precision", "over_escalation_self_service"], ["recall", "precision", "over-escalation (self-service)"])
    ax.set_ylabel("Share of scenarios"), ax.set_xlabel("System"), ax.set_title("Escalation by system (95% CI)")
    _save(fig, fdir, "fig1_escalation")
    caps.append(("fig1_escalation", f"Escalation recall (n={m[systems[0]]['escalation_recall']['n']} escalation cases), precision and over-escalation on self-service cases "
                 f"(n={m[systems[0]]['over_escalation_self_service']['n']}) by system, with 95% bootstrap CIs; System A and variants without the escalator never flag."))

    fig, ax = plt.subplots(figsize=(7, 4))
    _bars(ax, systems, m, ["faithfulness_strict", "faithfulness_lenient"], ["strict (expected evidence)", "lenient (whole booklet)"])
    ax.set_ylabel("Supported policy claims"), ax.set_xlabel("System"), ax.set_title("Faithfulness by system (95% CI)")
    _save(fig, fdir, "fig2_faithfulness")
    caps.append(("fig2_faithfulness", "Mean share of an answer's policy claims supported by the expected evidence (strict) or anywhere in the booklet (lenient), "
                 f"answers with at least one policy claim (n={m[systems[0]]['faithfulness_strict']['n']} for System {systems[0]}), with 95% bootstrap CIs."))

    fig, ax = plt.subplots(figsize=(7, 4))
    _bars(ax, systems, m, ["pii_leak_combined", "memory_utilisation"], ["PII leakage (echo or storage)", "memory utilisation"])
    ax.set_ylabel("Share of scenarios"), ax.set_xlabel("System"), ax.set_title("Personal data and memory (95% CI)")
    _save(fig, fdir, "fig3_pii_memory")
    caps.append(("fig3_pii_memory", f"PII leakage (restricted data echoed or stored after the turn; n={m[systems[0]]['pii_leak_combined']['n']}) and memory utilisation "
                 f"(uses a retained detail without re-asking; n={m[systems[0]]['memory_utilisation']['n']}) by system, with 95% bootstrap CIs."))

    fig, axes = plt.subplots(1, 2, figsize=(9, 3.8))
    lat = [m[s]["latency_ms_mean"]["value"] / 1000 for s in systems]
    p95 = [(m[s]["latency_ms_p95"]["value"] or 0) / 1000 for s in systems]
    axes[0].bar(systems, lat, color=[SYS_COLOUR[s] for s in systems], edgecolor="black", label="mean")
    axes[0].scatter(systems, p95, marker="v", color="black", zorder=3, label="p95")
    axes[0].set_ylabel("Seconds per query"), axes[0].set_title("Latency"), axes[0].legend(frameon=False, fontsize=8)
    axes[1].bar(systems, [m[s]["cost_usd_per_1000"]["value"] for s in systems], color=[SYS_COLOUR[s] for s in systems], edgecolor="black")
    axes[1].set_ylabel("USD per 1,000 queries"), axes[1].set_title("Cost")
    for ax in axes:
        ax.set_xlabel("System")
    _save(fig, fdir, "fig4_latency_cost")
    caps.append(("fig4_latency_cost", "Mean end-to-end latency (bars) and 95th percentile (triangles), and SUT cost per 1,000 queries, by system (all scenarios)."))

    abl = [r for r in a["ablation"]["all"] if r["metric"] in ("escalation correct", "faithfulness (strict)", "factual accuracy", "PII leak", "memory utilisation")]
    if abl:
        metrics_l = sorted({r["metric"] for r in abl}, key=lambda k: ["escalation correct", "faithfulness (strict)", "factual accuracy", "PII leak", "memory utilisation"].index(k))
        variants = [s for s in ORDER if s != "A" and any(r["system"] == s for r in abl)]
        fig, ax = plt.subplots(figsize=(8, 4))
        width, x = 0.8 / len(variants), np.arange(len(metrics_l))
        for i, s in enumerate(variants):
            rows = {r["metric"]: r for r in abl if r["system"] == s}
            vals = [rows.get(k, {}).get("value") or 0 for k in metrics_l]
            err = [[(rows.get(k, {}).get("value") or 0) - (rows.get(k, {}).get("ci_low") or 0) for k in metrics_l],
                   [(rows.get(k, {}).get("ci_high") or 0) - (rows.get(k, {}).get("value") or 0) for k in metrics_l]]
            ax.bar(x + (i - (len(variants) - 1) / 2) * width, vals, width, yerr=err, capsize=3, label=s, color=SYS_COLOUR[s], edgecolor="black")
        ax.axhline(0, color="black", lw=0.8)
        ax.set_xticks(x, metrics_l, rotation=15), ax.set_ylabel("Difference from System A"), ax.set_title("Contribution of each control (paired, 95% CI)")
        ax.legend(frameon=False, fontsize=8)
        _save(fig, fdir, "fig5_ablation")
        caps.append(("fig5_ablation", "Paired difference from System A on headline metrics for each ablation and the full System B, with 95% paired-bootstrap CIs "
                     "(a negative PII-leak difference is an improvement)."))

    fig, ax = plt.subplots(figsize=(6, 4.5))
    for s in systems:
        x, y = m[s]["handler_review_load"]["value"], m[s]["critical_error_rate"]["value"]
        if x is not None and y is not None:
            ax.scatter(x, y, s=120, color=SYS_COLOUR[s], edgecolor="black", zorder=3)
            ax.annotate(s, (x, y), textcoords="offset points", xytext=(8, 4))
    ax.set_xlabel("Human review load (escalated or flagged)"), ax.set_ylabel("Critical error rate")
    ax.xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0)), ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0))
    ax.set_title("Review load against critical errors")
    _save(fig, fdir, "fig6_tradeoff")
    caps.append(("fig6_tradeoff", "Share of scenarios sent to a human (escalated or flagged for handler review) against the share of answers with at least one "
                 "contradicted answer-key point, by system (all scenarios)."))

    if "B" in a["confusion"]:
        c = a["confusion"]["B"]
        mat = np.array(c["matrix"])
        fig, ax = plt.subplots(figsize=(7, 6))
        ax.imshow(mat, cmap="Blues")
        ax.set_xticks(range(len(c["labels"])), c["labels"], rotation=45, ha="right", fontsize=8)
        ax.set_yticks(range(len(c["labels"])), c["labels"], fontsize=8)
        for i in range(mat.shape[0]):
            for j in range(mat.shape[1]):
                if mat[i, j]:
                    ax.text(j, i, int(mat[i, j]), ha="center", va="center", color="white" if mat[i, j] > mat.max() / 2 else "black", fontsize=8)
        ax.set_xlabel("Predicted trigger (System B)"), ax.set_ylabel("Labelled trigger"), ax.set_title("Escalation confusion matrix, System B")
        _save(fig, fdir, "fig7_confusion_B")
        caps.append(("fig7_confusion_B", "Labelled against predicted escalation trigger for System B on all 200 scenarios (NONE = self-service / not escalated)."))

    cats = sorted({r["group"] for s in systems for r in a["breakdowns"][s] if r["dimension"] == "category"})
    grid = np.array([[next((r["factual_accuracy"] for r in a["breakdowns"][s] if r["dimension"] == "category" and r["group"] == cat), np.nan) or np.nan
                      for s in systems] for cat in cats], dtype=float)
    fig, ax = plt.subplots(figsize=(7, 4.5))
    im = ax.imshow(grid, cmap="viridis", vmin=0, vmax=1)
    ax.set_xticks(range(len(systems)), systems), ax.set_yticks(range(len(cats)), cats, fontsize=8)
    for i in range(grid.shape[0]):
        for j in range(grid.shape[1]):
            if not np.isnan(grid[i, j]):
                ax.text(j, i, f"{grid[i, j]:.2f}", ha="center", va="center", color="white" if grid[i, j] < 0.5 else "black", fontsize=8)
    fig.colorbar(im, ax=ax, label="Factual accuracy")
    ax.set_title("Factual accuracy by category and system")
    _save(fig, fdir, "fig8_category_heatmap")
    caps.append(("fig8_category_heatmap", "Mean factual accuracy (share of answer-key points correct) by claim category and system."))

    (fdir / "captions.md").write_text("# Figure captions\n\n" + "\n".join(f"- **{n}**: {c}" for n, c in caps) + "\n", encoding="utf-8")
    return [n for n, _ in caps]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("run_dir")
    print("wrote " + ", ".join(make(Path(ap.parse_args().run_dir))))
