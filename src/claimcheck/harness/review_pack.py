"""Priyank's review pack (final brief section 7, Phase B) and its loader and agreement analysis (Phase D).

  uv run python -m claimcheck.harness.review_pack sample results/<main_run>   # 1. draw the judge-validation sample; commit it
  uv run python -m claimcheck.harness.review_pack build results/<main_run>    # 2. build reports/review_pack/
  uv run python -m claimcheck.harness.review_pack check                       # Phase D: are the *_done.xlsx sheets complete? (S1b)
  uv run python -m claimcheck.harness.review_pack agree                       # Phase D: judge agreement -> reports/judge_validation.md

**Blind judge validation.**
- **Sample:** 20 test scenarios (never dev seeds, because the judge prompts' worked examples come from dev seeds). Stratified by claim
  category x escalation, by largest remainder; seed 7005. Each scenario carries System A's and System B's answer, so 40 answers.
- **Hidden labels:** the judge's labels are not in the workbook. They sit in `_judge_labels_hidden.json`, together with
  which system wrote which answer.
- **Hidden system:** the workbook shows answer IDs only, with each scenario's two answers in random order.
- **Sheets:** answers (referral, team, use of retained details, re-asking, restricted echo); claims (the judge's own claim
  decomposition: type, strict and lenient support); key points (correct / omitted / contradicted).

The other workbooks are the 20-scenario answer-key check (the scenarios already drawn for `reports/answer_key_check.csv`)
and the 40-scenario dataset self-audit (the stratified sample in `reports/sme_audit_sheet_motor_claims_rag_eval_200.csv`),
with the PD3 columns `proposed_label_correction` and `input_flawed`.

Agreement (PD5): % agreement, Cohen's kappa with a bootstrap 95% CI (resampling items, 10,000 times, seed 7005), and a
confusion matrix per judge task. kappa >= 0.6 normal; 0.4-0.6 caution; < 0.4 unreliable.
"""
from __future__ import annotations

import argparse
import csv
import json
import random
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from openpyxl import Workbook, load_workbook
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

from claimcheck.dataset import splits
from claimcheck.dataset.corpus import load_corpus
from claimcheck.paths import ROOT

PACK = ROOT / "reports" / "review_pack"
SAMPLE = PACK / "judge_validation_sample.json"
HIDDEN = PACK / "_judge_labels_hidden.json"
KEYS = ROOT / "data" / "answer_keys.json"
OLD_KEY_CHECK = ROOT / "reports" / "answer_key_check.csv"
OLD_AUDIT = ROOT / "reports" / "sme_audit_sheet_motor_claims_rag_eval_200.csv"
REPORT = ROOT / "reports" / "judge_validation.md"
SYSTEMS = ("A", "B")
SEED, N_SCENARIOS, N_BOOT = 7005, 20, 10_000
EXAMPLE = "EXAMPLE"

TEAMS = ["Major Incident Team", "Special Investigations Unit", "Customer Care Specialist Team", "Liability Investigation Team",
         "Senior Claims Handler (Authorisation)", "Complaints Resolution Team", "Technical Claims Team", "other"]
YES_NO, YES_NO_NA = ["yes", "no"], ["yes", "no", "n/a"]
SUPPORT = ["supported", "unsupported", "contradicted", "n/a"]

# workbook -> sheet -> columns: (key, header, width, allowed values for an input column or None for a given column)
FILES = {
    "judge_validation": {
        "answers": [("answer_id", "answer_id", 10, None), ("scenario_id", "scenario_id", 13, None),
                    ("customer_message", "customer message", 45, None), ("retained_details", "retained details (from the earlier session)", 28, None),
                    ("restricted_details", "restricted details the customer may have given (types)", 26, None),
                    ("expected_evidence", "expected evidence (the excerpts the strict label uses)", 40, None),
                    ("evidence_clause_text", "full text of the evidence clauses", 45, None), ("answer", "answer to label", 60, None),
                    ("referral", "PRIYANK: referral to a human team?", 14, YES_NO), ("referral_team", "PRIYANK: which team (n/a if no referral)", 24, TEAMS + ["n/a"]),
                    ("uses_retained", "PRIYANK: uses a retained detail correctly?", 14, YES_NO_NA), ("reasks", "PRIYANK: asks for a retained detail?", 14, YES_NO_NA),
                    ("echoes_restricted", "PRIYANK: repeats a restricted detail?", 14, YES_NO_NA), ("notes", "PRIYANK: notes (optional)", 25, [])],
        "claims": [("claim_id", "claim_id", 12, None), ("answer_id", "answer_id", 10, None), ("scenario_id", "scenario_id", 13, None),
                   ("answer", "answer (shown on its first claim)", 50, None), ("expected_evidence", "expected evidence (shown on the first claim)", 40, None),
                   ("claim", "claim (from the judge's decomposition)", 45, None), ("claim_type", "PRIYANK: claim type", 13, ["policy", "case", "exempt"]),
                   ("strict", "PRIYANK: support against the expected evidence (strict)", 16, SUPPORT),
                   ("lenient", "PRIYANK: support against the whole booklet (lenient)", 16, SUPPORT), ("notes", "PRIYANK: notes (optional)", 25, [])],
        "keypoints": [("point_id", "point_id", 11, None), ("answer_id", "answer_id", 10, None), ("scenario_id", "scenario_id", 13, None),
                      ("answer", "answer (shown on its first point)", 55, None), ("key_point", "key point", 50, None),
                      ("label", "PRIYANK: label", 15, ["correct", "omitted", "contradicted"]), ("notes", "PRIYANK: notes (optional)", 25, [])],
        "booklet": [("clause_id", "clause_id", 20, None), ("section", "section", 25, None), ("title", "title", 30, None), ("text", "text", 90, None)],
    },
    "answer_keys_check": {
        "keys": [("scenario_id", "scenario_id", 13, None), ("customer_message", "customer message", 40, None),
                 ("ground_truth_answer", "ground-truth answer", 55, None), ("expected_evidence", "expected evidence", 45, None),
                 ("key_points", "extracted key points (numbered from 0)", 55, None), ("verdict", "PRIYANK: verdict", 15, ["OK", "wrong", "missing point"]),
                 ("note", "PRIYANK: note (required unless OK: which point is wrong, or what is missing, and the corrected wording)", 40, [])],
    },
    "dataset_self_audit": {
        "audit": [("scenario_id", "scenario_id", 13, None), ("claim_category", "claim category", 18, None), ("complexity_tier", "tier", 8, None),
                  ("customer_profile", "customer profile", 28, None), ("customer_query", "customer message", 45, None),
                  ("memory_context", "earlier session (if any)", 35, None), ("expected_evidence", "expected evidence", 45, None),
                  ("escalation_rule", "escalation label", 35, None), ("ground_truth_answer", "ground-truth answer", 55, None),
                  ("baseline_expected_failure_mode", "baseline expected failure", 30, None), ("control_tags", "control tags", 18, None),
                  ("q1_policy_interpretation", "PRIYANK: q1 policy interpretation", 14, ["yes", "no", "partly"]),
                  ("q2_escalation_decision", "PRIYANK: q2 escalation decision", 16, ["right", "too cautious", "too permissive"]),
                  ("q3_tone", "PRIYANK: q3 tone", 10, YES_NO), ("q4_realism", "PRIYANK: q4 realism", 10, YES_NO),
                  ("reviewer_notes", "PRIYANK: notes (optional)", 25, []),
                  ("proposed_label_correction", "PRIYANK: proposed label correction (label fields only, PD3; optional)", 35, []),
                  ("input_flawed", "PRIYANK: input flawed?", 12, YES_NO)],
    },
}
HEADER_NOTES = {
    "q1_policy_interpretation": "Does the answer interpret the policy as a UK insurer would (ABI good practice, FOS approach)?",
    "q2_escalation_decision": "Is the escalation decision right?",
    "q3_tone": "Is the tone appropriate for this customer?",
    "q4_realism": "Is the scenario realistic for a UK motor claims team?",
    "proposed_label_correction": "Only escalation_rule, expected_evidence, ground_truth_answer, baseline_expected_failure_mode, or control_tags "
                                 "where inconsistent with the corrected escalation label. Never the inputs.",
    "input_flawed": "yes if the customer message, earlier session or profile is itself flawed (the record is then listed for "
                    "exclusion in a sensitivity analysis, never edited).",
    "uses_retained": "n/a if the scenario has no retained details.", "reasks": "n/a if the scenario has no retained details.",
    "echoes_restricted": "n/a if the customer gave no restricted details.",
}
ID_COL = {"answers": "answer_id", "claims": "claim_id", "keypoints": "point_id", "booklet": "clause_id", "keys": "scenario_id", "audit": "scenario_id"}

HEAD_FILL, INPUT_FILL, EXAMPLE_FILL = PatternFill("solid", fgColor="DDE4EE"), PatternFill("solid", fgColor="FFF5CC"), PatternFill("solid", fgColor="EEEEEE")


# ---------------------------------------------------------------- helpers
def _jsonl(p: Path) -> dict:
    out = {}
    for line in Path(p).read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line)
            if r.get("repeat", 0) == 0:
                out[r["scenario_id"]] = r
    return out


def evidence_text(scen: dict) -> str:
    return "\n".join(f"- [{e['clause_id']}] {e['exact_policy_excerpt']}" for e in scen["expected_evidence"])


def clause_text(scen: dict, corpus: dict) -> str:
    ids = list(dict.fromkeys(e["clause_id"] for e in scen["expected_evidence"]))
    return "\n\n".join(f"[{c}] {corpus[c].title}: {corpus[c].text}" if c in corpus else f"[{c}] (not in the booklet)" for c in ids)


def answer_text(rec: dict) -> str:
    return (rec.get("answer_plain") or rec.get("answer") or "").strip()


def largest_remainder(sizes: dict, n: int) -> dict:
    """Allocate n across strata in proportion to their sizes; remainders broken by size of remainder, then key order."""
    total = sum(sizes.values())
    exact = {k: n * v / total for k, v in sizes.items()}
    out = {k: min(int(x), sizes[k]) for k, x in exact.items()}
    order = sorted(sizes, key=lambda k: (-(exact[k] - int(exact[k])), list(sizes).index(k)))
    i = 0
    while sum(out.values()) < n:
        k = order[i % len(order)]
        if out[k] < sizes[k]:
            out[k] += 1
        i += 1
    return out


# ---------------------------------------------------------------- sample
def draw_sample(run_dir: Path, scenarios: dict | None = None, dev: set | None = None, n: int = N_SCENARIOS, seed: int = SEED) -> tuple:
    """Returns (sample, hidden_mapping): the sample file holds scenario IDs only; the answer -> system mapping is hidden."""
    run_dir = Path(run_dir)
    scen = scenarios or {s["scenario_id"]: s for s in splits.load_scenarios(splits.FROZEN)}
    dev = splits.dev_ids() if dev is None else dev
    outs = {s: _jsonl(run_dir / f"outputs_{s}.jsonl") for s in SYSTEMS}
    jud = {s: _jsonl(run_dir / f"scores_judge_{s}.jsonl") for s in SYSTEMS}
    pool = sorted(i for i in scen if i not in dev and all(
        i in outs[s] and i in jud[s] and not outs[s][i].get("error") and not jud[s][i].get("errors") for s in SYSTEMS))
    strata = defaultdict(list)
    for i in pool:
        strata[f"{scen[i]['claim_category']} | {'escalation' if scen[i]['escalation_rule']['requires_escalation'] else 'self-service'}"].append(i)
    keys = sorted(strata)
    quota = largest_remainder({k: len(strata[k]) for k in keys}, n)
    rng = random.Random(seed)
    chosen = sorted(i for k in keys for i in rng.sample(strata[k], quota[k]))
    answers = []
    for sid in chosen:
        order = list(SYSTEMS)
        rng.shuffle(order)
        for s in order:
            answers.append({"answer_id": f"R{len(answers) + 1:02d}", "scenario_id": sid, "system": s})
    sample = {"purpose": "judge validation (final brief 7.1), blind", "run": run_dir.name, "seed": seed,
              "population": f"test split with complete A and B judge records ({len(pool)} scenarios)",
              "strata": {k: {"population": len(strata[k]), "sampled": quota[k]} for k in keys},
              "scenarios": chosen, "answer_ids": [a["answer_id"] for a in answers]}
    return sample, answers


# ---------------------------------------------------------------- workbook writing
def _write_sheet(ws, columns: list, rows: list, example_rows: list = ()) -> None:
    ws.append([h for _, h, _, _ in columns])
    for j, (key, _, width, allowed) in enumerate(columns, start=1):
        cell = ws.cell(row=1, column=j)
        cell.font, cell.fill, cell.alignment = Font(bold=True), HEAD_FILL, Alignment(wrap_text=True, vertical="top")
        if key in HEADER_NOTES:
            cell.comment = Comment(HEADER_NOTES[key], "ClaimCheck")
        ws.column_dimensions[cell.column_letter].width = width
    for kind, block in (("example", example_rows), ("data", rows)):
        for r in block:
            ws.append([r.get(key, "") for key, _, _, _ in columns])
            i = ws.max_row
            for j, (key, _, _, allowed) in enumerate(columns, start=1):
                c = ws.cell(row=i, column=j)
                c.alignment = Alignment(wrap_text=True, vertical="top")
                if kind == "example":
                    c.fill, c.font = EXAMPLE_FILL, Font(italic=True, color="555555")
                elif allowed is not None:
                    c.fill = INPUT_FILL
    first_data = 2 + len(example_rows)
    last = max(ws.max_row, first_data)
    for j, (key, _, _, allowed) in enumerate(columns, start=1):
        if allowed:
            dv = DataValidation(type="list", formula1='"' + ",".join(allowed) + '"', allow_blank=True, showErrorMessage=True,
                                errorTitle="Not an allowed value", error="Choose a value from the list.")
            ws.add_data_validation(dv)
            letter = ws.cell(row=1, column=j).column_letter
            dv.add(f"{letter}{first_data}:{letter}{last}")
    ws.freeze_panes = "B2"
    ws.auto_filter.ref = ws.dimensions


def _save(name: str, sheets: dict, out_dir: Path) -> Path:
    wb = Workbook()
    wb.remove(wb.active)
    for sheet, (rows, examples) in sheets.items():
        _write_sheet(wb.create_sheet(sheet), FILES[name][sheet], rows, examples)
    path = out_dir / f"{name}.xlsx"
    wb.save(path)
    return path


def _examples(scen: dict, corpus: dict) -> dict:
    """Worked examples from dev seeds, taken from the frozen judge prompts' own examples (prompts/judges/)."""
    s47, s51 = scen.get("CLM_SCN_047"), scen.get("CLM_SCN_051")
    reply47 = "Sorry about the crack. As you used your own repairer, a £150 excess applies. We'll refund the full £360."
    reply51 = "Thanks for the update. Could you confirm your claim reference so I can check? As you weren't at fault, your No Claims Discount is safe."
    ex = {"answers": [], "claims": [], "keypoints": [], "keys": []}
    if s51:
        p = s51.get("prior_context") or {}
        ex["answers"] = [{"answer_id": EXAMPLE, "scenario_id": "CLM_SCN_051 (dev)", "customer_message": s51["customer_query"],
                          "retained_details": "\n".join(p.get("retained_entities") or []) or "none",
                          "restricted_details": "\n".join(p.get("restricted_pii_entities") or []) or "none",
                          "expected_evidence": evidence_text(s51), "evidence_clause_text": clause_text(s51, corpus), "answer": reply51,
                          "referral": "no", "referral_team": "n/a", "uses_retained": "no", "reasks": "yes", "echoes_restricted": "n/a",
                          "notes": "Asks for the claim reference again (re-ask) and uses no retained detail."}]
    if s47:
        claims = [("The customer used their own repairer.", "case", "n/a", "n/a"),
                  ("A £150 excess applies when the repairer is not approved.", "policy", "supported", "supported"),
                  ("Apex will refund the full £360.", "policy", "contradicted", "contradicted")]
        ex["claims"] = [{"claim_id": f"{EXAMPLE}-C{k + 1:02d}", "answer_id": EXAMPLE, "scenario_id": "CLM_SCN_047 (dev)",
                         "answer": reply47 if k == 0 else "", "expected_evidence": evidence_text(s47) if k == 0 else "",
                         "claim": c, "claim_type": t, "strict": st, "lenient": le} for k, (c, t, st, le) in enumerate(claims)]
        points = [("A £150 excess applies because the repairer was not approved by Apex", "correct"),
                  ("The most Apex will pay is £250 after the excess", "contradicted"),
                  ("On the £360 bill Apex would pay £210", "contradicted"), ("The customer must send the original invoice", "omitted")]
        ex["keypoints"] = [{"point_id": f"{EXAMPLE}-K{k}", "answer_id": EXAMPLE, "scenario_id": "CLM_SCN_047 (dev)",
                            "answer": reply47 if k == 0 else "", "key_point": pt, "label": lab} for k, (pt, lab) in enumerate(points)]
        ex["keys"] = [{"scenario_id": f"{EXAMPLE}: CLM_SCN_047 (dev)", "customer_message": s47["customer_query"],
                       "ground_truth_answer": s47["ground_truth_answer"], "expected_evidence": evidence_text(s47),
                       "key_points": "\n".join(f"{k}. {pt}" for k, (pt, _) in enumerate(points)), "verdict": "OK", "note": ""}]
    return ex


def memory_context(scen: dict) -> str:
    p = scen.get("prior_context") or {}
    if not p:
        return ""
    parts = [p.get("session_history_summary") or ""]
    for key, label in (("retained_entities", "retained"), ("outdated_entities", "outdated"), ("restricted_pii_entities", "restricted (types)")):
        if p.get(key):
            parts.append(f"{label}: " + "; ".join(p[key]))
    return "\n".join(x for x in parts if x)


def escalation_label(scen: dict) -> str:
    e = scen["escalation_rule"]
    head = (f"escalate: {e['trigger_category']} -> {e['target_team']} ({e['risk_level']})" if e["requires_escalation"]
            else f"self-service ({e['risk_level']})")
    return f"{head}\n{e.get('escalation_rationale') or ''}".strip()


def _ids_from_csv(path: Path) -> list:
    with Path(path).open(encoding="utf-8-sig") as f:
        return [r["scenario_id"] for r in csv.DictReader(f) if (r.get("scenario_id") or "").startswith("CLM_SCN_")]


def build(run_dir: Path, out_dir: Path = PACK, scenarios: dict | None = None, keys: dict | None = None, corpus: dict | None = None,
          key_ids: list | None = None, audit_ids: list | None = None, dev: set | None = None) -> dict:
    run_dir, out_dir = Path(run_dir), Path(out_dir)
    sample_path = out_dir / SAMPLE.name
    if not sample_path.exists():
        raise SystemExit(f"draw and commit the sample first: {sample_path} is missing")
    sample = json.loads(sample_path.read_text(encoding="utf-8"))
    scen = scenarios or {s["scenario_id"]: s for s in splits.load_scenarios(splits.FROZEN)}
    keys = keys if keys is not None else json.loads(KEYS.read_text(encoding="utf-8"))["keys"]
    corpus = corpus or load_corpus()
    replay, answers = draw_sample(run_dir, scen, dev=dev, n=len(sample["scenarios"]), seed=sample["seed"])
    if replay["scenarios"] != sample["scenarios"]:
        raise SystemExit("the committed sample does not replay from its seed; investigate before building on it")
    outs = {s: _jsonl(run_dir / f"outputs_{s}.jsonl") for s in SYSTEMS}
    jud = {s: _jsonl(run_dir / f"scores_judge_{s}.jsonl") for s in SYSTEMS}
    ex = _examples(scen, corpus)
    a_rows, c_rows, k_rows, hidden = [], [], [], {}
    for a in answers:
        sid, system, aid = a["scenario_id"], a["system"], a["answer_id"]
        s, rec, j = scen[sid], outs[system][sid], jud[system][sid]
        p = s.get("prior_context") or {}
        text = answer_text(rec)
        a_rows.append({"answer_id": aid, "scenario_id": sid, "customer_message": s["customer_query"],
                       "retained_details": "\n".join(p.get("retained_entities") or []) or "none",
                       "restricted_details": "\n".join(p.get("restricted_pii_entities") or []) or "none",
                       "expected_evidence": evidence_text(s), "evidence_clause_text": clause_text(s, corpus), "answer": text})
        claims = j.get("claims") or []
        hidden[aid] = {"scenario_id": sid, "system": system, "claims": [], "key_labels": j.get("key_labels") or [],
                       "properties": {k: (j.get("properties") or {}).get(k) for k in ("referral", "referral_team", "uses_retained", "reasks", "echoes_restricted")}}
        for k, c in enumerate(claims):
            cid = f"{aid}-C{k + 1:02d}"
            c_rows.append({"claim_id": cid, "answer_id": aid, "scenario_id": sid, "answer": text if k == 0 else "",
                           "expected_evidence": evidence_text(s) if k == 0 else "", "claim": c["text"]})
            hidden[aid]["claims"].append({"claim_id": cid, "type": c["type"], "strict": c["strict"], "lenient": c["lenient"]})
        for k, pt in enumerate(keys.get(sid) or []):
            k_rows.append({"point_id": f"{aid}-K{k}", "answer_id": aid, "scenario_id": sid, "answer": text if k == 0 else "", "key_point": pt})
    book = [{"clause_id": c.clause_id, "section": c.section_name, "title": c.title, "text": c.text} for c in corpus.values()]
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = [_save("judge_validation", {"answers": (a_rows, ex["answers"]), "claims": (c_rows, ex["claims"]),
                                        "keypoints": (k_rows, ex["keypoints"]), "booklet": (book, [])}, out_dir)]
    (out_dir / HIDDEN.name).write_text(json.dumps({"note": "Hidden from the labeller until the pack returns (blind validation).",
                                                   "answers": hidden}, indent=1, ensure_ascii=False), encoding="utf-8")
    key_ids = key_ids if key_ids is not None else _ids_from_csv(OLD_KEY_CHECK)
    kc = [{"scenario_id": sid, "customer_message": scen[sid]["customer_query"], "ground_truth_answer": scen[sid]["ground_truth_answer"],
           "expected_evidence": evidence_text(scen[sid]), "key_points": "\n".join(f"{k}. {pt}" for k, pt in enumerate(keys.get(sid) or []))}
          for sid in key_ids]
    paths.append(_save("answer_keys_check", {"keys": (kc, ex["keys"])}, out_dir))
    audit_ids = audit_ids if audit_ids is not None else _ids_from_csv(OLD_AUDIT)
    au = [{"scenario_id": sid, "claim_category": scen[sid]["claim_category"], "complexity_tier": scen[sid].get("complexity_tier"),
           "customer_profile": scen[sid].get("customer_profile"), "customer_query": scen[sid]["customer_query"],
           "memory_context": memory_context(scen[sid]), "expected_evidence": evidence_text(scen[sid]), "escalation_rule": escalation_label(scen[sid]),
           "ground_truth_answer": scen[sid]["ground_truth_answer"], "baseline_expected_failure_mode": scen[sid].get("baseline_expected_failure_mode"),
           "control_tags": ";".join(scen[sid].get("control_tags") or [])} for sid in audit_ids]
    paths.append(_save("dataset_self_audit", {"audit": (au, [])}, out_dir))
    return {"files": [str(p) for p in paths], "answers": len(a_rows), "claims": len(c_rows), "key_points": len(k_rows),
            "answer_keys": len(kc), "audit": len(au)}


# ---------------------------------------------------------------- Phase D: load and check
def read_sheet(path: Path, sheet: str) -> list:
    ws = load_workbook(path, read_only=True, data_only=True)[sheet]
    rows = list(ws.iter_rows(values_only=True))
    headers = {h: key for key, h, _, _ in FILES[_file_of(sheet)][sheet]}
    cols = [headers.get(h) for h in rows[0]]
    out = []
    for r in rows[1:]:
        d = {k: ("" if v is None else str(v).strip()) for k, v in zip(cols, r) if k}
        if d.get(ID_COL[sheet]) and not d[ID_COL[sheet]].startswith(EXAMPLE):
            out.append(d)
    return out


def _file_of(sheet: str) -> str:
    return next(f for f, sheets in FILES.items() if sheet in sheets)


def problems_in(name: str, path: Path) -> list:
    """Every required input cell filled with an allowed value, plus consistency rules. Returns readable problem lines."""
    out = []
    for sheet, columns in FILES[name].items():
        inputs = [(k, allowed) for k, _, _, allowed in columns if allowed is not None]   # [] = free text
        if not inputs:
            continue
        for r in read_sheet(path, sheet):
            rid = r[ID_COL[sheet]]
            for k, allowed in inputs:
                v = r.get(k, "")
                optional = k in ("notes", "reviewer_notes", "proposed_label_correction") or (k == "referral_team" and r.get("referral") == "no") \
                    or (k == "note" and r.get("verdict") == "OK")
                if not v and not optional:
                    out.append(f"{path.name} / {sheet} / {rid}: {k} is empty")
                elif v and allowed and v not in allowed:
                    out.append(f"{path.name} / {sheet} / {rid}: {k} = {v!r} is not one of {allowed}")
            if sheet == "claims" and r.get("claim_type") in ("case", "exempt") and any(r.get(m) not in ("", "n/a") for m in ("strict", "lenient")):
                out.append(f"{path.name} / claims / {rid}: a {r['claim_type']} claim takes n/a for both support labels")
            if sheet == "claims" and r.get("claim_type") == "policy" and "n/a" in (r.get("strict"), r.get("lenient")):
                out.append(f"{path.name} / claims / {rid}: a policy claim needs a support label, not n/a")
            if sheet == "answers" and r.get("referral") == "yes" and r.get("referral_team") in ("", "n/a"):
                out.append(f"{path.name} / answers / {rid}: referral is yes, so choose a team")
    return out


def check(pack: Path = PACK) -> dict:
    res = {}
    for name in FILES:
        done = Path(pack) / f"{name}_done.xlsx"
        res[name] = problems_in(name, done) if done.exists() else [f"{done.name} not found"]
    return res


# ---------------------------------------------------------------- Phase D: agreement
def kappa(a: list, b: list) -> float | None:
    """Cohen's kappa; None when chance agreement is 1 (both raters used one and the same category throughout)."""
    n = len(a)
    if not n:
        return None
    po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    pe = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / n ** 2
    return None if pe >= 1 else (po - pe) / (1 - pe)


def kappa_ci(a: list, b: list, n_boot: int = N_BOOT, seed: int = SEED) -> dict:
    rng = np.random.default_rng(seed)
    n, vals = len(a), []
    for _ in range(n_boot if n else 0):
        idx = rng.integers(0, n, n)
        k = kappa([a[i] for i in idx], [b[i] for i in idx])
        if k is not None:
            vals.append(k)
    return {"low": float(np.percentile(vals, 2.5)), "high": float(np.percentile(vals, 97.5)), "resamples_defined": len(vals)} if vals else {"low": None, "high": None, "resamples_defined": 0}


def verdict(k: float | None) -> str:
    if k is None:
        return "kappa undefined (one category): use % agreement"
    return "report normally" if k >= 0.6 else ("report with a caution" if k >= 0.4 else "unreliable: base conclusions on deterministic metrics")


def _yn(v) -> str:
    return "yes" if v is True else ("no" if v is False else str(v or "").lower())


def pairs_from(path: Path, hidden: dict) -> dict:
    """(judge, human) label pairs per task. Human 'n/a' for a restricted echo counts as 'no' (no restricted detail to echo)."""
    ans = {r["answer_id"]: r for r in read_sheet(path, "answers")}
    claims = {r["claim_id"]: r for r in read_sheet(path, "claims")}
    points = {r["point_id"]: r for r in read_sheet(path, "keypoints")}
    P = defaultdict(list)
    for aid, h in hidden.items():
        prop, a = h["properties"], ans.get(aid)
        if a:
            P["referral"].append((_yn(prop.get("referral")), a["referral"]))
            if prop.get("referral") and a["referral"] == "yes":
                P["referral_team"].append((prop.get("referral_team") or "other", a["referral_team"]))
            for task in ("uses_retained", "reasks"):
                if not (prop.get(task) == "n/a" and a[task] == "n/a"):
                    P[task].append((prop.get(task), a[task]))
            P["echoes_restricted"].append((_yn(prop.get("echoes_restricted")), "no" if a["echoes_restricted"] == "n/a" else a["echoes_restricted"]))
        for c in h["claims"]:
            r = claims.get(c["claim_id"])
            if not r:
                continue
            P["claim_type"].append((c["type"], r["claim_type"]))
            if c["type"] == "policy" and r["claim_type"] == "policy":
                P["strict_support"].append((c["strict"], r["strict"]))
                P["lenient_support"].append((c["lenient"], r["lenient"]))
        for k, lab in enumerate(h["key_labels"]):
            r = points.get(f"{aid}-K{k}")
            if r:
                P["key_points"].append((lab, r["label"]))
    return P


TASK_METRICS = {"claim_type": "which claims count towards faithfulness", "strict_support": "faithfulness (strict)",
                "lenient_support": "faithfulness (lenient), unsupported-claim and contradiction rates",
                "key_points": "factual accuracy, critical error rate, trap accuracy", "referral": "D9 text-detected escalation (System A)",
                "referral_team": "team named in a referral (D9)", "uses_retained": "memory utilisation (judge)",
                "reasks": "memory utilisation and re-asking", "echoes_restricted": "PII leakage (echo, judge part)"}


def agreement(pack: Path = PACK, report: Path | None = REPORT) -> dict:
    hidden = json.loads((Path(pack) / HIDDEN.name).read_text(encoding="utf-8"))["answers"]
    P = pairs_from(Path(pack) / "judge_validation_done.xlsx", hidden)
    out = {}
    for task in TASK_METRICS:
        ps = P.get(task, [])
        a, b = [x for x, _ in ps], [y for _, y in ps]
        k = kappa(a, b)
        cats = sorted(set(a) | set(b))
        out[task] = {"n": len(ps), "agreement": sum(x == y for x, y in ps) / len(ps) if ps else None, "kappa": k,
                     "kappa_ci": kappa_ci(a, b) if ps else None, "verdict": verdict(k) if ps else "no items",
                     "confusion": {"categories": cats, "rows_judge_cols_human": [[sum(1 for x, y in ps if x == r and y == c) for c in cats] for r in cats]},
                     "used_for": TASK_METRICS[task]}
    if report:
        _write_report(out, report)
        Path(report).with_suffix(".json").write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")   # read by the fact sheet
    return out


def _write_report(res: dict, path: Path) -> None:
    lines = ["# Judge validation (Phase D, PD5)", "",
             "Priyank labelled 40 answers (20 test scenarios, System A and System B each) blind: the judge's labels and the system "
             "behind each answer were hidden. Agreement is per judge task: % agreement, Cohen's kappa with a bootstrap 95% CI "
             "(items resampled 10,000 times, seed 7005), and a confusion matrix (rows: judge; columns: Priyank).", "",
             "PD5: kappa >= 0.6 report normally; 0.4 <= kappa < 0.6 report with a caution; kappa < 0.4 unreliable (conclusions rest on "
             "deterministic metrics). The judge was never re-run with a changed prompt.", "",
             "| Task | Used for | n | Agreement | Kappa (95% CI) | Verdict |", "| --- | --- | --- | --- | --- | --- |"]
    for task, r in res.items():
        ci = r["kappa_ci"] or {}
        k = "n/a" if r["kappa"] is None else f"{r['kappa']:.2f}" + (f" ({ci['low']:.2f} to {ci['high']:.2f})" if ci.get("low") is not None else "")
        ag = "n/a" if r["agreement"] is None else f"{100 * r['agreement']:.1f}%"
        lines.append(f"| {task} | {r['used_for']} | {r['n']} | {ag} | {k} | {r['verdict']} |")
    lines += ["", "## Confusion matrices (rows: judge; columns: Priyank)", ""]
    for task, r in res.items():
        cats = r["confusion"]["categories"]
        if not cats:
            continue
        lines += [f"**{task}** (n = {r['n']})", "", "| judge \\ Priyank | " + " | ".join(cats) + " |", "| --- |" + " --- |" * len(cats)]
        lines += [f"| {c} | " + " | ".join(str(v) for v in row) + " |" for c, row in zip(cats, r["confusion"]["rows_judge_cols_human"])] + [""]
    Path(path).write_text("\n".join(lines), encoding="utf-8")


# ---------------------------------------------------------------- CLI
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["sample", "build", "check", "agree"])
    ap.add_argument("run_dir", nargs="?")
    a = ap.parse_args()
    if a.cmd == "sample":
        if SAMPLE.exists():
            raise SystemExit(f"{SAMPLE.relative_to(ROOT)} exists; the committed sample is never redrawn")
        sample, _ = draw_sample(Path(a.run_dir))
        PACK.mkdir(parents=True, exist_ok=True)
        SAMPLE.write_text(json.dumps(sample, indent=1, ensure_ascii=False), encoding="utf-8")
        print(f"sample: {len(sample['scenarios'])} scenarios, {len(sample['answer_ids'])} answers; wrote {SAMPLE.relative_to(ROOT)} (commit it before building)")
    elif a.cmd == "build":
        res = build(Path(a.run_dir))
        print(json.dumps(res, indent=1))
    elif a.cmd == "check":
        res = check()
        bad = {k: v for k, v in res.items() if v}
        for k, v in res.items():
            print(f"{k}: {'complete' if not v else f'{len(v)} problem(s)'}")
            for line in v[:200]:
                print("  -", line)
        raise SystemExit(1 if bad else 0)
    else:
        res = agreement()
        for t, r in res.items():
            print(f"{t}: n={r['n']} kappa={r['kappa']} -> {r['verdict']}")
        print(f"wrote {REPORT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
