"""Phase 0 task 0.9: diversity report for the dataset (no model calls).

  uv run python -m claimcheck.dataset.diversity [--dataset data/scenarios_working.jsonl]

Distributions of personas, sub-types and trap themes (from the plan, for the filled slots), query and answer length,
near-duplicate queries, and the most repeated opening phrases. Writes reports/diversity.md. R2: prints only summary
numbers; the opening phrases (text fragments) are in the file, for Priyank.
"""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path

import numpy as np

from claimcheck.dataset import splits
from claimcheck.dataset.generate import WORKING
from claimcheck.dataset.validate import load_plan, near_duplicates
from claimcheck.paths import ROOT

OUT = ROOT / "reports" / "diversity.md"


def opening(text: str, n: int = 4) -> str:
    return " ".join(re.findall(r"[A-Za-z']+", text.lower())[:n])


def stats(values: list) -> str:
    a = np.array(values)
    return f"min {a.min()}, median {int(np.median(a))}, mean {a.mean():.1f}, max {a.max()}" if len(a) else "n/a"


def report(recs: list, plan: dict) -> tuple:
    slots = [plan[r["scenario_id"]] for r in recs if r["scenario_id"] in plan]
    q_len = [len(r["customer_query"].split()) for r in recs]
    a_len = [len(r["ground_truth_answer"].split()) for r in recs]
    dups = near_duplicates(recs)
    q_open = Counter(opening(r["customer_query"]) for r in recs).most_common(10)
    a_open = Counter(opening(r["ground_truth_answer"]) for r in recs).most_common(10)
    lines = [f"# Diversity report ({len(recs)} records)", "",
             f"Query length (words): {stats(q_len)}  ", f"Answer length (words): {stats(a_len)}  ",
             f"Near-duplicate query pairs (Jaccard >= 0.6): {len(dups)}", ""]
    for title, key in [("Personas", "persona"), ("Sub-types", "sub_type"), ("Trap themes", "trap_theme")]:
        c = Counter(s[key] for s in slots if s[key])
        lines += [f"## {title} ({len(c)} distinct)", "", "| Value | Count |", "| --- | --- |"] + [f"| {k} | {v} |" for k, v in c.most_common()] + [""]
    lines += ["## Most repeated query openings", ""] + [f"- \"{k}\" × {v}" for k, v in q_open] + [""]
    lines += ["## Most repeated answer openings", ""] + [f"- \"{k}\" × {v}" for k, v in a_open] + [""]
    if dups:
        lines += ["## Near-duplicates", ""] + [f"- {d}" for d in dups] + [""]
    summary = {"records": len(recs), "personas": len({s["persona"] for s in slots}), "sub_types": len({s["sub_type"] for s in slots}),
               "trap_themes": len({s["trap_theme"] for s in slots if s["trap_theme"]}), "near_duplicate_pairs": len(dups),
               "max_share_of_one_query_opening": round(q_open[0][1] / len(recs), 3) if recs else None,
               "max_share_of_one_answer_opening": round(a_open[0][1] / len(recs), 3) if recs else None}
    return "\n".join(lines), summary


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", default=str(splits.FROZEN if splits.FROZEN.exists() else WORKING))
    recs = splits.load_scenarios(Path(ap.parse_args().dataset))
    text, summary = report(recs, load_plan())
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(text, encoding="utf-8")
    print(json.dumps(summary, indent=1))
    print(f"details for Priyank: {OUT}")


if __name__ == "__main__":
    main()
