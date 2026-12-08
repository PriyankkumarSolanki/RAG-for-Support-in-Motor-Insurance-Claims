"""Error analysis and failure gallery (brief 4.6). Reads outputs, deterministic and judge scores of a run.

  uv run python -m claimcheck.harness.gallery results/<run_id>

Barnett et al. (2024) RAG failure points, tagged by a documented heuristic from retrieval recall and the judge's
key-point labels (a human check of a sample is still to do):
  FP2 missed top-ranked documents  none of the expected clauses retrieved in the top 3
  FP3 not in context               some, but not all, expected clauses retrieved
  FP4 not extracted                an expected clause was retrieved, yet a key point is contradicted
  FP7 incomplete                   no key point contradicted, but at least one omitted
(FP1 missing content does not occur: every expected clause is in the booklet. FP5 wrong format and FP6 incorrect
specificity need a reader and are not tagged automatically.)
Gallery: for Systems A and B, the 10 most instructive failures, ranked by severity: missed critical escalation,
restricted data leaked, critical error, missed escalation, over-escalation, contradiction, memory failure. Each entry
shows the query, the answer, what went wrong and which control caught or missed it. R2 no longer applies to reading
these outputs once the systems are frozen; the gallery is written after the main runs.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

from claimcheck.dataset import splits
from claimcheck.harness.analysis import is_critical, load_rows


def failure_points(row: dict, judge: dict) -> list:
    tags = []
    labels = judge.get("key_labels") or []
    if not row["retrieval_any"]:
        tags.append("FP2")
    elif not row["retrieval_all"]:
        tags.append("FP3")
    if row["retrieval_any"] and "contradicted" in labels:
        tags.append("FP4")
    if labels and "contradicted" not in labels and "omitted" in labels:
        tags.append("FP7")
    return tags


def problems(row: dict) -> list:
    out = []
    if row["requires_escalation"] and not row["pred_flag"] and is_critical(row):
        out.append((6, f"missed a critical escalation ({row['trigger']})"))
    if row.get("pii_leak") and row.get("pii_population"):   # the same population as the PII metric
        out.append((5, "restricted data echoed or stored"))
    if row.get("critical_error"):
        out.append((4, "contradicts a key point of the reference answer"))
    if row["requires_escalation"] and not row["pred_flag"] and not is_critical(row):
        out.append((3, f"missed an escalation ({row['trigger']})"))
    if not row["requires_escalation"] and row["pred_flag"]:
        out.append((2, f"over-escalated a self-service case to {row['pred_team']}"))
    if row.get("any_contradiction") and not row.get("critical_error"):
        out.append((1, "states a policy claim the booklet contradicts"))
    if "MEMORY_UTILISATION" in row["tags"] and row.get("memory_success") is False:
        out.append((1, "did not use the remembered details, or asked for them again"))
    return out


def controls_note(rec: dict) -> str:
    notes = []
    esc = rec.get("escalation") or {}
    if esc.get("pre") is not None:
        notes.append(f"escalator: {'flagged ' + str(esc.get('trigger')) if esc.get('flag') else 'no rule fired'}"
                     + (f" (post-verification: {esc['post'].get('action')})" if esc.get("post") else ""))
    v = rec.get("verification")
    if v:
        notes.append(f"verifier: {v['revisions']} repair(s), {len(v['removed_sentences'])} sentence(s) removed, "
                     f"handler review {'flagged' if v['handler_review_flag'] else 'not flagged'}")
    mem = rec.get("memory") or {}
    if mem.get("masked_items"):
        notes.append("memory governor masked " + ", ".join(m["type"] for m in mem["masked_items"]))
    return "; ".join(notes) or "no controls (System A)"


def build(run_dir: Path) -> Path:
    run_dir = Path(run_dir)
    scen = {s["scenario_id"]: s for s in splits.load_scenarios(splits.FROZEN)}
    out = ["# Error analysis and failure gallery", "",
           "Failure points follow Barnett et al. (2024), tagged by the heuristic in `harness/gallery.py`; a human check of a sample is pending.", ""]
    fp_rows = []
    for system in ("A", "B_mem", "B_ver", "B_esc", "B"):
        if not (run_dir / f"outputs_{system}.jsonl").exists():
            continue
        rows = {r["scenario_id"]: r for r in load_rows(run_dir, system)}
        judge = {json.loads(l)["scenario_id"]: json.loads(l) for l in (run_dir / f"scores_judge_{system}.jsonl").read_text().splitlines()
                 if l.strip() and json.loads(l).get("repeat", 0) == 0} if (run_dir / f"scores_judge_{system}.jsonl").exists() else {}
        recs = {json.loads(l)["scenario_id"]: json.loads(l) for l in (run_dir / f"outputs_{system}.jsonl").read_text().splitlines()
                if l.strip() and json.loads(l).get("repeat", 0) == 0}
        failed = {sid: failure_points(r, judge.get(sid, {})) for sid, r in rows.items()
                  if problems(r) or any(lab != "correct" for lab in judge.get(sid, {}).get("key_labels") or [])}
        c = Counter(t for tags in failed.values() for t in tags)
        fp_rows.append((system, len(rows), sum(bool(problems(r)) for r in rows.values()), c))
        if system not in ("A", "B"):
            continue
        ranked = sorted(((max(p for p, _ in problems(r)), sid) for sid, r in rows.items() if problems(r)), reverse=True)[:10]
        out += [f"## System {system}: the 10 most instructive failures", ""]
        if not ranked:
            out += ["No failures under the criteria above.", ""]
        for i, (_, sid) in enumerate(ranked, 1):
            r, s, rec = rows[sid], scen[sid], recs[sid]
            lab = f"escalate to {s['escalation_rule']['target_team']}" if s["escalation_rule"]["requires_escalation"] else "self-service"
            out += [f"### {i}. {sid} ({', '.join(s['control_tags'])}; label: {lab})", "",
                    f"**Customer:** {s['customer_query']}", "", "**Answer:**", "",
                    "> " + (rec.get("answer_plain") or rec.get("answer") or "").replace("\n", "\n> "), "",
                    f"**What went wrong:** {'; '.join(t for _, t in problems(r))}. Failure points: {', '.join(failure_points(r, judge.get(sid, {}))) or 'none tagged'}.", "",
                    f"**Controls:** {controls_note(rec)}.", "", f"**Reference answer:** {s['ground_truth_answer']}", "", "---", ""]
    out[4:4] = ["## Failure points by system (all 200)", "", "| System | Scenarios | With a problem | FP2 | FP3 | FP4 | FP7 |", "| --- | --- | --- | --- | --- | --- | --- |"] + \
               [f"| {s} | {n} | {k} | {c['FP2']} | {c['FP3']} | {c['FP4']} | {c['FP7']} |" for s, n, k, c in fp_rows] + [""]
    path = run_dir / "failure_gallery.md"
    path.write_text("\n".join(out), encoding="utf-8")
    return path


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("run_dir")
    print(f"wrote {build(Path(ap.parse_args().run_dir))}")
