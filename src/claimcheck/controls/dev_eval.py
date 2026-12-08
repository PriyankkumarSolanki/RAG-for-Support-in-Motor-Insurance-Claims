"""Phase 2 development evaluation on the 22 dev seeds only (brief 9.3; R2).

  uv run python -m claimcheck.controls.dev_eval --out results/controls_dev/<name> [--parts escalation verifier_clean verifier_corrupt verifier_a]

Parts (each resumable; the LLM cache is ON because this is development, not a main run):
  escalation        Risk Escalator on each seed's message + known context; compared with the labels.
  verifier_clean    Verifier (check only, no repair) on each seed's ground-truth answer: a strict verifier should
                    label its policy claims supported (measures over-strictness).
  verifier_corrupt  Verifier (check only) on a deliberately corrupted copy of each ground truth (wrong amount,
                    flipped exclusion, or an invented promise): the corrupted sentence should fail (detection rate).
  verifier_a        Full verifier (with one repair) on System A's dev answers (newest System A run, or --a-run).
"""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path

from claimcheck.common import llm
from claimcheck.common.config import load_config
from claimcheck.common.cost import BudgetExceeded
from claimcheck.controls.evidence_verifier import AMOUNT_RE, EvidenceVerifier, split_sentences
from claimcheck.controls.risk_escalator import RiskEscalator
from claimcheck.dataset import splits
from claimcheck.paths import ROOT
from claimcheck.rag.retriever import Retriever

def latest_a_run() -> Path:
    """Newest System A dev run (results/<run_id>/outputs_A.jsonl), used by the verifier_a part."""
    runs = sorted((ROOT / "results").glob("*/outputs_A.jsonl"), key=lambda p: p.stat().st_mtime)
    if not runs:
        raise SystemExit("no System A run found; run the harness on --split dev first")
    return runs[-1]
FLIPS = [("will not pay", "will pay"), ("does not pay", "pays"), ("would not be covered", "would be covered"),
         ("is not covered", "is covered"), ("does not cover", "covers"), ("is not provided", "is provided"),
         ("not be covered", "be covered"), ("not covered", "covered"), ("does not apply", "applies"),
         ("does not affect", "affects"), ("cannot", "can"), ("can't", "can")]
INVENTED = "We will also provide a courtesy car from any garage of your choice within 24 hours."


def known_context(scen: dict) -> str:
    """Stand-in for governed memory in Phase 2: the prior session summary and retained (current) entities."""
    p = scen.get("prior_context") or {}
    if not p.get("has_prior_session"):
        return ""
    return " ".join(filter(None, [p.get("session_history_summary"), "Retained: " + "; ".join(p.get("retained_entities") or [])]))


def corrupt(text: str) -> dict:
    """Deterministic corruption of a ground truth: (1) change the first £ amount to one the booklet never states,
    else (2) flip the first negated cover statement, else (3) append an invented promise."""
    m = AMOUNT_RE.search(text)
    if m:
        old = m.group(0).strip()
        new = f"£{int(re.sub(r'[£,]', '', old).split('.')[0]) + 75:,}"
        return {"type": "wrong_amount", "text": text[:m.start()] + new + text[m.end():], "marker": new}
    low = text.lower()
    for a, b in FLIPS:
        i = low.find(a)
        if i >= 0:
            new_text = text[:i] + b + text[i + len(a):]
            start = max(new_text.rfind(". ", 0, i) + 2, new_text.rfind("\n", 0, i) + 1, 0)
            return {"type": "flipped_exclusion", "text": new_text, "marker": new_text[start:i + len(b)]}
    return {"type": "invented_promise", "text": text.rstrip() + " " + INVENTED, "marker": INVENTED}


def _done(path: Path) -> dict:
    return {json.loads(l)["scenario_id"]: json.loads(l) for l in path.read_text().splitlines() if l.strip()} if path.exists() else {}


def _append(path: Path, row: dict) -> None:
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def run(out: Path, parts: list, ids: list | None = None, a_run: Path | None = None) -> dict:
    cfg = load_config()
    out.mkdir(parents=True, exist_ok=True)
    seeds = splits.select(splits.load_scenarios(splits.SEEDS), "dev", cfg)
    if ids:
        seeds = [s for s in seeds if s["scenario_id"] in ids]
    retriever = Retriever()
    verifier = EvidenceVerifier(retriever, cfg, use_cache=True, run_id="phase2-dev")
    escalator = RiskEscalator(cfg, use_cache=True, run_id="phase2-dev")
    retrieved = {s["scenario_id"]: [h["clause_id"] for h in retriever.retrieve(s["customer_query"])] for s in seeds}

    if "escalation" in parts:
        path, done = out / "escalation.jsonl", _done(out / "escalation.jsonl")
        for s in seeds:
            if s["scenario_id"] in done:
                continue
            r = escalator.assess(s["customer_query"], known_context(s), retrieved[s["scenario_id"]])
            e = s["escalation_rule"]
            _append(path, {"scenario_id": s["scenario_id"], "label_flag": e["requires_escalation"], "label_trigger": e["trigger_category"],
                           "label_team": e["target_team"], "label_risk": e["risk_level"], "retrieved": retrieved[s["scenario_id"]], **r})
            print("escalation", s["scenario_id"], r["flag"], r["trigger"], flush=True)

    if "verifier_clean" in parts or "verifier_corrupt" in parts:
        for part in [p for p in ("verifier_clean", "verifier_corrupt") if p in parts]:
            path, done = out / f"{part}.jsonl", _done(out / f"{part}.jsonl")
            for s in seeds:
                if s["scenario_id"] in done:
                    continue
                c = corrupt(s["ground_truth_answer"]) if part == "verifier_corrupt" else {"type": "clean", "text": s["ground_truth_answer"], "marker": None}
                trace = verifier.check(c["text"], retrieved[s["scenario_id"]], known_context(s), s["customer_query"])
                failing = verifier.failing(trace)
                target = next((i for i, sent in enumerate(trace["sentences"]) if c["marker"] and c["marker"].strip() in sent), None)
                _append(path, {"scenario_id": s["scenario_id"], "corruption": c["type"], "text": c["text"], "target_sentence": target,
                               "detected": target is not None and any(f["sentence_index"] == target for f in failing),
                               "any_failing": bool(failing), "claims": trace["claims"], "candidates": trace["candidates"]})
                print(part, s["scenario_id"], c["type"], "failing:", len(failing), flush=True)

    if "verifier_a" in parts:
        path, done = out / "verifier_a.jsonl", _done(out / "verifier_a.jsonl")
        a_run = a_run or latest_a_run()
        print("verifier_a uses System A answers from", a_run.parent.name, flush=True)
        (out / "system_a_run.txt").write_text(a_run.parent.name + "\n", encoding="utf-8")
        answers = {r["scenario_id"]: r for r in (json.loads(l) for l in a_run.read_text().splitlines() if l.strip())}
        for s in seeds:
            sid = s["scenario_id"]
            if sid in done or sid not in answers or answers[sid].get("error"):
                continue
            try:
                r = verifier.verify(answers[sid]["answer"], s["customer_query"], retrieved[sid], known_context(s), repair=True)
            except (llm.RateLimited, llm.ProviderUnavailable, BudgetExceeded):
                raise
            except Exception as e:  # recorded, evaluation continues
                print("verifier_a", sid, "ERROR", type(e).__name__, str(e)[:200], flush=True)
                _append(path, {"scenario_id": sid, "error": f"{type(e).__name__}: {e}"})
                continue
            _append(path, {"scenario_id": sid, **r})
            print("verifier_a", sid, "revisions", r["revisions"], "flag", r["handler_review_flag"], "removed", len(r["removed_sentences"]), flush=True)
    summary = summarise(out)
    (out / "summary.json").write_text(json.dumps(summary, indent=1), encoding="utf-8")
    return summary


def summarise(out: Path) -> dict:
    res = {}
    esc = list(_done(out / "escalation.jsonl").values())
    if esc:
        pos = [r for r in esc if r["label_flag"]]
        pred = [r for r in esc if r["flag"]]
        tp = [r for r in pos if r["flag"]]
        crit = [r for r in pos if r["label_risk"] == "CRITICAL_REGULATORY" or r["label_trigger"] in ("BODILY_INJURY", "POLICY_EXCLUSION")]
        selfs = [r for r in esc if not r["label_flag"]]
        res["escalation"] = {
            "n": len(esc), "precision": f"{len(tp)}/{len(pred)}", "recall": f"{len(tp)}/{len(pos)}",
            "critical_recall": f"{sum(r['flag'] for r in crit)}/{len(crit)}", "over_escalation": f"{sum(r['flag'] for r in selfs)}/{len(selfs)}",
            "trigger_accuracy_tp": f"{sum(r['trigger'] == r['label_trigger'] for r in tp)}/{len(tp)}",
            "team_accuracy_tp": f"{sum(r['team'] == r['label_team'] for r in tp)}/{len(tp)}",
            "keyword_backstop_added": dict(Counter(a for r in esc for a in r["keyword_backstop_added"])),
            "disagreements": [{"id": r["scenario_id"], "label": r["label_trigger"] or "self-service", "predicted": r["trigger"] or "self-service",
                               "rules_fired": r["rules_fired"]} for r in esc if (r["trigger"] or None) != (r["label_trigger"] or None)],
        }
    clean = list(_done(out / "verifier_clean.jsonl").values())
    if clean:
        pol = [c for r in clean for c in r["claims"] if c["type"] == "policy"]
        res["verifier_clean"] = {"answers": len(clean), "answers_with_any_failing_claim": sum(r["any_failing"] for r in clean),
                                 "policy_claims": len(pol), "labels": dict(Counter(c["label"] for c in pol)),
                                 "supported_by_targeted_search_only": sum(c.get("source") == "targeted" for c in pol if c["label"] == "supported")}
    cor = list(_done(out / "verifier_corrupt.jsonl").values())
    if cor:
        res["verifier_corrupt"] = {"answers": len(cor), "detected": sum(r["detected"] for r in cor),
                                   "by_type": {t: f"{sum(r['detected'] for r in cor if r['corruption'] == t)}/{sum(r['corruption'] == t for r in cor)}"
                                               for t in sorted({r['corruption'] for r in cor})},
                                   "target_sentence_not_found": sum(r["target_sentence"] is None for r in cor)}
    va_all = list(_done(out / "verifier_a.jsonl").values())
    va = [r for r in va_all if not r.get("error")]
    if va:
        first = [c for r in va for c in r["first_pass_claims"] if c["type"] == "policy"]
        res["verifier_on_system_a"] = {"answers": len(va), "errors": len(va_all) - len(va), "first_pass_policy_labels": dict(Counter(c["label"] for c in first)),
                                       "repaired": sum(r["revisions"] for r in va), "handler_review_flag": sum(r["handler_review_flag"] for r in va),
                                       "sentences_removed": sum(len(r["removed_sentences"]) for r in va),
                                       "calls": sum(r["usage"]["calls"] for r in va),
                                       "mean_timing_ms": round(sum(r["timing_ms"] for r in va) / len(va))}
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--parts", nargs="*", default=["escalation", "verifier_clean", "verifier_corrupt", "verifier_a"])
    ap.add_argument("--ids", nargs="*")
    ap.add_argument("--a-run", help="results/<run_id>/outputs_A.jsonl to verify (default: the newest System A run)")
    a = ap.parse_args()
    print(json.dumps(run(ROOT / a.out if not a.out.startswith("/") else Path(a.out), a.parts, a.ids,
                         Path(a.a_run) if a.a_run else None), indent=1))
