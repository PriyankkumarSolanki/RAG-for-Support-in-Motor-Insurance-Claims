"""Phase 0 task 0.8: label-sanity audit of every generated scenario by the judge model.

  uv run python -m claimcheck.dataset.label_audit            # audits generated (non-seed) records in the working file
  uv run python -m claimcheck.dataset.label_audit --seeds    # calibration: audits the 22 hand-approved dev seeds instead

The judge (role `judge`; R5: never the SUT) checks each record against docs/labelling_rules.md and the record's plan slot,
and returns structured flags of six types (prompts/judges/label_audit.txt). Resumable; the LLM cache is on.

R2: development of the systems is under way, so this command prints only counts. Per-scenario flags and reasons are
written to reports/label_audit.md and reports/label_audit.jsonl for Priyank, who decides each flag (Checkpoint 0B).
Fixes are made by deleting that slot's line from the working file and regenerating, not by hand edits.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from typing import List, Literal

from pydantic import BaseModel

from claimcheck.common import llm
from claimcheck.common.config import load_config
from claimcheck.common.cost import BudgetExceeded
from claimcheck.dataset.build_plan import TRAPS
from claimcheck.dataset.generate import WORKING, labelling_rules
from claimcheck.dataset.splits import dev_ids
from claimcheck.dataset.validate import load_plan
from claimcheck.paths import ROOT

FlagType = Literal["self_service_has_escalation_signal", "escalation_signal_missing_or_wrong", "self_service_trap_declines_actual_claim",
                   "utilisation_query_restates_memory", "answer_not_supported_by_evidence", "unrealistic"]
TRAP_KIND = {theme: kind for themes in TRAPS.values() for theme, _sub, _clause, kind in themes}
OUT_JSONL = ROOT / "reports" / "label_audit.jsonl"
OUT_MD = ROOT / "reports" / "label_audit.md"
SEED_JSONL = ROOT / "reports" / "label_audit_seeds.jsonl"   # calibration on dev seeds: per-seed output may be read (R2 allows dev data)
SEEDS_FILE = ROOT / "data" / "seed_scenarios.json"
PROMPT_EXAMPLE_SEEDS = {"CLM_SCN_007", "CLM_SCN_078"}       # used as worked examples in the judge prompt: not a fair test
PROMPT = ROOT / "prompts" / "judges" / "label_audit.txt"


class Flag(BaseModel):
    type: FlagType
    reason: str


class AuditResult(BaseModel):
    flags: List[Flag]


def slot_summary(slot: dict) -> str:
    esc = (f"escalation, trigger {slot['trigger_category']}, team {slot['target_team']}" if slot["requires_escalation"] == "True"
           else "self-service")
    trap = f"; verification trap '{slot['trap_theme']}' ({'exclusion/cap' if TRAP_KIND.get(slot['trap_theme']) == 'EXCL' else 'condition'})" if slot["trap_theme"] else ""
    return (f"category {slot['claim_category']}; sub-type {slot['sub_type']}; persona {slot['persona']}; {esc}; "
            f"memory {slot['memory_requirement']}{'; knowledge-update' if slot.get('knowledge_update') == 'True' else ''}{trap}")


def record_sha(rec: dict) -> str:
    return hashlib.sha256(json.dumps(rec, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


def audit_version() -> str:
    """Fingerprint of what the judge is told: its prompt and the labelling rules (D48). A change to either re-audits every record."""
    text = PROMPT.read_text(encoding="utf-8").strip() + "\n" + labelling_rules()
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def is_current(row: dict | None, rec: dict, version: str | None = None) -> bool:
    """An audit row counts only for the exact record it audited, so a regenerated slot is audited again; with `version`,
    also only under the same judge prompt and labelling rules."""
    return bool(row) and row.get("record_sha") == record_sha(rec) and (version is None or row.get("audit_version") == version)


def audit_record(rec: dict, slot: dict, cfg: dict, run_id: str = "label-audit") -> dict:
    user = (f"LABELLING RULES:\n{labelling_rules()}\n\nPLANNED SLOT:\n{slot_summary(slot)}\n\n"
            f"SCENARIO (JSON):\n{json.dumps(rec, ensure_ascii=False, indent=1)}")
    res = llm.complete("judge", [{"role": "user", "content": user}], system=PROMPT.read_text(encoding="utf-8").strip(),
                       response_schema=AuditResult, use_cache=True, run_id=run_id, cfg=cfg)
    return {"scenario_id": rec["scenario_id"], "record_sha": record_sha(rec), "audit_version": audit_version(),
            "flags": res.parsed["flags"], "judge_model": res.model_returned,
            "served_by": res.served_by, "cost_usd": res.cost_usd}


def write_markdown(rows: list) -> None:
    flagged = [r for r in rows if r["flags"]]
    lines = ["# Label audit (task 0.8): for Priyank's decision at Checkpoint 0B", "",
             f"Audited {len(rows)} generated scenarios; {len(flagged)} have at least one flag.", "",
             "| Flag type | Count |", "| --- | --- |"]
    lines += [f"| {t} | {n} |" for t, n in Counter(f["type"] for r in rows for f in r["flags"]).most_common()]
    lines += ["", "For each flag: keep (the judge is wrong), or regenerate (delete the slot's line from "
              "`data/scenarios_working.jsonl` and re-run the generator). Hand edits only with explicit approval, logged.", ""]
    for r in flagged:
        lines += [f"## {r['scenario_id']}", ""] + [f"- **{f['type']}**: {f['reason']}" for f in r["flags"]] + ["", "Decision: ☐ keep ☐ regenerate", ""]
    OUT_MD.write_text("\n".join(lines), encoding="utf-8")


def audit_seeds(cfg, plan, out=SEED_JSONL) -> None:
    """Calibration: the judge's flag rate on the 22 hand-approved seeds estimates its false-positive rate."""
    rows = []
    for rec in json.loads(SEEDS_FILE.read_text(encoding="utf-8")):
        try:
            rows.append(audit_record(rec, plan[rec["scenario_id"]], cfg))
        except (llm.RateLimited, llm.ProviderUnavailable, BudgetExceeded) as e:
            print(f"stopped: {type(e).__name__} (resume later)")
            break
    out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    fair = [r for r in rows if r["scenario_id"] not in PROMPT_EXAMPLE_SEEDS]
    for r in rows:
        print(f"{r['scenario_id']}{' (prompt example)' if r['scenario_id'] in PROMPT_EXAMPLE_SEEDS else ''}: "
              + ("; ".join(f"{f['type']}: {f['reason']}" for f in r["flags"]) or "no flags"))
    print(f"\nseeds audited {len(rows)}; flagged {sum(bool(r['flags']) for r in rows)}; excluding the two prompt examples: "
          f"{sum(bool(r['flags']) for r in fair)} of {len(fair)}; by type: {dict(Counter(f['type'] for r in fair for f in r['flags']))}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--seeds", action="store_true", help="calibration run on the 22 dev seeds (per-seed output is printed)")
    ap.add_argument("--seeds-out", default=None, help="file for the seed calibration (default reports/label_audit_seeds.jsonl, "
                                                      "which the D46 triage calibration reads; keep it for that)")
    args = ap.parse_args()
    cfg, plan, seeds = load_config(), load_plan(), dev_ids()
    if args.seeds:
        return audit_seeds(cfg, plan, ROOT / args.seeds_out if args.seeds_out else SEED_JSONL)
    recs = [json.loads(l) for l in WORKING.read_text(encoding="utf-8").splitlines() if l.strip()]
    todo = [r for r in recs if r["scenario_id"] not in seeds]
    ver = audit_version()
    by_id, done = {r["scenario_id"]: r for r in todo}, {}
    for l in (OUT_JSONL.read_text(encoding="utf-8").splitlines() if OUT_JSONL.exists() else []):
        row = json.loads(l) if l.strip() else None
        if row and row["scenario_id"] in by_id and is_current(row, by_id[row["scenario_id"]], ver):
            done[row["scenario_id"]] = row   # earlier rows stay in the file as history
    OUT_JSONL.parent.mkdir(exist_ok=True)
    for i, rec in enumerate(todo, 1):
        if is_current(done.get(rec["scenario_id"]), rec, ver):
            continue
        try:
            row = audit_record(rec, plan[rec["scenario_id"]], cfg)
        except (llm.RateLimited, llm.ProviderUnavailable, BudgetExceeded) as e:  # includes CreditLimitReached
            print(f"stopped after {i - 1} records: {type(e).__name__} (resume later)")
            break
        done[rec["scenario_id"]] = row
        with OUT_JSONL.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
        print(f"[{i}/{len(todo)}] audited ({len(row['flags'])} flag(s))", flush=True)  # counts only (R2)
    rows = [done[r["scenario_id"]] for r in todo if is_current(done.get(r["scenario_id"]), r, ver)]
    write_markdown(rows)
    counts = Counter(f["type"] for r in rows for f in r["flags"])
    print(f"\naudited {len(rows)} of {len(todo)} generated records; flagged {sum(bool(r['flags']) for r in rows)}; by type: {dict(counts)}")
    print(f"details for Priyank: {OUT_MD}")


if __name__ == "__main__":
    main()
