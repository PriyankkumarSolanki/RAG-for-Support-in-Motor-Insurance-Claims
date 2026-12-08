"""Checkpoint 0B (D48): answer-only repair of generated records whose reference answer states an unsupported policy fact.

  uv run python -m claimcheck.dataset.answer_repair            # every record whose current triage found a policy_fact flag

Regenerating a whole record removed about half of these answers but re-rolled the labels (D47), so this pass keeps the
scenario, its labels and its evidence, and asks the generator (role `generator`; R5: never the SUT) to rewrite only
`ground_truth_answer` (prompts/answer_repair.txt), with the policy-fact statements from the answer triage as input.
Every candidate gets the full Pass 1 check; failures go back to the model with the errors (up to 3 attempts), as in
generation. One round only: a record repaired once is not repaired again (Priyank's D46 rule), so what still fails after
the re-audit and re-triage is reported, not re-tried.

R2: prints counts only. reports/answer_repair_log.jsonl holds one line per record (hashes, attempts, tokens, cost; no text).
"""
from __future__ import annotations

import argparse
import copy
import json
import time
from collections import Counter

from pydantic import BaseModel

from claimcheck.common import llm
from claimcheck.common.config import load_config
from claimcheck.common.cost import BudgetExceeded
from claimcheck.dataset.answer_triage import OUT_JSONL as TRIAGE_JSONL, answer_flags
from claimcheck.dataset.corpus import load_corpus
from claimcheck.dataset.generate import WORKING, labelling_rules
from claimcheck.dataset.label_audit import OUT_JSONL as AUDIT_JSONL, audit_version, is_current, record_sha
from claimcheck.dataset.splits import dev_ids
from claimcheck.dataset.validate import check_record, load_plan
from claimcheck.paths import ROOT

PROMPT = ROOT / "prompts" / "answer_repair.txt"
LOG = ROOT / "reports" / "answer_repair_log.jsonl"
MAX_ATTEMPTS = 3


class RepairResult(BaseModel):
    ground_truth_answer: str


def policy_fact_items(audit_row: dict, triage_row: dict) -> list:
    """[(flag reason, triage why)] for the flags the triage called policy_fact."""
    return [(audit_row["flags"][it["flag_position"]]["reason"], it["why"]) for it in triage_row["items"] if it["kind"] == "policy_fact"]


def build_user(rec: dict, items: list, corpus: dict) -> str:
    er = rec["escalation_rule"]
    label = (f"escalated to the {er['target_team']} (trigger {er['trigger_category']})" if er["requires_escalation"] else "self-service")
    cited = list(dict.fromkeys(e["clause_id"] for e in rec["expected_evidence"]))
    lines = [f"LABELLING RULES:\n{labelling_rules()}", "", f"SCENARIO {rec['scenario_id']}, {label} (JSON):",
             json.dumps(rec, ensure_ascii=False, indent=1), "", "FULL TEXT OF THE CITED CLAUSES:"]
    lines += [f"- {c} ({corpus[c].title}): {corpus[c].text}" if c in corpus else f"- {c}: not in the booklet" for c in cited]
    lines += ["", "FLAGGED STATEMENTS (policy facts the cited clauses do not state):"]
    lines += [f"{n}. {reason} (Reviewer's note: {why})" for n, (reason, why) in enumerate(items)]
    return "\n".join(lines)


def repair_record(rec: dict, items: list, corpus: dict, plan: dict, cfg: dict | None = None, run_id: str = "answer-repair") -> tuple:
    """(repaired record or None, attempts, errors, LLM results). Only ground_truth_answer may change."""
    messages = [{"role": "user", "content": build_user(rec, items, corpus)}]
    system = PROMPT.read_text(encoding="utf-8").strip()
    results, errors = [], ["no attempt made"]
    for attempt in range(1, MAX_ATTEMPTS + 1):
        res = llm.complete("generator", messages, system=system, response_schema=RepairResult, use_cache=False,
                           run_id=run_id, cfg=cfg)
        results.append(res)
        answer = " ".join(res.parsed["ground_truth_answer"].split())
        cand = copy.deepcopy(rec)
        cand["ground_truth_answer"] = answer
        errors, _ = check_record(cand, corpus, plan)
        if answer == " ".join(rec["ground_truth_answer"].split()):
            errors = errors + ["the answer is unchanged, so the flagged statements are still in it"]
        if not errors:
            return cand, attempt, [], results
        messages += [{"role": "assistant", "content": json.dumps({"ground_truth_answer": answer}, ensure_ascii=False)},
                     {"role": "user", "content": "The corrected record failed these checks:\n- " + "\n- ".join(errors)
                                                 + "\nReturn the corrected JSON object only."}]
    return None, MAX_ATTEMPTS, errors, results


def replace_record(lines: list, new: dict) -> list:
    """The working file's lines with one record replaced in place (order kept)."""
    out, hit = [], 0
    for line in lines:
        if line.strip() and json.loads(line)["scenario_id"] == new["scenario_id"]:
            out.append(json.dumps(new, ensure_ascii=False))
            hit += 1
        else:
            out.append(line)
    if hit != 1:
        raise ValueError(f"{new['scenario_id']}: found {hit} lines in the working file, expected 1")
    return out


def already_repaired(log_rows: list) -> set:
    return {r["scenario_id"] for r in log_rows if r.get("ok")}


def current_rows(path, recs: dict, ver: str) -> dict:
    out = {}
    for line in (path.read_text(encoding="utf-8").splitlines() if path.exists() else []):
        row = json.loads(line) if line.strip() else None
        if row and row["scenario_id"] in recs and is_current(row, recs[row["scenario_id"]], ver):
            out[row["scenario_id"]] = row
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*")
    args = ap.parse_args()
    cfg, corpus, plan, dev, ver = load_config(), load_corpus(), load_plan(), dev_ids(), audit_version()
    lines = WORKING.read_text(encoding="utf-8").splitlines()
    recs = {json.loads(l)["scenario_id"]: json.loads(l) for l in lines if l.strip()}
    recs = {s: r for s, r in recs.items() if s not in dev}
    audit, triage = current_rows(AUDIT_JSONL, recs, ver), current_rows(TRIAGE_JSONL, recs, ver)
    if len(audit) != len(recs):
        raise SystemExit(f"{len(recs) - len(audit)} generated records have no current label-audit row; run label_audit first")
    untriaged = [s for s, a in audit.items() if answer_flags(a["flags"]) and s not in triage]
    if untriaged:
        raise SystemExit(f"{len(untriaged)} records with answer flags have no current triage row; run answer_triage first")
    log_rows = [json.loads(l) for l in LOG.read_text(encoding="utf-8").splitlines() if l.strip()] if LOG.exists() else []
    done_before = already_repaired(log_rows)
    todo = sorted(s for s, t in triage.items() if t["decision"] == "regenerate" and (not args.only or s in args.only))
    skipped = [s for s in todo if s in done_before]
    todo = [s for s in todo if s not in done_before]
    outcome = Counter()
    for i, sid in enumerate(todo, 1):
        items = policy_fact_items(audit[sid], triage[sid])
        try:
            new, attempts, errors, results = repair_record(recs[sid], items, corpus, plan, cfg)
        except (llm.RateLimited, llm.ProviderUnavailable, BudgetExceeded) as e:
            print(f"stopped after {i - 1} records: {type(e).__name__} (resume later)")
            break
        if new is not None:
            lines = replace_record(lines, new)
            WORKING.write_text("\n".join(lines) + "\n", encoding="utf-8")
        row = {"scenario_id": sid, "ok": new is not None, "attempts": attempts, "errors": errors, "flags_repaired": len(items),
               "sha_before": record_sha(recs[sid]), "sha_after": record_sha(new) if new else None, "audit_version": ver,
               "models_returned": sorted({r.model_returned for r in results}), "served_by": sorted({r.served_by or "" for r in results}),
               "input_tokens": sum(r.input_tokens for r in results), "output_tokens": sum(r.output_tokens for r in results),
               "reasoning_tokens": sum(r.reasoning_tokens or 0 for r in results),
               "cost_usd": round(sum(r.cost_usd for r in results), 6), "time": time.strftime("%Y-%m-%dT%H:%M:%S")}
        with LOG.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row) + "\n")
        outcome["repaired" if new is not None else "failed"] += 1
        print(f"[{i}/{len(todo)}] {'repaired' if new is not None else 'failed'} in {attempts} attempt(s)", flush=True)  # counts only (R2)
    print(f"answer repair: {dict(outcome)}; skipped as already repaired once: {len(skipped)}")


if __name__ == "__main__":
    main()
