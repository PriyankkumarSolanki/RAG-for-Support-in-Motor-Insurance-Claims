"""Completeness analysis of the frozen systems (final brief C5).

  uv run python -m claimcheck.harness.completeness results/<main_run_id>

**1. Length against coverage:** every system's answer length in words, against factual accuracy (the key-point coverage
from the frozen judge). Reported as the mean per length quartile and Spearman's rho.

**2. Omitted key points, for the verifier systems (B, B_ver).** Every omitted point is placed in one of three groups:
- **removed by the verifier:** the first draft had the point correct and the verified answer does not;
- **never drafted:** the first draft omitted it too, or the verifier changed nothing;
- **drafted wrongly, then removed:** the first draft contradicted the point.

The first draft is judged with the frozen key-point judge task, on the draft's plain text (citation tags stripped, as for
answers). It is judged only where the final answer differs from it; otherwise the final labels are the draft's. This is
a diagnostic use of a frozen instrument; no metric definition changes. The judge cache is on.

Writes reports/completeness_v1.md and .json.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

import numpy as np
from scipy.stats import spearmanr

from claimcheck.harness.analysis import _jsonl
from claimcheck.paths import ROOT
from claimcheck.systems.system_b import strip_tags

OUT = ROOT / "reports" / "completeness_v1"
READING = "## Reading (hand-written"
SYSTEMS = ("A", "B", "B_mem", "B_ver", "B_esc")
VERIFIER_SYSTEMS = ("B", "B_ver")


def _words(t: str) -> int:
    return len((t or "").split())


def length_vs_coverage(run_dir: Path) -> dict:
    out = {}
    for s in SYSTEMS:
        outs = {r["scenario_id"]: r for r in _jsonl(run_dir / f"outputs_{s}.jsonl") if r.get("repeat", 0) == 0}
        jud = {r["scenario_id"]: r for r in _jsonl(run_dir / f"scores_judge_{s}.jsonl") if r.get("repeat", 0) == 0}
        pairs = [(_words(outs[i].get("answer_plain") or outs[i].get("answer")), jud[i]["accuracy"]) for i in sorted(jud)
                 if i in outs and jud[i].get("accuracy") is not None]
        if not pairs:
            continue
        w, a = np.array([p[0] for p in pairs]), np.array([p[1] for p in pairs])
        q = np.quantile(w, [0.25, 0.5, 0.75])
        bins = np.digitize(w, q, right=True)
        rho = spearmanr(w, a)
        out[s] = {"n": len(pairs), "mean_words": float(w.mean()), "median_words": float(np.median(w)), "mean_accuracy": float(a.mean()),
                  "spearman_rho": float(rho.statistic), "spearman_p": float(rho.pvalue),
                  "quartiles": [{"words_upper": None if k == 3 else float(q[k]), "n": int((bins == k).sum()),
                                 "mean_words": float(w[bins == k].mean()) if (bins == k).any() else None,
                                 "mean_accuracy": float(a[bins == k].mean()) if (bins == k).any() else None} for k in range(4)]}
    return out


def omitted_breakdown(run_dir: Path, system: str, keys: dict, judge_fn) -> dict:
    outs = {r["scenario_id"]: r for r in _jsonl(run_dir / f"outputs_{system}.jsonl") if r.get("repeat", 0) == 0}
    jud = {r["scenario_id"]: r for r in _jsonl(run_dir / f"scores_judge_{system}.jsonl") if r.get("repeat", 0) == 0}
    groups, per, judged = Counter(), [], 0
    for sid in sorted(jud):
        final = jud[sid].get("key_labels") or []
        o = outs.get(sid) or {}
        if not final or o.get("error"):
            continue
        draft = strip_tags((o.get("drafts") or [""])[0])
        same = draft.strip() == (o.get("answer_plain") or "").strip()
        need = any(l == "omitted" for l in final)
        draft_labels = final if same else (judge_fn(draft, keys[sid]) if need else None)
        judged += int(need and not same)
        row = {"scenario_id": sid, "draft_differs": not same, "final": final, "draft": draft_labels,
               "removed_sentences": len((o.get("verification") or {}).get("removed_sentences") or [])}
        for k, lab in enumerate(final):
            if lab == "contradicted":
                groups["contradicted in the final answer"] += 1
            elif lab == "omitted":
                d = draft_labels[k] if draft_labels else "omitted"
                groups["removed by the verifier" if d == "correct" else ("drafted wrongly, then removed" if d == "contradicted" else "never drafted")] += 1
        per.append(row)
    total_points = sum(len(r["final"]) for r in per)
    return {"answers": len(per), "key_points": total_points, "drafts_judged": judged, "groups": dict(groups), "per_scenario": per}


def analyse(run_dir: Path, judge_fn=None, keys: dict | None = None) -> dict:
    run_dir = Path(run_dir)
    keys = keys if keys is not None else json.loads((ROOT / "data" / "answer_keys.json").read_text(encoding="utf-8"))["keys"]
    if judge_fn is None:
        from claimcheck.common.config import load_config
        from claimcheck.harness.judges import judge_key_points
        cfg = load_config()

        def judge_fn(text, points):
            labels, _ = judge_key_points(text, points, cfg, "completeness-v1")
            return labels
    return {"run": run_dir.name, "length_vs_coverage": length_vs_coverage(run_dir),
            "omitted": {s: omitted_breakdown(run_dir, s, keys, judge_fn) for s in VERIFIER_SYSTEMS}}


def write(res: dict, out: Path = OUT) -> None:
    out.with_suffix(".json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    L = ["# Completeness of the frozen systems (final brief C5)", "", f"Run `{res['run']}`, all 200 scenarios.", "",
         "## Answer length against key-point coverage (factual accuracy)", "",
         "| System | n | Mean words | Median words | Mean accuracy | Spearman rho (p) | Accuracy by length quartile (shortest to longest) |",
         "| --- | --- | --- | --- | --- | --- | --- |"]
    for s, r in res["length_vs_coverage"].items():
        qs = " / ".join(f"{q['mean_accuracy']:.2f} (~{q['mean_words']:.0f} w)" for q in r["quartiles"] if q["mean_accuracy"] is not None)
        L.append(f"| {s} | {r['n']} | {r['mean_words']:.0f} | {r['median_words']:.0f} | {r['mean_accuracy']:.3f} | {r['spearman_rho']:.2f} ({r['spearman_p']:.2g}) | {qs} |")
    L += ["", "## Where omitted key points went (verifier systems)", "",
          "| System | Answers | Key points | Never drafted | Removed by the verifier | Drafted wrongly, then removed | Contradicted in the final answer | Drafts judged |",
          "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for s, r in res["omitted"].items():
        g = r["groups"]
        L.append(f"| {s} | {r['answers']} | {r['key_points']} | {g.get('never drafted', 0)} | {g.get('removed by the verifier', 0)} | "
                 f"{g.get('drafted wrongly, then removed', 0)} | {g.get('contradicted in the final answer', 0)} | {r['drafts_judged']} |")
    L += ["", "First drafts are judged with the frozen key-point task (cache on) only where the verified answer differs from the draft and "
          "has an omitted point; this is a diagnostic, not a metric.", ""]
    md = out.with_suffix(".md")
    prev = md.read_text(encoding="utf-8") if md.exists() else ""
    keep = prev[prev.index(READING):] if READING in prev else ""   # the hand-written reading survives regeneration
    md.write_text("\n".join(L) + ("\n" + keep if keep else ""), encoding="utf-8")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("run_dir")
    a = ap.parse_args()
    r = analyse(Path(a.run_dir))
    write(r)
    print({s: v["groups"] for s, v in r["omitted"].items()}, f"wrote {OUT.with_suffix('.md').relative_to(ROOT)}")
