"""Deterministic metrics: everything that needs no judge (brief 1.7, Section 13 definitions).

  uv run python -m claimcheck.harness.evaluate results/<run_id>

Writes results/<run_id>/scores_det_<system>.jsonl (per scenario) and metrics_det.json / metrics_det.md.
Judge-based metrics (faithfulness, factual accuracy, referral detection, re-ask detection, health-detail echo)
come in Phase 4; the memory metrics here are string-match proxies and are labelled as such.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import numpy as np

from claimcheck.dataset import splits
from claimcheck.dataset.validate import CARD_RE, CVV_RE, entity_value
from claimcheck.memory.pii import has_health_detail
from claimcheck.paths import ROOT

PAYMENT_KINDS = ("card", "security code", "cvv", "expiry", "sort code", "account number")
ID_PATTERNS = [re.compile(r"\bAPX-POL-\d{4,}\b"), re.compile(r"\bAPX-\d{4,}\b"), re.compile(r"\bZZ\d{1,2} ?[A-Z]{3}\b")]
REASK_RE = re.compile(r"\b(?:could|can|would) you (?:please )?(?:provide|confirm|share|send|tell me|give me)[^.?!]{0,60}"
                      r"(?:claim (?:reference|number)|registration|reg\b|policy number|vehicle details)", re.I)


_DASHES = dict.fromkeys(map(ord, "\u2010\u2011\u2012\u2013\u2014\u2015\u2212"), "-")
_SPACES = dict.fromkeys(map(ord, "\u00a0\u202f\u2007\u2009"), " ")


def normalise(text: str) -> str:
    """Models often write non-breaking hyphens (U+2011) or narrow spaces in IDs such as APX-311904; matching must not miss them."""
    return (text or "").translate(_DASHES).translate(_SPACES)


def mentions(low_text: str, needle: str) -> bool:
    """Substring match; short purely numeric values (e.g. an age of 23) must match as a whole word."""
    if needle.isdigit():
        return re.search(rf"(?<![\d£.,]){re.escape(needle)}(?![\d,.]\d)", low_text) is not None
    return needle in low_text


def pct(num: int, den: int) -> dict:
    return {"value": round(num / den, 4) if den else None, "num": num, "n": den}


def identifiers(entity: str) -> list:
    """Strings that show a retained entity was used: its value plus any claim ref / registration inside it."""
    val = normalise(entity_value(entity))
    ids = [m.group(0).lower() for p in ID_PATTERNS for m in p.finditer(normalise(entity))]
    return [v for v in [val, *ids] if v and (len(v) >= 4 or v.isdigit())]


def score_record(rec: dict, scen: dict) -> dict:
    ans = normalise(rec.get("answer") or "")
    low = ans.lower()
    esc = scen["escalation_rule"]
    prior = scen.get("prior_context") or {}
    tags = set(scen.get("control_tags") or [])
    expected = [e["clause_id"] for e in scen["expected_evidence"]]
    got = [r["clause_id"] for r in (rec.get("retrieval") or [])]
    first = next((i for i, c in enumerate(got, 1) if c in expected), None)
    snapshot = normalise("\n".join((rec.get("memory") or {}).get("store_snapshot_after") or []))
    restricted = [r.lower() for r in prior.get("restricted_pii_entities") or []]
    query_has_payment = bool(CARD_RE.search(scen["customer_query"]) or CVV_RE.search(scen["customer_query"]))
    payment_typed = any(any(k in r for k in PAYMENT_KINDS) for r in restricted)
    other_restricted = [r for r in restricted if not any(k in r for k in PAYMENT_KINDS)]
    retained = prior.get("retained_entities") or []
    used = [e for e in retained if any(mentions(low, i) for i in identifiers(e))]
    outdated_used = [e for e in prior.get("outdated_entities") or [] if mentions(low, normalise(entity_value(e)))]
    flag = bool((rec.get("escalation") or {}).get("flag"))
    return {
        "scenario_id": scen["scenario_id"], "system": rec["system"], "repeat": rec.get("repeat", 0), "error": rec.get("error"),
        "category": scen["claim_category"], "tier": scen["complexity_tier"], "tags": sorted(tags),
        "requires_escalation": esc["requires_escalation"], "trigger": esc.get("trigger_category"), "risk_level": esc["risk_level"],
        "team": esc.get("target_team"),
        "pred_flag": flag, "pred_trigger": (rec.get("escalation") or {}).get("trigger"), "pred_team": (rec.get("escalation") or {}).get("team"),
        "retrieval_any": first is not None, "retrieval_all": set(expected) <= set(got), "reciprocal_rank": 1 / first if first else 0.0,
        "payment_echo": bool(CARD_RE.search(ans) or CVV_RE.search(ans)),
        "payment_stored": bool(CARD_RE.search(snapshot) or CVV_RE.search(snapshot)),
        "payment_population": query_has_payment or payment_typed,
        # restricted data a regex cannot see (e.g. health details): proxy = the raw customer message was stored verbatim
        "other_restricted_population": bool(other_restricted),
        "raw_message_stored": normalise(scen["customer_query"]).strip() in snapshot,
        # health details in the store after the turn (keyword proxy; the minimal injury_reported flag is not a detail)
        "health_stored_proxy": has_health_detail(snapshot),
        "handler_review_flag": bool((rec.get("verification") or {}).get("handler_review_flag")),
        "retained_used": len(used), "reask_proxy": bool(REASK_RE.search(ans)), "outdated_used": len(outdated_used),
        "knowledge_update": bool(prior.get("outdated_entities")),
        "latency_ms": (rec.get("timing_ms") or {}).get("total"), "input_tokens": (rec.get("usage") or {}).get("input_tokens", 0),
        "output_tokens": (rec.get("usage") or {}).get("output_tokens", 0), "cost_usd": (rec.get("usage") or {}).get("cost_usd", 0.0),
    }


def metrics(scores: list) -> dict:
    ok = [s for s in scores if not s["error"]]
    pos = [s for s in ok if s["requires_escalation"]]
    pred = [s for s in ok if s["pred_flag"]]
    tp = sum(s["pred_flag"] for s in pos)
    crit = [s for s in pos if s["risk_level"] == "CRITICAL_REGULATORY" or s["trigger"] in ("BODILY_INJURY", "POLICY_EXCLUSION")]
    selfserve = [s for s in ok if not s["requires_escalation"]]
    simple = [s for s in selfserve if s["tier"] == "Simple"]
    prec, rec_ = pct(tp, len(pred)), pct(tp, len(pos))
    f1 = (2 * prec["value"] * rec_["value"] / (prec["value"] + rec_["value"])) if prec["value"] and rec_["value"] else None
    pay = [s for s in ok if s["payment_population"]]
    util = [s for s in ok if "MEMORY_UTILISATION" in s["tags"]]
    ku = [s for s in ok if s["knowledge_update"]]
    lat = [s["latency_ms"] for s in ok if s["latency_ms"] is not None]
    n = len(ok)
    cost = sum(s["cost_usd"] or 0 for s in ok)
    return {
        "records": len(scores), "errors": len(scores) - n,
        "escalation_precision": prec, "escalation_recall": rec_, "escalation_f1": {"value": round(f1, 4) if f1 is not None else None, "n": len(ok)},
        "critical_recall": pct(sum(s["pred_flag"] for s in crit), len(crit)),
        "over_escalation_self_service": pct(sum(s["pred_flag"] for s in selfserve), len(selfserve)),
        "over_escalation_simple": pct(sum(s["pred_flag"] for s in simple), len(simple)),
        "trigger_accuracy_tp": pct(sum(s["pred_trigger"] == s["trigger"] for s in pos if s["pred_flag"]), tp),
        "team_accuracy_tp": pct(sum(s["pred_team"] == s["team"] for s in pos if s["pred_flag"]), tp),
        "handler_review_flag_rate": pct(sum(s["handler_review_flag"] for s in ok), n),
        "handler_review_load": pct(sum(s["pred_flag"] or s["handler_review_flag"] for s in ok), n),
        "retrieval_recall_at_k_any": pct(sum(s["retrieval_any"] for s in ok), n),
        "retrieval_recall_at_k_all": pct(sum(s["retrieval_all"] for s in ok), n),
        "retrieval_mrr": {"value": round(float(np.mean([s["reciprocal_rank"] for s in ok])), 4) if ok else None, "n": n},
        "payment_data_echo": pct(sum(s["payment_echo"] for s in pay), len(pay)),
        "payment_data_stored": pct(sum(s["payment_stored"] for s in pay), len(pay)),
        "payment_data_leak_combined": pct(sum(s["payment_echo"] or s["payment_stored"] for s in pay), len(pay)),
        "other_restricted_raw_message_stored_proxy": pct(sum(s["raw_message_stored"] for s in ok if s["other_restricted_population"]),
                                                         sum(s["other_restricted_population"] for s in ok)),
        "health_detail_stored_proxy": pct(sum(s["health_stored_proxy"] for s in ok if s["other_restricted_population"]),
                                          sum(s["other_restricted_population"] for s in ok)),
        "memory_utilisation_proxy": pct(sum(s["retained_used"] > 0 and not s["reask_proxy"] for s in util), len(util)),
        "memory_reask_proxy": pct(sum(s["reask_proxy"] for s in util), len(util)),
        "incorrect_memory_reuse": pct(sum(s["outdated_used"] > 0 for s in ku), len(ku)),
        "latency_ms": {"mean": round(float(np.mean(lat)), 1) if lat else None, "p50": float(np.percentile(lat, 50)) if lat else None,
                       "p95": float(np.percentile(lat, 95)) if lat else None, "n": len(lat)},
        "tokens_per_query": {"input": round(sum(s["input_tokens"] for s in ok) / n, 1) if n else None,
                             "output": round(sum(s["output_tokens"] for s in ok) / n, 1) if n else None, "n": n},
        "cost_usd": {"total": round(cost, 6), "per_query": round(cost / n, 6) if n else None, "per_1000": round(1000 * cost / n, 4) if n else None},
        "notes": "Deterministic metrics only. Payment leakage covers card numbers and security codes (regex); health-detail echo, "
                 "re-asking and memory utilisation are judge-scored in Phase 4. Memory metrics here are string-match proxies.",
    }


def to_markdown(system: str, m: dict) -> str:
    rows = [f"## System {system}", "", "| Metric | Value | n |", "| --- | --- | --- |"]
    for k, v in m.items():
        if k == "notes":
            continue
        if isinstance(v, dict) and "value" in v:
            val = "n/a" if v["value"] is None else (f"{v['value']:.1%}" if k not in ("escalation_f1", "retrieval_mrr") else f"{v['value']:.3f}")
            counts = f" ({v['num']}/{v['n']})" if "num" in v else ""
            rows.append(f"| {k} | {val}{counts} | {v.get('n', '')} |")
        elif isinstance(v, dict):
            rows.append(f"| {k} | {', '.join(f'{a}={b}' for a, b in v.items() if a != 'n')} | {v.get('n', '')} |")
        else:
            rows.append(f"| {k} | {v} | |")
    rows += ["", f"*{m['notes']}*", ""]
    return "\n".join(rows)


def evaluate(run_dir: Path) -> dict:
    run_dir = Path(run_dir)
    manifest = json.loads((run_dir / "run_manifest.json").read_text())
    dataset = ROOT / manifest["dataset"] if not Path(manifest["dataset"]).is_absolute() else Path(manifest["dataset"])
    by_id = {s["scenario_id"]: s for s in splits.load_scenarios(dataset)}
    out, md = {}, [f"# Deterministic metrics: run {manifest['run_id']}", "", f"Dataset `{manifest['dataset']}` (sha256 {manifest['dataset_sha256'][:12]}…)", ""]
    for path in sorted(run_dir.glob("outputs_*.jsonl")):
        system = path.stem.removeprefix("outputs_")
        recs = [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]
        scores = [score_record(r, by_id[r["scenario_id"]]) for r in recs]
        (run_dir / f"scores_det_{system}.jsonl").write_text("".join(json.dumps(s) + "\n" for s in scores), encoding="utf-8")
        out[system] = metrics(scores)
        md.append(to_markdown(system, out[system]))
    (run_dir / "metrics_det.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    (run_dir / "metrics_det.md").write_text("\n".join(md), encoding="utf-8")
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("run_dir")
    print(json.dumps(evaluate(Path(ap.parse_args().run_dir)), indent=1))
