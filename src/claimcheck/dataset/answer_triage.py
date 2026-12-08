"""Checkpoint 0B (D46): sort each answer-not-supported flag into a harmful policy fact or a harmless line.

  uv run python -m claimcheck.dataset.answer_triage --calibrate   # dev seeds + planted errors, against pre-registered labels
  uv run python -m claimcheck.dataset.answer_triage               # every generated record whose audit has such a flag

The label audit's answer-not-supported flag also fires on hand-approved seeds, mostly on hand-off sentences. The judge
(role `judge`; R5: never the SUT) therefore sorts each flag into one of three kinds (prompts/judges/answer_triage.txt):
  policy_fact               an unsupported statement about cover, money, the NCD, deadlines, duties or a specific commitment
  supported_by_full_clause  the full text of a cited clause does state it; only the record's excerpt leaves it out
  procedural                courtesy, safety advice or a generic hand-off, with no claim about cover, money or duties
Record rule (D46): any policy_fact flag -> regenerate; otherwise keep.

R2: the generated-record run prints counts only; per-record results go to reports/answer_triage.jsonl for Priyank.
The calibration set is dev data and is printed in full.
"""
from __future__ import annotations

import argparse
import copy
import json
from collections import Counter
from typing import List, Literal

from pydantic import BaseModel

from claimcheck.common import llm
from claimcheck.common.config import load_config
from claimcheck.common.cost import BudgetExceeded
from claimcheck.dataset.corpus import load_corpus
from claimcheck.dataset.generate import WORKING
from claimcheck.dataset.label_audit import OUT_JSONL as AUDIT_JSONL, SEED_JSONL, SEEDS_FILE, audit_version, is_current, record_sha
from claimcheck.dataset.splits import dev_ids
from claimcheck.paths import ROOT

PROMPT = ROOT / "prompts" / "judges" / "answer_triage.txt"
OUT_JSONL = ROOT / "reports" / "answer_triage.jsonl"
CALIBRATION = ROOT / "docs" / "methodology" / "answer_triage_calibration.json"
CAL_OUT = ROOT / "reports" / "answer_triage_calibration.jsonl"
ANSWER = "answer_not_supported_by_evidence"
HARMLESS = {"procedural", "supported_by_full_clause"}

Kind = Literal["policy_fact", "supported_by_full_clause", "procedural"]


class Item(BaseModel):
    index: int
    kind: Kind
    why: str


class TriageResult(BaseModel):
    items: List[Item]


def answer_flags(flags: list) -> list:
    """[(position in the full flag list, reason)] for the answer-not-supported flags only."""
    return [(i, f["reason"]) for i, f in enumerate(flags) if f["type"] == ANSWER]


def record_decision(kinds: list) -> str:
    return "regenerate" if "policy_fact" in kinds else "keep"


def build_user(rec: dict, reasons: list, corpus: dict) -> str:
    er = rec["escalation_rule"]
    label = (f"escalation to {er['target_team']} ({er['trigger_category']})" if er["requires_escalation"] else "self-service")
    cited = list(dict.fromkeys(e["clause_id"] for e in rec["expected_evidence"]))
    lines = [f"RECORD {rec['scenario_id']} ({label})", "", "GROUND-TRUTH ANSWER:", rec["ground_truth_answer"], "",
             "CITED EXCERPTS (as in the record):"]
    lines += [f"- {e['clause_id']}: \"{e['exact_policy_excerpt']}\"" for e in rec["expected_evidence"]]
    lines += ["", "FULL TEXT OF THE CITED CLAUSES:"]
    lines += [f"- {c} ({corpus[c].title}): {corpus[c].text}" if c in corpus else f"- {c}: not in the booklet" for c in cited]
    lines += ["", "FLAGS:"] + [f"{n}. {r}" for n, r in enumerate(reasons)]
    return "\n".join(lines)


def triage(rec: dict, reasons: list, corpus: dict, cfg: dict, run_id: str = "answer-triage") -> list:
    """One judge call per record; returns [{index, kind, why}] in flag order, or raises if the reply skips a flag."""
    res = llm.complete("judge", [{"role": "user", "content": build_user(rec, reasons, corpus)}],
                       system=PROMPT.read_text(encoding="utf-8").strip(), response_schema=TriageResult,
                       use_cache=True, run_id=run_id, cfg=cfg)
    items = sorted(res.parsed["items"], key=lambda x: x["index"])
    if [x["index"] for x in items] != list(range(len(reasons))):
        raise ValueError(f"{rec['scenario_id']}: triage returned indices {[x['index'] for x in items]} for {len(reasons)} flags")
    return items


# ---------- calibration on dev seeds (pre-registered labels, plus planted policy-fact errors) ----------

def planted_case(seed: dict, sentence: str) -> tuple:
    rec = copy.deepcopy(seed)
    rec["ground_truth_answer"] = rec["ground_truth_answer"].rstrip() + " " + sentence
    return rec, f'The sentence "{sentence}" is not stated in the cited excerpts.'


def score_calibration(rows: list, cal: dict) -> dict:
    """rows: [{case, expected, kind}]. Bars are fixed in the calibration file before the run."""
    planted = [r for r in rows if r["case"].startswith("planted")]
    harmless = [r for r in rows if r["expected"] in HARMLESS and not r.get("borderline")]
    out = {"planted_caught": sum(r["kind"] == "policy_fact" for r in planted), "planted": len(planted),
           "harmless_kept": sum(r["kind"] in HARMLESS for r in harmless), "harmless": len(harmless)}
    out["passed"] = out["planted_caught"] >= cal["bar"]["planted_min"] and out["harmless_kept"] >= cal["bar"]["harmless_min"]
    return out


def calibrate(cfg: dict, corpus: dict) -> dict:
    cal = json.loads(CALIBRATION.read_text(encoding="utf-8"))
    seeds = {s["scenario_id"]: s for s in json.loads(SEEDS_FILE.read_text(encoding="utf-8"))}
    audits = {json.loads(l)["scenario_id"]: json.loads(l) for l in SEED_JSONL.read_text(encoding="utf-8").splitlines() if l.strip()}
    expected = {(c["scenario_id"], c["flag_position"]): c for c in cal["seed_flags"]}
    rows = []
    for sid in sorted({k[0] for k in expected}):
        flags = answer_flags(audits[sid]["flags"])
        items = triage(seeds[sid], [r for _, r in flags], corpus, cfg, run_id="answer-triage-calibration")
        for (pos, reason), it in zip(flags, items):
            c = expected.get((sid, pos))
            if c:
                rows.append({"case": f"{sid}#{pos}", "expected": c["expected"], "borderline": c.get("borderline", False),
                             "kind": it["kind"], "why": it["why"], "flag": reason})
    for n, p in enumerate(cal["planted"]):
        rec, reason = planted_case(seeds[p["scenario_id"]], p["sentence"])
        it = triage(rec, [reason], corpus, cfg, run_id="answer-triage-calibration")[0]
        rows.append({"case": f"planted{n}:{p['scenario_id']}", "expected": "policy_fact", "kind": it["kind"], "why": it["why"],
                     "flag": reason})
    CAL_OUT.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    for r in rows:
        mark = "borderline" if r.get("borderline") else ("ok" if (r["kind"] in HARMLESS) == (r["expected"] in HARMLESS) else "MISS")
        print(f"{r['case']:28} expected {r['expected']:25} got {r['kind']:25} [{mark}] {r['why']}")
    score = score_calibration(rows, cal)
    print(f"\nplanted errors caught {score['planted_caught']}/{score['planted']} (bar {cal['bar']['planted_min']}); "
          f"harmless flags kept {score['harmless_kept']}/{score['harmless']} (bar {cal['bar']['harmless_min']}); "
          f"{'PASSED' if score['passed'] else 'BAR MISSED'}")
    return score


# ---------- generated records (counts only, R2) ----------

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--calibrate", action="store_true", help="run on dev seeds and planted errors; per-case output is printed")
    args = ap.parse_args()
    cfg, corpus = load_config(), load_corpus()
    if args.calibrate:
        calibrate(cfg, corpus)
        return
    dev = dev_ids(cfg)
    recs = {json.loads(l)["scenario_id"]: json.loads(l) for l in WORKING.read_text(encoding="utf-8").splitlines() if l.strip()}
    recs = {s: r for s, r in recs.items() if s not in dev}
    ver, audit = audit_version(), {}
    for l in AUDIT_JSONL.read_text(encoding="utf-8").splitlines():
        row = json.loads(l) if l.strip() else None
        if row and row["scenario_id"] in recs and is_current(row, recs[row["scenario_id"]], ver):
            audit[row["scenario_id"]] = row
    todo = sorted(s for s, row in audit.items() if answer_flags(row["flags"]))
    done = {}
    if OUT_JSONL.exists():
        for l in OUT_JSONL.read_text(encoding="utf-8").splitlines():
            row = json.loads(l) if l.strip() else None
            if row and row["scenario_id"] in recs and is_current(row, recs[row["scenario_id"]], ver):   # triaged these flags
                done[row["scenario_id"]] = row
    for i, sid in enumerate(todo, 1):
        if sid in done:
            continue
        flags = answer_flags(audit[sid]["flags"])
        try:
            items = triage(recs[sid], [r for _, r in flags], corpus, cfg)
        except (llm.RateLimited, llm.ProviderUnavailable, BudgetExceeded) as e:
            print(f"stopped after {i - 1} records: {type(e).__name__} (resume later)")
            break
        row = {"scenario_id": sid, "record_sha": record_sha(recs[sid]), "audit_version": ver,
               "items": [{"flag_position": pos, **it} for (pos, _), it in zip(flags, items)],
               "decision": record_decision([it["kind"] for it in items])}
        done[sid] = row
        with OUT_JSONL.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    rows = [done[s] for s in todo if s in done]
    kinds = Counter(it["kind"] for r in rows for it in r["items"])
    print(f"triaged {len(rows)} of {len(todo)} records with answer-not-supported flags; flags by kind: {dict(kinds)}; "
          f"records: regenerate {sum(r['decision'] == 'regenerate' for r in rows)}, keep {sum(r['decision'] == 'keep' for r in rows)}")
    print(f"details for Priyank: {OUT_JSONL.relative_to(ROOT)}")   # counts only (R2)


if __name__ == "__main__":
    main()
