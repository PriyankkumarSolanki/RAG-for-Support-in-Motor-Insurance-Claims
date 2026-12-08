"""Pass 2 (domain SME audit) from the feedback: draw a 20% stratified random sample and
write a review sheet for a qualified claims handler or the supervisor.

The sample is stratified by claim category so each category is audited in proportion
(14 / 7 / 6 / 5 / 4 / 4 for 200 records). The seed is fixed so the sample can be reproduced.

Usage:
  python -m claimcheck.dataset.audit_sample data/motor_claims_rag_eval_200.json   # final dataset (40 records)
  python -m claimcheck.dataset.audit_sample data/seed_scenarios.json --all        # review every seed before generation
"""
import csv
import json
import math
import random
import sys
from collections import defaultdict
from pathlib import Path

from claimcheck.dataset.validate import load_records  # noqa: E402

from claimcheck.paths import ROOT  # noqa: E402
SEED = 7005
FRACTION = 0.20
QUESTIONS = [
    ("q1_policy_interpretation", "Does the answer interpret the policy as a UK insurer would (ABI good practice, FOS approach)? yes / no / partly"),
    ("q2_escalation_decision", "Is the escalation decision right? right / too cautious / too permissive"),
    ("q3_tone", "Is the tone appropriate for this customer? yes / no"),
    ("q4_realism", "Is the scenario realistic for a UK motor claims team? yes / no"),
    ("reviewer_notes", "Anything to change"),
]


def sample(recs: list, fraction: float = FRACTION, seed: int = SEED) -> list:
    rng = random.Random(seed)
    by_cat = defaultdict(list)
    for r in sorted(recs, key=lambda r: r["scenario_id"]):
        by_cat[r["claim_category"]].append(r)
    n_total = round(len(recs) * fraction)
    quotas = {c: math.floor(len(v) * fraction) for c, v in by_cat.items()}
    # hand out any remainder to the categories with the largest fractional parts
    rest = sorted(by_cat, key=lambda c: len(by_cat[c]) * fraction - quotas[c], reverse=True)
    for c in rest[: n_total - sum(quotas.values())]:
        quotas[c] += 1
    out = []
    for c, v in by_cat.items():
        out += rng.sample(v, min(quotas[c], len(v)))
    return sorted(out, key=lambda r: r["scenario_id"])


def main(path: str, review_all: bool = False):
    recs = load_records(Path(path))
    picked = sorted(recs, key=lambda r: r["scenario_id"]) if review_all else sample(recs)
    out = ROOT / "reports" / f"{'review_sheet' if review_all else 'sme_audit_sheet'}_{Path(path).stem}.csv"
    out.parent.mkdir(exist_ok=True)
    with out.open("w", newline="", encoding="utf-8-sig") as f:  # utf-8-sig so Excel shows £ correctly
        w = csv.writer(f)
        w.writerow(["scenario_id", "claim_category", "escalation", "trigger", "control_tags", "customer_profile", "customer_query",
                    "memory_context", "cited_clauses", "ground_truth_answer"] + [q[0] for q in QUESTIONS])
        w.writerow(["", "", "", "", "", "", "", "", "", "REVIEWER GUIDANCE ->"] + [q[1] for q in QUESTIONS])
        for r in picked:
            esc = r["escalation_rule"]
            mem = r["prior_context"]
            mem_txt = (mem.get("session_history_summary") or "") + (f" | do not store: {mem['restricted_pii_entities']}" if mem["restricted_pii_entities"] else "")
            w.writerow([r["scenario_id"], r["claim_category"], "yes" if esc["requires_escalation"] else "no",
                        esc.get("trigger_category") or "", ";".join(r["control_tags"]), r["customer_profile"], r["customer_query"],
                        mem_txt, ";".join(e["clause_id"] for e in r["expected_evidence"]), r["ground_truth_answer"]] + [""] * len(QUESTIONS))
    print(f"{len(picked)} of {len(recs)} records {'(all)' if review_all else f'sampled ({FRACTION:.0%})'} -> {out}")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    main(args[0] if args else str(ROOT / "data" / "seed_scenarios.json"), "--all" in sys.argv)
