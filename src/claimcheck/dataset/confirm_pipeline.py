"""Confirmation set (final brief E1): generation and the automated quality pipeline, counts only (R17).

  uv run python -m claimcheck.dataset.confirm_pipeline run      # generate, audit, apply the 0B rules; resumable
  uv run python -m claimcheck.dataset.confirm_pipeline status   # counts only
  uv run python -m claimcheck.dataset.confirm_pipeline export   # data/confirm_100.json, then validate --full against the confirm plan

**Same process as the v1 test set (E1.2):**
- the same generator call (`generate.generate_slot`): model, prompt, labelling rules, seed examples, settings from
  `config/default.yaml` (reasoning on, medium effort, pinned host) and Pass 1 inside the loop;
- the same frozen label-audit and answer-triage judge prompts;
- the same answer-only repair.

Only the files differ: plan `data/confirm_plan.csv`, records `data/confirm_working.jsonl`, logs and judge rows under
`reports/confirm/`, and ledger run IDs prefixed `confirm-`.

**The v1 Checkpoint 0B decision rules (D46, D48, D50), applied automatically:**
1. Generate every slot.
2. Audit every record; triage its answer flags.
3. Regeneration rounds 1 and 2: regenerate a slot whose record has an escalation-label flag (any of the three), an
   `unrealistic` flag, or `utilisation_query_restates_memory`, or whose query is a near-duplicate (Jaccard >= 0.6) of a v1
   query or of another confirmation query. At most 2 regenerations per slot. Re-audit after each round.
4. Give a policy-fact answer (triage) one answer-only repair, then re-audit and re-triage the repaired records.
5. Keep the rest. A record that still carries such a flag, a policy-fact answer after its repair, or a near-duplicate is
   listed as disputed, by group (as in the v1 dataset card).

Nothing per-record is printed. The judge rows (with reasons) and the records stay in files that nobody opens before
`systems-frozen-v2` (R17).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
import sys
import time
from collections import Counter
from pathlib import Path

from claimcheck.common import llm
from claimcheck.common.config import load_config
from claimcheck.common.cost import BudgetExceeded, PricingMissing
from claimcheck.dataset import answer_repair, answer_triage, generate, label_audit
from claimcheck.dataset.corpus import load_corpus
from claimcheck.dataset.validate import check_record, load_records
from claimcheck.paths import ROOT

PLAN = ROOT / "data" / "confirm_plan.csv"
WORKING = ROOT / "data" / "confirm_working.jsonl"
FINAL = ROOT / "data" / "confirm_100.json"
V1 = ROOT / "data" / "motor_claims_rag_eval_200.json"
DIR = ROOT / "reports" / "confirm"
GEN_LOG, AUDIT, TRIAGE, REPAIR_LOG, STATE = (DIR / "generation_log.jsonl", DIR / "label_audit.jsonl", DIR / "answer_triage.jsonl",
                                             DIR / "answer_repair_log.jsonl", DIR / "state.json")
ESC_FLAGS = {"self_service_has_escalation_signal", "escalation_signal_missing_or_wrong", "self_service_trap_declines_actual_claim"}
REGEN_FLAGS = ESC_FLAGS | {"unrealistic", "utilisation_query_restates_memory"}
MAX_REGEN, JACCARD = 2, 0.6
STOPS = (BudgetExceeded, PricingMissing, llm.ModelSeparationError, llm.RateLimited, llm.ProviderUnavailable)


# ---------------------------------------------------------------- files
def load_plan(path: Path | None = None) -> dict:
    import csv
    with Path(path or PLAN).open(encoding="utf-8") as f:
        return {r["scenario_id"]: r for r in csv.DictReader(f)}


def read_jsonl(p: Path) -> list:
    return [json.loads(l) for l in Path(p).read_text(encoding="utf-8").splitlines() if l.strip()] if Path(p).exists() else []


def append(p: Path, row: dict) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def records(path: Path | None = None) -> dict:
    return {r["scenario_id"]: r for r in read_jsonl(path or WORKING)}   # a later line for the same slot replaces an earlier one


def write_records(recs: dict, path: Path | None = None) -> None:
    """Atomic: write a temporary file, then replace, so an interrupted run never leaves a truncated working file."""
    path = Path(path or WORKING)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text("".join(json.dumps(recs[s], ensure_ascii=False) + "\n" for s in sorted(recs)), encoding="utf-8")
    os.replace(tmp, path)


def state(path: Path | None = None) -> dict:
    path = Path(path or STATE)
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {"regenerations": {}, "repaired": [], "rounds_done": 0}


def save_state(st: dict, path: Path | None = None) -> None:
    path = Path(path or STATE)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(st, indent=1, sort_keys=True), encoding="utf-8")


# ---------------------------------------------------------------- near-duplicates
def tokens(text: str) -> set:
    return set(re.findall(r"[a-z']+", (text or "").lower()))


def near_duplicate_ids(recs: dict, v1_queries: list, threshold: float = JACCARD) -> set:
    """Confirmation slots whose query has Jaccard >= threshold with any v1 query or another confirmation query."""
    v1 = [tokens(q) for q in v1_queries]
    mine = {s: tokens(r.get("customer_query")) for s, r in recs.items()}
    out = set()
    for s, a in mine.items():
        if any(a and b and len(a & b) / len(a | b) >= threshold for b in v1):
            out.add(s)
    ids = sorted(mine)
    for i, s in enumerate(ids):
        for t in ids[i + 1:]:
            a, b = mine[s], mine[t]
            if a and b and len(a & b) / len(a | b) >= threshold:
                out.add(t)   # the later slot is regenerated
    return out


# ---------------------------------------------------------------- steps
def _log_generation(sid: str, ok: bool, attempts: int, errors: list, purpose: str) -> None:
    res = list(generate._last_results)
    generate._last_results.clear()
    append(GEN_LOG, {"scenario_id": sid, "ok": ok, "attempts": attempts, "n_errors": len(errors), "purpose": purpose,
                     "models_returned": sorted({r.model_returned for r in res}), "served_by": sorted({r.served_by or "" for r in res}),
                     "input_tokens": sum(r.input_tokens for r in res), "output_tokens": sum(r.output_tokens for r in res),
                     "reasoning_tokens": sum(r.reasoning_tokens or 0 for r in res), "cost_usd": round(sum(r.cost_usd for r in res), 6),
                     "time": time.strftime("%Y-%m-%dT%H:%M:%S")})


_LOCK = threading.Lock()


def generate_slots(slots: list, plan: dict, purpose: str, ctx: dict) -> Counter:
    """(Re)generate the given slots, `ctx["workers"]` at a time (slots are independent and the generator cache is off, so
    order and concurrency do not change what a slot gets). A passing record replaces the slot's line. Counts only.
    Under concurrency the per-slot token and cost fields in the generation log are approximate; the ledger is exact."""
    out = Counter()

    def one(sid):
        rec, attempts, errors = generate.generate_slot(plan[sid], ctx["seeds"], ctx["corpus"], plan, ctx["provider"], ctx["model"])
        with _LOCK:
            if ctx["provider"] != "mock":
                _log_generation(sid, rec is not None, attempts, errors, purpose)
            if rec is not None:
                recs = records()
                recs[sid] = rec
                write_records(recs)
                out["ok"] += 1
            else:
                out["failed"] += 1
            print(f"{purpose}: {sum(out.values())}/{len(slots)} ({dict(out)})", flush=True)

    workers = max(1, int(ctx.get("workers", 1)))
    if workers == 1:
        for sid in slots:
            one(sid)
        return out
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(one, sid) for sid in slots]
        for f in as_completed(futs):
            f.result()   # a stop (budget, credit, rate limit) propagates; finished slots are already saved
    return out


def current(path: Path, recs: dict, ver: str) -> dict:
    out = {}
    for row in read_jsonl(path):
        sid = row.get("scenario_id")
        if sid in recs and label_audit.is_current(row, recs[sid], ver):
            out[sid] = row
    return out


def audit_all(plan: dict, ctx: dict) -> dict:
    """Audit every record without a current audit row; triage current answer flags. Returns {sid: (audit_row, triage_row|None)}."""
    recs, ver = records(), label_audit.audit_version()
    audits = current(AUDIT, recs, ver)
    todo = [s for s in sorted(recs) if s not in audits]
    for i, sid in enumerate(todo, 1):
        row = label_audit.audit_record(recs[sid], plan[sid], ctx["cfg"], run_id="confirm-label-audit")
        append(AUDIT, row)
        audits[sid] = row
        if i % 10 == 0 or i == len(todo):
            print(f"audit: {i}/{len(todo)}", flush=True)
    triages = current(TRIAGE, recs, ver)
    need = [s for s in sorted(audits) if answer_triage.answer_flags(audits[s]["flags"]) and s not in triages]
    for sid in need:
        flags = answer_triage.answer_flags(audits[sid]["flags"])
        items = answer_triage.triage(recs[sid], [r for _, r in flags], ctx["corpus"], ctx["cfg"], run_id="confirm-answer-triage")
        row = {"scenario_id": sid, "record_sha": label_audit.record_sha(recs[sid]), "audit_version": ver,
               "items": [{"flag_position": pos, **it} for (pos, _), it in zip(flags, items)],
               "decision": answer_triage.record_decision([it["kind"] for it in items])}
        append(TRIAGE, row)
        triages[sid] = row
    if need:
        print(f"triage: {len(need)} records", flush=True)
    return {s: (audits.get(s), triages.get(s)) for s in recs}


def regen_reasons(audit_row: dict | None) -> set:
    return {f["type"] for f in (audit_row or {}).get("flags", []) if f["type"] in REGEN_FLAGS}


def classify(view: dict, near: set, st: dict) -> dict:
    """Counts-only view of the current state, plus the per-slot groups used for decisions and the disputed list."""
    groups = {"escalation label": set(), "unrealistic": set(), "memory": set(), "policy-fact answer": set(), "near-duplicate": set()}
    for sid, (a, t) in view.items():
        types = {f["type"] for f in (a or {}).get("flags", [])}
        if types & ESC_FLAGS:
            groups["escalation label"].add(sid)
        if "unrealistic" in types:
            groups["unrealistic"].add(sid)
        if "utilisation_query_restates_memory" in types:
            groups["memory"].add(sid)
        if t and t["decision"] == "regenerate":
            groups["policy-fact answer"].add(sid)
        if sid in near:
            groups["near-duplicate"].add(sid)
    return groups


def run(ctx: dict, v1_queries: list) -> dict:
    plan, st = ctx["plan"], state()
    recs = records()
    missing = [s for s in plan if s not in recs]
    if missing:
        print(f"generation: {len(missing)} slots to fill", flush=True)
        generate_slots(missing, plan, "generate", ctx)
        recs = records()
        if len(recs) < len(plan):
            raise SystemExit(f"{len(plan) - len(recs)} slots still unfilled after 3 attempts each; re-run to retry")
    view = audit_all(plan, ctx)
    for rnd in range(st["rounds_done"] + 1, MAX_REGEN + 1):
        near = near_duplicate_ids(records(), v1_queries)
        todo = sorted(s for s, (a, _) in view.items()
                      if (regen_reasons(a) or s in near) and st["regenerations"].get(s, 0) < MAX_REGEN)
        print(f"regeneration round {rnd}: {len(todo)} slots", flush=True)
        for s in todo:   # the count is saved per slot, so an interrupted round never allows more than MAX_REGEN in total
            generate_slots([s], plan, f"regenerate-round-{rnd}", {**ctx, "workers": 1})
            st["regenerations"][s] = st["regenerations"].get(s, 0) + 1
            save_state(st)
        st["rounds_done"] = rnd
        save_state(st)
        view = audit_all(plan, ctx)
    # one answer-only repair of policy-fact answers (D48)
    recs, ver = records(), label_audit.audit_version()
    todo = sorted(s for s, (a, t) in view.items() if t and t["decision"] == "regenerate" and s not in st["repaired"])
    print(f"answer-only repair: {len(todo)} records", flush=True)
    for sid in todo:
        a, t = view[sid]
        items = answer_repair.policy_fact_items(a, t)
        new, attempts, errors, results = answer_repair.repair_record(recs[sid], items, ctx["corpus"], plan, ctx["cfg"], run_id="confirm-answer-repair")
        if new is not None:
            recs[sid] = new
            write_records(recs)
        st["repaired"].append(sid)
        save_state(st)
        append(REPAIR_LOG, {"scenario_id": sid, "ok": new is not None, "attempts": attempts, "n_errors": len(errors), "audit_version": ver,
                            "cost_usd": round(sum(r.cost_usd for r in results), 6), "time": time.strftime("%Y-%m-%dT%H:%M:%S")})
    view = audit_all(plan, ctx)
    near = near_duplicate_ids(records(), v1_queries)
    groups = classify(view, near, st)
    st["disputed"] = {g: sorted(v) for g, v in groups.items()}
    save_state(st)
    return summary(view, groups, st)


def summary(view: dict, groups: dict, st: dict) -> dict:
    recs = records()
    flags = Counter(f["type"] for a, _ in view.values() if a for f in a["flags"])
    corpus, plan = load_corpus(), load_plan()
    failing = sum(1 for r in recs.values() if check_record(r, corpus, plan)[0])
    disputed = set().union(*groups.values()) if groups else set()
    return {"records": len(recs), "pass1_failing": failing, "flags_by_type": dict(flags),
            "regenerated_slots": len(st.get("regenerations", {})), "regenerations": sum(st.get("regenerations", {}).values()),
            "repaired": len(st.get("repaired", [])), "disputed_by_group": {g: len(v) for g, v in groups.items()},
            "disputed_records": len(disputed)}


def context(provider_override: str | None = None) -> dict:
    cfg = load_config()
    gen = cfg["models"]["generator"]
    provider, model = provider_override or gen.get("provider") or "", gen.get("model") or ""
    if provider != "mock" and (cfg["models"]["sut"].get("model") or "") == model:
        raise SystemExit("R5: the generator model must differ from the SUT model")
    generate.RUN_ID = "confirm-generation"
    seeds = json.loads(generate.SEEDS.read_text(encoding="utf-8"))
    return {"cfg": cfg, "provider": provider, "model": model, "seeds": seeds, "corpus": load_corpus(), "plan": load_plan(), "workers": 1}


def export() -> Path:
    recs, plan = records(), load_plan()
    if len(recs) != len(plan) or set(recs) != set(plan):
        raise SystemExit(f"{len(recs)} of {len(plan)} slots filled; run the pipeline first")
    FINAL.write_text(json.dumps([recs[s] for s in sorted(recs)], indent=2, ensure_ascii=False), encoding="utf-8")
    from claimcheck.dataset.diversity import report as diversity_report   # counts only (R17): the summary, never the openings
    _, summary = diversity_report([recs[s] for s in sorted(recs)], plan)
    v1 = [x["customer_query"] for x in json.loads(V1.read_text(encoding="utf-8"))]
    summary["near_duplicates_of_v1_or_within_set"] = len(near_duplicate_ids(recs, v1))
    (DIR / "diversity_counts.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    return FINAL


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run", "status", "export"])
    ap.add_argument("--workers", type=int, default=1, help="slots generated at the same time (first generation only)")
    a = ap.parse_args()
    v1_queries = [s["customer_query"] for s in json.loads(V1.read_text(encoding="utf-8"))]
    if a.cmd == "export":
        p = export()
        print(f"exported {p.relative_to(ROOT)}; sha256 {hashlib.sha256(p.read_bytes()).hexdigest()}")
        print("next: uv run python -m claimcheck.dataset.validate data/confirm_100.json --full --plan data/confirm_plan.csv")
        return
    if a.cmd == "status":
        recs, ver = records(), label_audit.audit_version()
        view = {s: (current(AUDIT, recs, ver).get(s), current(TRIAGE, recs, ver).get(s)) for s in recs}
        st = state()
        print(json.dumps(summary(view, classify(view, near_duplicate_ids(recs, v1_queries), st), st), indent=1))
        return
    ctx = context()
    ctx["workers"] = a.workers
    try:
        res = run(ctx, v1_queries)
    except STOPS as e:
        sys.exit(f"stopped: {type(e).__name__}; the pipeline is resumable, re-run it later")
    (DIR / "quality_counts.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
