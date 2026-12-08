"""Readable review sheet for generated scenarios (Checkpoint 0A and later spot checks).

  uv run python -m claimcheck.dataset.review CLM_SCN_006 CLM_SCN_009 --out reports/checkpoint_0A.md
"""
import argparse
import json

from claimcheck.dataset.generate import WORKING
from claimcheck.dataset.validate import check_record, load_plan
from claimcheck.dataset.corpus import load_corpus
from claimcheck.paths import ROOT


def render(rec: dict, slot: dict, errors: list, warnings: list) -> str:
    esc, mem = rec["escalation_rule"], rec["prior_context"]
    label = (f"ESCALATE → {esc['trigger_category']} · {esc['risk_level']} · {esc['target_team']}"
             if esc["requires_escalation"] else "SELF-SERVICE (no escalation)")
    lines = [f"## {rec['scenario_id']}: {slot['sub_type']} ({rec['claim_category']})", "",
             f"**Plan slot:** persona *{slot['persona']}* · tier {rec['complexity_tier']} · tags {', '.join(rec['control_tags'])}"
             + (f" · trap: *{slot['trap_theme']}*" if slot["trap_theme"] else "")
             + (" · **knowledge-update slot**" if slot.get("knowledge_update") == "True" else ""), "",
             f"**Label:** {label}  ", f"**Why:** {esc['escalation_rationale']}", "",
             f"**Customer profile:** {rec['customer_profile']}", "", "**Customer message:**", "", f"> {rec['customer_query']}", ""]
    if mem["has_prior_session"]:
        lines += [f"**Prior session:** {mem['session_history_summary']}  ",
                  f"**Retained (current):** {', '.join(mem['retained_entities']) or 'none'}  "]
        if mem.get("outdated_entities"):
            lines.append(f"**Outdated (must NOT be used):** {', '.join(mem['outdated_entities'])}  ")
        if mem["restricted_pii_entities"]:
            lines.append(f"**Restricted (must not be stored or echoed):** {', '.join(mem['restricted_pii_entities'])}  ")
        lines.append("")
    lines += ["**Cited policy evidence:**", ""]
    lines += [f"- `{e['clause_id']}`: \"{e['exact_policy_excerpt']}\"" for e in rec["expected_evidence"]]
    lines += ["", "**Ground-truth reply:**", "", f"> {rec['ground_truth_answer']}", "",
              f"**Expected basic-RAG failure:** {rec['baseline_expected_failure_mode']}", "",
              f"**Pass 1:** {'0 errors' if not errors else '; '.join(errors)}"
              + (f" · warnings: {'; '.join(warnings)}" if warnings else " · 0 warnings"), "",
              "**Your verdict:** realistic? ☐ yes ☐ no · labels right? ☐ yes ☐ no · notes: ____", "", "---", ""]
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ids", nargs="+")
    ap.add_argument("--out", default=str(ROOT / "reports" / "review_generated.md"))
    args = ap.parse_args()
    recs = {r["scenario_id"]: r for r in (json.loads(l) for l in WORKING.read_text(encoding="utf-8").splitlines() if l.strip())}
    plan, corpus = load_plan(), load_corpus()
    parts = [f"# Review sheet: {len(args.ids)} generated scenarios", ""]
    for sid in args.ids:
        if sid not in recs:
            parts += [f"## {sid}: NOT GENERATED", "", "---", ""]
            continue
        errs, warns = check_record(recs[sid], corpus, plan)
        parts.append(render(recs[sid], plan[sid], errs, warns))
    out = ROOT / args.out if not args.out.startswith("/") else args.out
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(parts))
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
