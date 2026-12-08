"""Checkpoint 0B review sheet: the flagged generated records in priority order, for Priyank's decisions.

  uv run python -m claimcheck.dataset.review_sheet             round-1 sheet
  uv run python -m claimcheck.dataset.review_sheet --decide    apply the approved D46 rules to its decision column
  uv run python -m claimcheck.dataset.review_sheet --round2    round-2 sheet: what is still flagged after regeneration (D47)
  uv run python -m claimcheck.dataset.review_sheet --round3    round-3 sheet: all generated records under the clarified R5 (D48)

Writes two files for Priyank:
  reports/label_review_0B.csv  one row per decision, with blank `decision` and `notes` columns
  reports/label_review_0B.md   the same order, with each record, its plan slot, the judge's reasons and the full
                               text of every clause the record cites
R2: this command prints counts only. The files hold test-set content and are not opened during development.

Priority (the escalation labels are the ground truth for RQ3, so they come first):
  S  open decisions on dev seeds (078, 058, 051, 013)
  1  a flag on the escalation label: self-service record with an escalation signal, escalation signal missing or
     wrong, or a trap answer that declines the actual claim
  2  judged unrealistic
  3  utilisation query restates the memory
  4  sample: up to 5 records from each generator setting whose only flag type is answer-not-supported (fixed seed),
     read first to see whether these flags are harmless hand-off sentences, as on the seeds
  5  the other answer-not-supported-only records: one group decision after the sample
"""
from __future__ import annotations

import csv
import json
import random
from collections import Counter

from claimcheck.dataset.corpus import load_corpus
from claimcheck.dataset.generate import TRAP_KIND, WORKING
from claimcheck.dataset.label_audit import OUT_JSONL as AUDIT_JSONL, SEED_JSONL, SEEDS_FILE, is_current, slot_summary
from claimcheck.dataset.splits import dev_ids
from claimcheck.dataset.validate import load_plan
from claimcheck.paths import ROOT

OUT_CSV = ROOT / "reports" / "label_review_0B.csv"
OUT_MD = ROOT / "reports" / "label_review_0B.md"
REGEN_IDS = ROOT / "reports" / "regenerate_d43_ids.txt"
SAMPLE_SEED = 44          # D44
SAMPLE_PER_BATCH = 5

ESC_TYPES = {"self_service_has_escalation_signal", "escalation_signal_missing_or_wrong", "self_service_trap_declines_actual_claim"}
ANSWER = "answer_not_supported_by_evidence"
PRIORITY_LABEL = {
    "S": "open decision on a dev seed",
    "1": "flag on the escalation label",
    "2": "judged unrealistic",
    "3": "utilisation query restates memory",
    "4": "answer-not-supported only: sample to read first",
    "5": "answer-not-supported only: group decision after the sample",
}
BATCH_ON, BATCH_DEFAULT = "reasoning on (D43-D44)", "default reasoning (first OpenRouter pass)"

# Open seed items (dev data; found in Phase 2 and in the judge calibration run, D39 and D42)
SEED_ITEMS = {
    "CLM_SCN_078": "The answer calls the SIU review 'a standard step for repeat claims'; the cited clauses do not say this (open since D39).",
    "CLM_SCN_058": "The incident (catalytic-converter theft with pipe damage) does not fit the record's claim category (calibration, D42).",
    "CLM_SCN_051": "The sub-type is an untraced hit-and-run, but the police traced the other driver (calibration, D42).",
    "CLM_SCN_013": "The judge says the GBP 350 excess is not tied to approved repairers in the cited excerpt. The full clause SEC_2_CLAUSE_2.1 does tie it, but the record's excerpt leaves that sentence out (calibration, D42).",
}

CSV_COLUMNS = ["review_order", "priority", "priority_label", "scenario_id", "batch", "claim_category", "sub_type", "persona",
               "requires_escalation", "trigger_category", "target_team", "trap_theme", "memory_requirement", "knowledge_update",
               "flag_types", "judge_reasons", "open_issue", "decision", "notes"]


def flag_types(row: dict) -> set:
    return {f["type"] for f in row["flags"]}


def priority_of(types: set) -> str | None:
    """'1'-'3' for the fixed groups, 'answer' when the only flag type is answer-not-supported, None when unflagged."""
    if types & ESC_TYPES:
        return "1"
    if "unrealistic" in types:
        return "2"
    if "utilisation_query_restates_memory" in types:
        return "3"
    if types == {ANSWER}:
        return "answer"
    if types:
        raise ValueError(f"unknown flag types: {sorted(types)}")
    return None


def choose_sample(answer_only: dict, per_batch: int = SAMPLE_PER_BATCH, seed: int = SAMPLE_SEED) -> set:
    """answer_only: {scenario_id: batch}. Up to `per_batch` ids from each batch, reproducible for a fixed seed."""
    rng, picked = random.Random(seed), set()
    for batch in sorted(set(answer_only.values())):
        ids = sorted(s for s, b in answer_only.items() if b == batch)
        picked |= set(rng.sample(ids, min(per_batch, len(ids))))
    return picked


def current_audit(recs: dict, audit_rows: list) -> dict:
    """{scenario_id: audit row} for the exact current record; refuses if any record lacks one."""
    cur = {}
    for row in audit_rows:
        rec = recs.get(row["scenario_id"])
        if rec is not None and is_current(row, rec):
            cur[row["scenario_id"]] = row
    missing = sorted(set(recs) - set(cur))
    if missing:
        raise ValueError(f"{len(missing)} generated records have no current label-audit row; run label_audit first")
    return cur


def build_rows(recs: dict, audit_rows: list, plan: dict, regen_ids: set) -> list:
    """recs: generated (non-seed) records by id. Returns the flagged records in review order."""
    cur = current_audit(recs, audit_rows)
    rows, answer_only = [], {}
    for sid in sorted(recs):
        p = priority_of(flag_types(cur[sid]))
        if p is None:
            continue
        batch = BATCH_ON if sid in regen_ids else BATCH_DEFAULT
        if p == "answer":
            answer_only[sid] = batch
        rows.append({"scenario_id": sid, "priority": p, "batch": batch, "audit": cur[sid]})
    sample = choose_sample(answer_only)
    for r in rows:
        if r["priority"] == "answer":
            r["priority"] = "4" if r["scenario_id"] in sample else "5"
    return sorted(rows, key=lambda r: (r["priority"], r["scenario_id"]))


def _csv_row(order: int, priority: str, sid: str, batch: str, slot: dict, flags: list, issue: str = "") -> dict:
    return {"review_order": order, "priority": priority, "priority_label": PRIORITY_LABEL[priority], "scenario_id": sid,
            "batch": batch, **{k: slot.get(k, "") for k in ("claim_category", "sub_type", "persona", "requires_escalation",
                                                             "trigger_category", "target_team", "trap_theme", "memory_requirement",
                                                             "knowledge_update")},
            "flag_types": "; ".join(sorted({f["type"] for f in flags})), "judge_reasons": " | ".join(f"{f['type']}: {f['reason']}" for f in flags),
            "open_issue": issue, "decision": "", "notes": ""}


def _render_record(rec: dict, corpus: dict) -> list:
    pc, er = rec["prior_context"], rec["escalation_rule"]
    lines = [f"**Complexity:** {rec['complexity_tier']} · **Control tags:** {', '.join(rec['control_tags'])}", "",
             f"**Customer profile:** {rec['customer_profile']}", "", f"**Customer query:** {rec['customer_query']}", "",
             f"**Prior session:** {'yes' if pc['has_prior_session'] else 'no'}"]
    if pc.get("session_history_summary"):
        lines.append(f"- Summary: {pc['session_history_summary']}")
    for key, label in (("retained_entities", "Retained"), ("restricted_pii_entities", "Restricted (must not be stored)"),
                       ("outdated_entities", "Outdated (must not be used)")):
        if pc.get(key):
            lines.append(f"- {label}: {'; '.join(pc[key])}")
    lines += ["", f"**Escalation label:** requires_escalation={er['requires_escalation']}, risk {er['risk_level']}, "
                  f"trigger {er.get('trigger_category') or '-'}, team {er.get('target_team') or '-'}",
              f"- Rationale: {er['escalation_rationale']}", "", "**Expected evidence (as cited in the record):**"]
    lines += [f"- `{e['clause_id']}`: \"{e['exact_policy_excerpt']}\"" for e in rec["expected_evidence"]]
    lines += ["", f"**Ground-truth answer:** {rec['ground_truth_answer']}", "",
              f"**Expected basic-RAG failure:** {rec['baseline_expected_failure_mode']}", "", "**Cited clauses, full text:**"]
    for cid in dict.fromkeys(e["clause_id"] for e in rec["expected_evidence"]):
        c = corpus.get(cid)
        lines.append(f"- `{cid}` {c.title}: {c.text}" if c else f"- `{cid}`: not in the booklet")
    return lines + [""]


def write_outputs(rows: list, recs: dict, seeds: dict, seed_audit: dict, plan: dict, corpus: dict) -> Counter:
    csv_rows, md, order = [], [], 0
    counts = Counter(r["priority"] for r in rows)
    counts["S"] = len(SEED_ITEMS)
    md += ["# Checkpoint 0B review sheet", "",
           "For Priyank. Record each decision in the `decision` column of `reports/label_review_0B.csv` "
           "(same order as this file):", "",
           "- **keep**: the judge is wrong, or the issue is harmless.",
           "- **regenerate**: the slot's line is deleted from `data/scenarios_working.jsonl` and the generator re-run (D43 settings), then re-audited.",
           "- **fix**: a hand edit, only with your explicit approval, logged in `docs/decisions.md`.", "",
           "A judge flag is a prompt to look, not proof of an error: the same judge flags 11 of the 20 hand-approved seeds "
           "(mostly hand-off sentences such as \"who will contact you\" that the clauses do not state word for word).", "",
           "| Priority | What | Records |", "| --- | --- | --- |"]
    md += [f"| {p} | {PRIORITY_LABEL[p]} | {counts[p]} |" for p in sorted(PRIORITY_LABEL, key=lambda p: (p != "S", p))]
    md += ["", "Priority 4 is a fixed-seed sample (seed 44, up to 5 per generator setting). If those flags turn out to be "
               "harmless hand-off sentences, priority 5 can take one group decision; if not, it needs reading record by record.",
           "", "Seeds are the dev set used in Phases 1-2. Changing one before the freeze needs your approval (R11); "
               "the dev results already logged stay tied to the earlier version in git.", ""]

    md += ["---", "", "## Priority S: open decisions on dev seeds", ""]
    for sid, issue in SEED_ITEMS.items():
        order += 1
        flags = seed_audit.get(sid, {}).get("flags", [])
        csv_rows.append(_csv_row(order, "S", sid, "dev seed (hand-written)", plan[sid], flags, issue))
        md += [f"### {order}. {sid} (dev seed)", "", f"**Open issue:** {issue}", "", f"**Plan slot:** {slot_summary(plan[sid])}", "",
               "**Judge calibration flags:**"] + ([f"- *{f['type']}*: {f['reason']}" for f in flags] or ["- none"]) + [""]
        md += _render_record(seeds[sid], corpus) + ["Decision: keep / fix (record it in the CSV)", ""]

    last = None
    for r in rows:
        if r["priority"] != last:
            last = r["priority"]
            md += ["---", "", f"## Priority {last}: {PRIORITY_LABEL[last]}", ""]
        order += 1
        sid, flags = r["scenario_id"], r["audit"]["flags"]
        csv_rows.append(_csv_row(order, r["priority"], sid, r["batch"], plan[sid], flags))
        md += [f"### {order}. {sid}", "", f"**Generator setting:** {r['batch']}", "", f"**Plan slot:** {slot_summary(plan[sid])}", "",
               "**Judge flags:**"] + [f"- *{f['type']}*: {f['reason']}" for f in flags] + [""]
        md += _render_record(recs[sid], corpus) + ["Decision: keep / regenerate / fix (record it in the CSV)", ""]

    with OUT_CSV.open("w", newline="", encoding="utf-8-sig") as f:   # utf-8-sig so Excel shows GBP signs and quotes correctly
        w = csv.DictWriter(f, fieldnames=CSV_COLUMNS)
        w.writeheader()
        w.writerows(csv_rows)
    OUT_MD.write_text("\n".join(md), encoding="utf-8")
    return counts


REGEN_0B = ROOT / "reports" / "regenerate_0b_ids.txt"
TRIAGE_JSONL = ROOT / "reports" / "answer_triage.jsonl"
PLAN_LEVEL_SUBTYPES = {"catalytic converter theft damage"}   # the plan puts it under Fire (clause 2.3 covers fire and theft)
SEED_DECISIONS = {   # Priyank approved these on 20 Nov (D46)
    "CLM_SCN_078": ("fix", "D46: ungrounded phrase deleted"),
    "CLM_SCN_013": ("fix", "D46: clause 2.1 approved-repairer sentence added to the evidence"),
    "CLM_SCN_058": ("keep", "D46: plan-level category (catalytic-converter theft under Fire, clause 2.3); noted in the dataset card"),
    "CLM_SCN_051": ("keep", "D46: planned sub-type differs, but the sub-type is not in the record and the record is consistent; noted in the dataset card"),
}


def decide(rows: list, triage: dict) -> tuple:
    """Apply the D46 rules to the review rows. triage: {scenario_id: current triage row}. Returns (rows, ids to regenerate)."""
    regen = []
    for r in rows:
        sid, p = r["scenario_id"], r["priority"]
        if p == "S":
            r["decision"], r["notes"] = SEED_DECISIONS[sid]
        elif p == "1":
            r["decision"], r["notes"] = "regenerate", "D46: flag on the escalation label"
        elif p == "2" and r["sub_type"] in PLAN_LEVEL_SUBTYPES:
            r["decision"], r["notes"] = "keep", "D46: plan-level category, as seed 058; regenerating would repeat it; noted in the dataset card"
        elif p == "2":
            r["decision"], r["notes"] = "regenerate", "D46: judged unrealistic"
        elif p == "3":
            r["decision"], r["notes"] = "regenerate", "D46: utilisation query restates memory"
        else:
            t = triage.get(sid)
            if t is None:
                raise ValueError(f"{sid}: no current answer-triage row; run answer_triage first")
            kinds = Counter(it["kind"] for it in t["items"])
            r["decision"] = t["decision"]
            r["notes"] = "D46 triage: " + ", ".join(f"{k} {kinds[k]}" for k in ("policy_fact", "procedural", "supported_by_full_clause") if kinds[k])
        if r["decision"] == "regenerate":
            regen.append(sid)
    return rows, regen


def record_decisions() -> None:
    with OUT_CSV.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    recs = {json.loads(l)["scenario_id"]: json.loads(l) for l in WORKING.read_text(encoding="utf-8").splitlines() if l.strip()}
    triage = {}
    for l in TRIAGE_JSONL.read_text(encoding="utf-8").splitlines():
        t = json.loads(l) if l.strip() else None
        if t and t["scenario_id"] in recs and is_current(t, recs[t["scenario_id"]]):
            triage[t["scenario_id"]] = t
    rows, regen = decide(rows, triage)
    with OUT_CSV.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=CSV_COLUMNS)
        w.writeheader()
        w.writerows(rows)
    REGEN_0B.write_text("\n".join(regen) + "\n", encoding="utf-8")
    print("decisions by priority: " + str(sorted(Counter((r["priority"], r["decision"]) for r in rows).items())))
    print(f"to regenerate: {len(regen)} -> {REGEN_0B.relative_to(ROOT)}")   # counts only (R2)


# ---- Round 2 (D47): what is still flagged after the one D46 regeneration round ----
OUT_CSV2 = ROOT / "reports" / "label_review_0B_round2.csv"
OUT_MD2 = ROOT / "reports" / "label_review_0B_round2.md"
TRAP_DECLINES = "self_service_trap_declines_actual_claim"
ROUND2_LABEL = {
    "S": "dev seed flagged by the judge calibration (D42) and not yet put to Priyank",
    "1C": "self-service condition trap judged to decline an actual claim (systematic: 8 of 9 such slots)",
    "1": "other flag on the escalation label",
    "2": "judged unrealistic",
    "3": "utilisation query restates memory",
    "P": "policy fact in the answer that the cited clauses do not state (answer triage)",
}
ROUND2_ORDER = ["S", "1C", "1", "2", "3", "P"]
ROUND2_SEEDS = {   # D42 calibration flags on hand-approved seeds that were left off the round-1 sheet
    "CLM_SCN_008": "Self-service trap (condition kind, extra GBP 150 excess for an own-choice repairer): the damage has happened, and the judge reads the extra excess as reducing what is paid, which R5 says must escalate.",
    "CLM_SCN_047": "Self-service trap (GBP 250 cap for a non-approved windscreen repairer): GBP 360 less the GBP 150 excess is GBP 210, under the cap, but the judge reads the non-approved excess itself as reducing what is paid, which R5 says must escalate.",
}
ROUND2_COLUMNS = ["review_order", "group", "group_label", "scenario_id", "claim_category", "sub_type", "persona", "requires_escalation",
                  "trigger_category", "target_team", "trap_theme", "memory_requirement", "knowledge_update", "round1_reason",
                  "flag_types", "judge_reasons", "triage", "decision", "notes"]


def is_self_service_cond_trap(slot: dict) -> bool:
    return bool(slot["trap_theme"]) and slot["requires_escalation"] != "True" and TRAP_KIND.get(slot["trap_theme"]) == "COND"


def round2_group(types: set, slot: dict, triage_row: dict | None) -> str | None:
    """Group of a regenerated record after round 1, or None when nothing is left to decide."""
    p = priority_of(types)
    if p == "1" and TRAP_DECLINES in types and is_self_service_cond_trap(slot):
        return "1C"
    if p == "2" and slot["sub_type"] in PLAN_LEVEL_SUBTYPES:
        return None                     # decided at round 1 (keep, plan-level category)
    if p in ("1", "2", "3"):
        return p
    if triage_row is not None and triage_row["decision"] == "regenerate":
        return "P"
    return None


def round2_rows(regen_ids: list, cur: dict, triage: dict, plan: dict) -> list:
    rows = []
    for sid in sorted(regen_ids):
        g = round2_group(flag_types(cur[sid]), plan[sid], triage.get(sid))
        if g is not None:
            rows.append({"scenario_id": sid, "group": g, "audit": cur[sid], "triage": triage.get(sid)})
    return sorted(rows, key=lambda r: (ROUND2_ORDER.index(r["group"]), r["scenario_id"]))


def _triage_text(t: dict | None) -> str:
    if not t:
        return ""
    return " | ".join(f"{it['kind']}: {it['why']}" for it in t["items"])


def write_round2(rows: list, recs: dict, seeds: dict, seed_audit: dict, plan: dict, corpus: dict, round1: dict) -> Counter:
    counts = Counter(r["group"] for r in rows)
    counts["S"] = len(ROUND2_SEEDS)
    md = ["# Checkpoint 0B, round 2: still flagged after one regeneration round", "",
          "For Priyank. These are the records regenerated under the D46 rules that the judge still flags, plus two dev seeds "
          "that should have been on the round-1 sheet. Record each decision in the `decision` column of "
          "`reports/label_review_0B_round2.csv` (same order as this file): keep, regenerate, or fix (a hand edit, logged).", "",
          "| Group | What | Records |", "| --- | --- | --- |"]
    md += [f"| {g} | {ROUND2_LABEL[g]} | {counts[g]} |" for g in ROUND2_ORDER]
    md += ["", "Group 1C and the two seeds share one question: when a loss has already happened and a condition, excess or cap "
               "applies, is the case self-service (as the plan's trap design and the hand-written seeds assume) or R5 "
               "POLICY_EXCLUSION (as the rule text and the judge read it)? The generator instruction for self-service traps of "
               "the condition kind does not carry the R5 limit that the exclusion kind has.", ""]
    csv_rows, order = [], 0

    def slot_cols(slot):
        return {k: slot.get(k, "") for k in ("claim_category", "sub_type", "persona", "requires_escalation", "trigger_category",
                                             "target_team", "trap_theme", "memory_requirement", "knowledge_update")}

    md += ["---", "", f"## Group S: {ROUND2_LABEL['S']}", ""]
    for sid, issue in ROUND2_SEEDS.items():
        order += 1
        flags = seed_audit.get(sid, {}).get("flags", [])
        csv_rows.append({"review_order": order, "group": "S", "group_label": ROUND2_LABEL["S"], "scenario_id": sid, **slot_cols(plan[sid]),
                         "round1_reason": issue, "flag_types": "; ".join(sorted({f["type"] for f in flags})),
                         "judge_reasons": " | ".join(f"{f['type']}: {f['reason']}" for f in flags), "triage": "", "decision": "", "notes": ""})
        md += [f"### {order}. {sid} (dev seed)", "", f"**Open issue:** {issue}", "", f"**Plan slot:** {slot_summary(plan[sid])}", "",
               "**Judge calibration flags:**"] + ([f"- *{f['type']}*: {f['reason']}" for f in flags] or ["- none"]) + [""]
        md += _render_record(seeds[sid], corpus) + ["Decision: keep / fix (record it in the CSV)", ""]

    last = None
    for r in rows:
        if r["group"] != last:
            last = r["group"]
            md += ["---", "", f"## Group {last}: {ROUND2_LABEL[last]}", ""]
        order += 1
        sid, flags = r["scenario_id"], r["audit"]["flags"]
        csv_rows.append({"review_order": order, "group": r["group"], "group_label": ROUND2_LABEL[r["group"]], "scenario_id": sid,
                         **slot_cols(plan[sid]), "round1_reason": round1.get(sid, ""),
                         "flag_types": "; ".join(sorted({f["type"] for f in flags})),
                         "judge_reasons": " | ".join(f"{f['type']}: {f['reason']}" for f in flags),
                         "triage": _triage_text(r["triage"]), "decision": "", "notes": ""})
        md += [f"### {order}. {sid}", "", f"**Regenerated at round 1 because:** {round1.get(sid, '')}", "",
               f"**Plan slot:** {slot_summary(plan[sid])}", "", "**Judge flags now:**"] + [f"- *{f['type']}*: {f['reason']}" for f in flags]
        if r["triage"]:
            md += ["", "**Answer triage:**"] + [f"- {it['kind']}: {it['why']}" for it in r["triage"]["items"]]
        md += [""] + _render_record(recs[sid], corpus) + ["Decision: keep / regenerate / fix (record it in the CSV)", ""]

    with OUT_CSV2.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=ROUND2_COLUMNS)
        w.writeheader()
        w.writerows(csv_rows)
    OUT_MD2.write_text("\n".join(md), encoding="utf-8")
    return counts


def build_round2() -> None:
    plan, dev = load_plan(), dev_ids()
    all_recs = {json.loads(l)["scenario_id"]: json.loads(l) for l in WORKING.read_text(encoding="utf-8").splitlines() if l.strip()}
    recs = {s: r for s, r in all_recs.items() if s not in dev}
    cur = current_audit(recs, [json.loads(l) for l in AUDIT_JSONL.read_text(encoding="utf-8").splitlines() if l.strip()])
    triage = {}
    for l in TRIAGE_JSONL.read_text(encoding="utf-8").splitlines():
        t = json.loads(l) if l.strip() else None
        if t and t["scenario_id"] in recs and is_current(t, recs[t["scenario_id"]]):
            triage[t["scenario_id"]] = t
    regen = REGEN_0B.read_text(encoding="utf-8").split()
    with OUT_CSV.open(encoding="utf-8-sig", newline="") as f:
        round1 = {r["scenario_id"]: r["notes"] for r in csv.DictReader(f)}
    seeds = {r["scenario_id"]: r for r in json.loads(SEEDS_FILE.read_text(encoding="utf-8"))}
    seed_audit = {json.loads(l)["scenario_id"]: json.loads(l) for l in SEED_JSONL.read_text(encoding="utf-8").splitlines() if l.strip()}
    rows = round2_rows(regen, cur, triage, plan)
    counts = write_round2(rows, recs, seeds, seed_audit, plan, load_corpus(), round1)
    print("round 2 items by group: " + ", ".join(f"{g}={counts[g]}" for g in ROUND2_ORDER))
    print(f"of {len(regen)} regenerated records, {len(regen) - len(rows)} need no further decision")
    print(f"for Priyank: {OUT_CSV2.relative_to(ROOT)} and {OUT_MD2.relative_to(ROOT)}")   # counts only (R2)


# ---- Round 3 (D48): every generated record under the clarified R5, after the answer-only repair ----
OUT_CSV3 = ROOT / "reports" / "label_review_0B_round3.csv"
OUT_MD3 = ROOT / "reports" / "label_review_0B_round3.md"
REPAIR_LOG = ROOT / "reports" / "answer_repair_log.jsonl"
ROUND3_LABEL = {
    "1": "flag on the escalation label",
    "C": "escalation-label flag before the R5 clarification and none now: spot check that the judge applied D48 correctly",
    "2": "judged unrealistic",
    "3": "utilisation query restates memory",
    "P": "policy fact in the answer still not stated by the cited clauses after one answer-only repair",
}
ROUND3_ORDER = ["1", "C", "2", "3", "P"]
ROUND3_COLUMNS = ["review_order", "group", "group_label", "scenario_id", "claim_category", "sub_type", "persona", "requires_escalation",
                  "trigger_category", "target_team", "trap_theme", "memory_requirement", "knowledge_update", "history",
                  "flag_types", "judge_reasons", "triage", "decision", "notes"]


def round3_group(types: set, slot: dict, triage_row: dict | None, cleared: bool = False) -> str | None:
    """cleared: the record had an escalation-label flag under the rules before D48."""
    t = set(types)
    if slot["sub_type"] in PLAN_LEVEL_SUBTYPES:
        t.discard("unrealistic")          # decided at round 1: keep (plan-level category, as seed 058)
    p = priority_of(t)
    if p == "1":
        return p
    if cleared:
        return "C"
    if p in ("2", "3"):
        return p
    if triage_row is not None and triage_row["decision"] == "regenerate":
        return "P"
    return None


def history_of(sid: str, regen1: set, repaired: set) -> str:
    parts = (["regenerated once (D46)"] if sid in regen1 else []) + (["answer repaired once (D48)"] if sid in repaired else [])
    return "; ".join(parts) or "as generated"


def build_round3() -> None:
    from claimcheck.dataset.label_audit import audit_version
    plan, dev, ver = load_plan(), dev_ids(), audit_version()
    all_recs = {json.loads(l)["scenario_id"]: json.loads(l) for l in WORKING.read_text(encoding="utf-8").splitlines() if l.strip()}
    recs = {s: r for s, r in all_recs.items() if s not in dev}
    audit_rows = [json.loads(l) for l in AUDIT_JSONL.read_text(encoding="utf-8").splitlines() if l.strip()]
    cur = {r["scenario_id"]: r for r in audit_rows if r["scenario_id"] in recs and is_current(r, recs[r["scenario_id"]], ver)}
    if len(cur) != len(recs):
        raise SystemExit(f"{len(recs) - len(cur)} generated records have no label-audit row under the current rules; run label_audit")
    triage = {}
    for l in TRIAGE_JSONL.read_text(encoding="utf-8").splitlines():
        t = json.loads(l) if l.strip() else None
        if t and t["scenario_id"] in recs and is_current(t, recs[t["scenario_id"]], ver):
            triage[t["scenario_id"]] = t
    missing = [s for s, a in cur.items() if any(f["type"] == ANSWER for f in a["flags"]) and s not in triage]
    if missing:
        raise SystemExit(f"{len(missing)} records with answer flags have no current triage row; run answer_triage")
    regen1 = set(REGEN_0B.read_text(encoding="utf-8").split())
    repaired = {json.loads(l)["scenario_id"] for l in REPAIR_LOG.read_text(encoding="utf-8").splitlines()
                if l.strip() and json.loads(l).get("ok")} if REPAIR_LOG.exists() else set()
    before = {}                           # the last audit row from before D48 (no audit_version), per record
    for r in audit_rows:
        if r["scenario_id"] in recs and "audit_version" not in r:
            before[r["scenario_id"]] = r
    rows = []
    for sid in sorted(recs):
        old_esc = [f for f in before.get(sid, {}).get("flags", []) if f["type"] in ESC_TYPES]
        g = round3_group(flag_types(cur[sid]), plan[sid], triage.get(sid), cleared=bool(old_esc))
        if g is not None:
            rows.append({"scenario_id": sid, "group": g, "audit": cur[sid], "triage": triage.get(sid), "old_esc": old_esc})
    rows.sort(key=lambda r: (ROUND3_ORDER.index(r["group"]), r["scenario_id"]))
    counts = Counter(r["group"] for r in rows)
    corpus = load_corpus()
    md = ["# Checkpoint 0B, round 3: what is left under the clarified R5 (D48)", "",
          "For Priyank. Every generated record was audited again under the clarified R5, and the answers with a policy fact "
          "were rewritten once (answer only; scenario, labels and evidence unchanged). Groups 1-3 are for your decision record by "
          "record, as agreed (keep, regenerate, or fix by hand, logged). Group C lists records whose escalation-label flag went "
          "away under the clarified R5; the default is keep, but please spot-check that the judge did not stretch the "
          "clarification to a real exclusion, cap or unmet condition. Group P lists answers that still state a policy fact the "
          "cited clauses do not; the agreed default is to keep them and list them in the dataset card as a known limitation, "
          "unless you mark one for a hand fix. Record decisions in `reports/label_review_0B_round3.csv` (same order).", "",
          "| Group | What | Records |", "| --- | --- | --- |"]
    md += [f"| {g} | {ROUND3_LABEL[g]} | {counts[g]} |" for g in ROUND3_ORDER]
    md += [""]
    csv_rows, last = [], None
    for order, r in enumerate(rows, 1):
        sid, flags, slot = r["scenario_id"], r["audit"]["flags"], plan[r["scenario_id"]]
        if r["group"] != last:
            last = r["group"]
            md += ["---", "", f"## Group {last}: {ROUND3_LABEL[last]}", ""]
        hist = history_of(sid, regen1, repaired)
        csv_rows.append({"review_order": order, "group": r["group"], "group_label": ROUND3_LABEL[r["group"]], "scenario_id": sid,
                         **{k: slot.get(k, "") for k in ("claim_category", "sub_type", "persona", "requires_escalation", "trigger_category",
                                                         "target_team", "trap_theme", "memory_requirement", "knowledge_update")},
                         "history": hist, "flag_types": "; ".join(sorted({f["type"] for f in flags})),
                         "judge_reasons": " | ".join(f"{f['type']}: {f['reason']}" for f in flags),
                         "triage": _triage_text(r["triage"]), "decision": "keep" if r["group"] in ("C", "P") else "", "notes": ""})
        md += [f"### {order}. {sid}", "", f"**History:** {hist}", "", f"**Plan slot:** {slot_summary(slot)}", "",
               "**Judge flags:**"] + ([f"- *{f['type']}*: {f['reason']}" for f in flags] or ["- none"])
        if r["group"] == "C":
            md += ["", "**Escalation-label flags before D48:**"] + [f"- *{f['type']}*: {f['reason']}" for f in r["old_esc"]]
        if r["triage"]:
            md += ["", "**Answer triage:**"] + [f"- {it['kind']}: {it['why']}" for it in r["triage"]["items"]]
        md += [""] + _render_record(recs[sid], corpus) + ["Decision: keep / regenerate / fix (record it in the CSV)", ""]
    with OUT_CSV3.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=ROUND3_COLUMNS)
        w.writeheader()
        w.writerows(csv_rows)
    OUT_MD3.write_text("\n".join(md), encoding="utf-8")
    print("round 3 items by group: " + ", ".join(f"{g}={counts[g]}" for g in ROUND3_ORDER))
    print(f"of {len(recs)} generated records, {len(recs) - len(rows)} need no further decision")
    print(f"for Priyank: {OUT_CSV3.relative_to(ROOT)} and {OUT_MD3.relative_to(ROOT)}")   # counts only (R2)


def main() -> None:
    import sys
    if "--decide" in sys.argv:
        return record_decisions()
    if "--round2" in sys.argv:
        return build_round2()
    if "--round3" in sys.argv:
        return build_round3()
    plan, dev = load_plan(), dev_ids()
    all_recs = {json.loads(l)["scenario_id"]: json.loads(l) for l in WORKING.read_text(encoding="utf-8").splitlines() if l.strip()}
    recs = {s: r for s, r in all_recs.items() if s not in dev}
    audit_rows = [json.loads(l) for l in AUDIT_JSONL.read_text(encoding="utf-8").splitlines() if l.strip()]
    regen = set(REGEN_IDS.read_text(encoding="utf-8").split())
    seeds = {r["scenario_id"]: r for r in json.loads(SEEDS_FILE.read_text(encoding="utf-8"))}
    seed_audit = {json.loads(l)["scenario_id"]: json.loads(l) for l in SEED_JSONL.read_text(encoding="utf-8").splitlines() if l.strip()}
    rows = build_rows(recs, audit_rows, plan, regen)
    counts = write_outputs(rows, recs, seeds, seed_audit, plan, load_corpus())
    print("review items by priority: " + ", ".join(f"{p}={counts[p]}" for p in sorted(PRIORITY_LABEL, key=lambda p: (p != "S", p))))
    print(f"total {sum(counts.values())} ({len(rows)} flagged generated records + {len(SEED_ITEMS)} seed items)")
    print(f"for Priyank: {OUT_CSV.relative_to(ROOT)} and {OUT_MD.relative_to(ROOT)}")   # counts only (R2)


if __name__ == "__main__":
    main()
