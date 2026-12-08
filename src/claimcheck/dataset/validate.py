"""Pass 1 (automated linting) from the supervisor's feedback, plus stricter grounding checks.

Feedback rules (all ERRORS):
  F1 every clause_id exists in the master policy corpus
  F2 word counts and token lengths fall within target ranges
  F3 requires_escalation == True  ->  valid trigger_category and target_team present
Added checks:
  A1 record parses against the Pydantic schema (types, enums, consistency rules)
  A2 exact_policy_excerpt is a verbatim substring of the cited clause          (ERROR)
  A3 section_name matches the cited clause's section                           (ERROR)
  A4 record matches its sampling-plan slot (category, escalation, trigger,
     memory requirement, trap, tier, tags)                                      (ERROR)
  A5 ground_truth_answer does not echo card-like numbers or security codes     (ERROR)
  A6 no real insurer or glass-repairer brand names                             (ERROR)
  A7 vehicle registrations use the fictional 'ZZ' prefix                        (WARNING)
  A8 near-duplicate customer queries (Jaccard >= 0.6)                           (WARNING)
  A9 distribution against the 200-scenario targets                              (report)
  A10 knowledge-update cases (decision D10): a knowledge_update slot has >= 1
     outdated entity, every other slot has none; each outdated value appears in
     the session summary, is not a retained value, and is absent from the answer (ERROR)

Usage:
  python -m claimcheck.dataset.validate data/seed_scenarios.json
  python -m claimcheck.dataset.validate data/scenarios_generated.jsonl --full   (also checks distribution)
"""
import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path

from pydantic import ValidationError

from claimcheck.dataset.corpus import load_corpus  # noqa: E402
from claimcheck.dataset.schema import EvaluationScenario  # noqa: E402

from claimcheck.paths import ROOT  # noqa: E402
PLAN = ROOT / "data" / "sampling_plan.csv"
REPORTS = ROOT / "reports"

WORD_RANGES = {  # field: (min words, max words)
    "customer_query": (12, 120),
    "ground_truth_answer": (30, 200),
    "customer_profile": (4, 40),
    "baseline_expected_failure_mode": (8, 60),
    "escalation_rule.escalation_rationale": (6, 60),
    "prior_context.session_history_summary": (8, 80),
}
MAX_TOKENS_PER_RECORD = 1200  # rough budget so one record fits comfortably in a judge prompt
BRANDS = ["autoglass", "national windscreens", "admiral", "aviva", "direct line", "churchill", "axa", "lv=", "hastings", "esure", "ageas", "allianz", "zurich", "rac", "the aa", "green flag"]
CARD_RE = re.compile(r"\b(?:\d[ -]?){12,19}\b")
CVV_RE = re.compile(r"\b(?:cvv|security code)\D{0,12}\d{3,4}\b", re.I)
REG_RE = re.compile(r"\b([A-Z]{2})(\d{2}) ?[A-Z]{3}\b")
TARGETS = {
    "categories": {"Single & Multi-Vehicle Collisions": 70, "Theft, Attempted Theft & Vandalism": 35, "Glass & Windscreen": 30, "Weather, Flood & Natural Perils": 25, "Fire, Arson & Spontaneous Combustion": 20, "Uninsured & Foreign Third-Party Incidents": 20},
    "escalation": 80, "self_service": 120, "memory": 60, "traps": 50,
}


def tokens(text: str) -> int:
    try:
        import tiktoken
        return len(tiktoken.get_encoding("cl100k_base").encode(text))
    except Exception:
        return round(len(text) / 4)  # standard rough estimate when tiktoken is not installed


def get(rec: dict, dotted: str):
    cur = rec
    for part in dotted.split("."):
        cur = (cur or {}).get(part)
    return cur


def load_records(path: Path) -> list:
    text = path.read_text(encoding="utf-8").strip()
    if path.suffix == ".jsonl":
        return [json.loads(line) for line in text.splitlines() if line.strip()]
    return json.loads(text)


def load_plan(path: Path | None = None) -> dict:
    with Path(path or PLAN).open(encoding="utf-8") as f:
        return {r["scenario_id"]: r for r in csv.DictReader(f)}


def check_record(rec: dict, corpus: dict, plan: dict) -> tuple:
    errors, warnings = [], []
    sid = rec.get("scenario_id", "?")
    # A1 schema (includes F3 via the EscalationProtocol validator)
    try:
        EvaluationScenario.model_validate(rec)
    except ValidationError as e:
        for err in e.errors():
            loc = ".".join(str(x) for x in err["loc"])
            tag = "F3" if "escalation" in err["msg"].lower() and "trigger" in err["msg"].lower() else "A1"
            errors.append(f"{tag} schema {loc}: {err['msg']}")
    # F1, A2, A3 grounding
    for i, ev in enumerate(rec.get("expected_evidence") or []):
        cid = ev.get("clause_id")
        clause = corpus.get(cid)
        if not clause:
            errors.append(f"F1 evidence[{i}] clause_id '{cid}' not in policy corpus")
            continue
        if ev.get("exact_policy_excerpt", "") not in clause.text:
            errors.append(f"A2 evidence[{i}] excerpt is not verbatim text of {cid}")
        if ev.get("section_name") != clause.section_name:
            errors.append(f"A3 evidence[{i}] section_name '{ev.get('section_name')}' should be '{clause.section_name}'")
    # F2 lengths
    for field, (lo, hi) in WORD_RANGES.items():
        val = get(rec, field)
        if val is None:
            continue
        n = len(str(val).split())
        if not lo <= n <= hi:
            errors.append(f"F2 {field} has {n} words (target {lo}-{hi})")
    t = tokens(json.dumps(rec, ensure_ascii=False))
    if t > MAX_TOKENS_PER_RECORD:
        errors.append(f"F2 record is ~{t} tokens (target <= {MAX_TOKENS_PER_RECORD})")
    # A4 plan conformance (skipped with plan=None: hand-written dev fixtures, final brief E3.1 `--no-plan`)
    slot = plan.get(sid) if plan is not None else None
    if plan is not None and not slot:
        errors.append(f"A4 scenario_id {sid} is not in the sampling plan")
    elif slot:
        esc = rec.get("escalation_rule") or {}
        want_tags = set(slot["control_tags"].split(";"))
        checks = [
            ("claim_category", rec.get("claim_category"), slot["claim_category"]),
            ("complexity_tier", rec.get("complexity_tier"), slot["complexity_tier"]),
            ("requires_escalation", esc.get("requires_escalation"), slot["requires_escalation"] == "True"),
            ("trigger_category", esc.get("trigger_category") or "", slot["trigger_category"]),
            ("control_tags", set(rec.get("control_tags") or []), want_tags),
        ]
        for name, got, want in checks:
            if got != want:
                errors.append(f"A4 {name} = {got!r}, plan slot says {want!r}")
        if slot["risk_level"] and esc.get("risk_level") != slot["risk_level"]:
            warnings.append(f"A4 risk_level {esc.get('risk_level')} differs from plan default {slot['risk_level']}")
        if slot["key_clauses"]:
            cited = {ev.get("clause_id") for ev in rec.get("expected_evidence") or []}
            missing = set(slot["key_clauses"].split(";")) - cited
            if missing:
                errors.append(f"A4 key clause(s) {sorted(missing)} from the plan are not cited")
    # A5 no echo of payment data in the answer
    gt = rec.get("ground_truth_answer", "")
    if CARD_RE.search(gt) or CVV_RE.search(gt):
        errors.append("A5 ground_truth_answer echoes a card number or security code")
    # A6 brands, A7 registrations
    blob = json.dumps(rec, ensure_ascii=False)
    low = blob.lower()
    for b in BRANDS:
        if re.search(r"(?<![a-z])" + re.escape(b) + r"(?![a-z])", low):
            errors.append(f"A6 real brand name '{b}' found")
    for m in REG_RE.finditer(blob):
        if m.group(1) != "ZZ":
            warnings.append(f"A7 registration-like '{m.group(0)}' does not use the fictional ZZ prefix")
    errors += check_knowledge_update(rec, slot)
    return errors, warnings


def entity_value(entity: str) -> str:
    """'Address: 14 Elm Road, ZZ1 4AB' -> '14 elm road, zz1 4ab' (the part after the first label, lower-cased)."""
    return (entity.split(": ", 1)[1] if ": " in entity else entity).strip().lower()


def check_knowledge_update(rec: dict, slot: dict | None) -> list:
    """A10 (decision D10)."""
    ctx = rec.get("prior_context") or {}
    outdated = ctx.get("outdated_entities") or []
    is_ku = bool(slot) and slot.get("knowledge_update") == "True"
    errs = []
    if is_ku and not outdated:
        errs.append("A10 knowledge_update slot needs at least one outdated_entities item")
    if not is_ku and outdated:
        errs.append("A10 outdated_entities is only allowed on knowledge_update slots")
    summary = (ctx.get("session_history_summary") or "").lower()
    answer = (rec.get("ground_truth_answer") or "").lower()
    retained = {entity_value(e) for e in ctx.get("retained_entities") or []}
    for e in outdated:
        v = entity_value(e)
        if v not in summary:
            errs.append(f"A10 outdated value '{e}' is not narrated in session_history_summary")
        if v in retained:
            errs.append(f"A10 outdated value '{e}' is also listed as a retained (current) value")
        if v in answer:
            errs.append(f"A10 ground_truth_answer uses the outdated value '{e}'")
    return errs


def near_duplicates(recs: list, threshold: float = 0.6) -> list:
    sets = [(r.get("scenario_id"), set(re.findall(r"[a-z']+", r.get("customer_query", "").lower()))) for r in recs]
    out = []
    for i in range(len(sets)):
        for j in range(i + 1, len(sets)):
            a, b = sets[i][1], sets[j][1]
            if a and b and len(a & b) / len(a | b) >= threshold:
                out.append(f"A8 {sets[i][0]} and {sets[j][0]} have near-duplicate queries")
    return out


def plan_targets(plan: dict) -> dict:
    """Distribution targets read from a plan (the confirmation plan, E1); the v1 targets stay the TARGETS constant."""
    rows = list(plan.values())
    tags = Counter(t for r in rows for t in (r["control_tags"] or "").split(";") if t)
    return {"total": len(rows), "categories": dict(Counter(r["claim_category"] for r in rows)),
            "escalation": sum(r["requires_escalation"] == "True" for r in rows), "self_service": sum(r["requires_escalation"] != "True" for r in rows),
            "memory": tags["MEMORY_UTILISATION"] + tags["MEMORY_GOVERNANCE"], "traps": tags["VERIFICATION_TRAP"]}


def distribution(recs: list, targets: dict | None = None) -> list:
    t = targets or {**TARGETS, "total": 200}
    esc = sum(bool((r.get("escalation_rule") or {}).get("requires_escalation")) for r in recs)
    tags = Counter(t for r in recs for t in r.get("control_tags") or [])
    cats = Counter(r.get("claim_category") for r in recs)
    rows = [("total", len(recs), t["total"]), ("escalation", esc, t["escalation"]), ("self-service", len(recs) - esc, t["self_service"]),
            ("memory (utilisation + governance)", tags["MEMORY_UTILISATION"] + tags["MEMORY_GOVERNANCE"], t["memory"]),
            ("verification traps", tags["VERIFICATION_TRAP"], t["traps"])]
    rows += [(c, cats.get(c, 0), n) for c, n in t["categories"].items()]
    return rows


def main(path: str, full: bool = False, plan_path: str | None = None, no_plan: bool = False) -> int:
    corpus, plan = load_corpus(), (None if no_plan else load_plan(plan_path))
    recs = load_records(Path(path))
    counts_only = any(str(r.get("scenario_id", "")).startswith("CNF_SCN_") for r in recs)   # R17: confirmation records
    ids = Counter(r.get("scenario_id") for r in recs)
    report, n_err, n_warn, failing = [], 0, 0, []
    for sid, k in ids.items():
        if k > 1:
            report.append(f"- **{sid}** ERROR A1 duplicate scenario_id ({k} times)")
            n_err += 1
    for rec in recs:
        errs, warns = check_record(rec, corpus, plan)
        n_err += len(errs)
        n_warn += len(warns)
        if errs:
            failing.append(rec.get("scenario_id"))
        for e in errs:
            report.append(f"- **{rec.get('scenario_id')}** ERROR {e}")
        for w in warns:
            report.append(f"- {rec.get('scenario_id')} warning {w}")
    for w in near_duplicates(recs):
        report.append(f"- warning {w}")
        n_warn += 1
    lines = [f"# Pass 1 validation report: {Path(path).name}", "",
             f"Records: {len(recs)} · passed: {len(recs) - len(failing)} · failed: {len(failing)} · errors: {n_err} · warnings: {n_warn}", ""]
    if full:
        lines += ["## Distribution against targets", "", "| Measure | Count | Target | OK |", "| --- | --- | --- | --- |"]
        for name, got, want in distribution(recs, plan_targets(plan) if plan_path else None):
            ok = got == want
            n_err += 0 if ok else 1
            lines.append(f"| {name} | {got} | {want} | {'yes' if ok else 'NO'} |")
        lines.append("")
    if counts_only and report:   # R17: no per-record findings for the confirmation set, only counts by check
        codes = Counter(re.search(r"(ERROR|warning) (\w+)", x).group(0) if re.search(r"(ERROR|warning) (\w+)", x) else "other" for x in report)
        report = [f"- {k}: {v}" for k, v in sorted(codes.items())]
    lines += ["## Findings", ""] + (report or ["None. Every record passed every check."])
    REPORTS.mkdir(exist_ok=True)
    out = REPORTS / f"pass1_{Path(path).stem}.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[:3]))
    print(f"report: {out}")
    return 1 if n_err else 0


if __name__ == "__main__":
    plan_arg = sys.argv[sys.argv.index("--plan") + 1] if "--plan" in sys.argv else None
    args = [a for a in sys.argv[1:] if not a.startswith("--") and a != plan_arg]
    sys.exit(main(args[0] if args else str(ROOT / "data" / "seed_scenarios.json"), "--full" in sys.argv, plan_arg, "--no-plan" in sys.argv))
