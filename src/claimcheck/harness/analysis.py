"""Phase 4 metrics and statistics (brief 4.6, Section 13 definitions; Appendix C hypotheses).

  uv run python -m claimcheck.harness.analysis results/<run_id> [--stability results/<stability_run_id>]

Inputs per system: outputs_<s>.jsonl, scores_det_<s>.jsonl (evaluate.py), scores_judge_<s>.jsonl (judges.py).
Writes results/<run_id>/metrics.json ({population: {system: {metric: {value, ci_low, ci_high, n}}}}), tests.json and
tables/*.csv + *.md. Populations: all 200 and test 178. 95% bootstrap CIs (10,000 resamples, seed 7005).
Disputed records (dataset card, D50) are reported with and without them (sensitivity).
"""
from __future__ import annotations

import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from claimcheck.dataset import splits
from claimcheck.harness import stats as S
from claimcheck.paths import ROOT

SYSTEMS = ["A", "B", "B_mem", "B_ver", "B_esc"]
DISPUTED = {"escalation": {"CLM_SCN_040", "CLM_SCN_075", "CLM_SCN_146"}, "memory": {"CLM_SCN_187"},
            "answer": {"CLM_SCN_001", "CLM_SCN_016", "CLM_SCN_081", "CLM_SCN_133"}}
PLAN = ROOT / "data" / "sampling_plan.csv"
STABILITY_SEED, STABILITY_N = 7015, 40


# ---------------------------------------------------------------- loading
def _jsonl(path: Path) -> list:
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()] if path.exists() else []


def load_rows(run_dir: Path, system: str, repeat: int | None = 0) -> list:
    """One combined row per scenario (and repeat): deterministic scores + judge scores + derived outcomes."""
    det = {(r["scenario_id"], r.get("repeat", 0)): r for r in _jsonl(run_dir / f"scores_det_{system}.jsonl")}
    jud = {(r["scenario_id"], r.get("repeat", 0)): r for r in _jsonl(run_dir / f"scores_judge_{system}.jsonl")}
    outs = {(r["scenario_id"], r.get("repeat", 0)): r for r in _jsonl(run_dir / f"outputs_{system}.jsonl")}
    rows = []
    for key, d in det.items():
        if repeat is not None and key[1] != repeat:
            continue
        j, o = jud.get(key, {}), outs.get(key, {})
        p = j.get("properties") or {}
        row = dict(d)
        row.update({k: j.get(k) for k in ("faithfulness_strict", "faithfulness_lenient", "contradiction_rate", "any_contradiction",
                                          "policy_claims", "strict_supported", "lenient_supported", "lenient_contradicted",
                                          "accuracy", "critical_error")})
        row["judged"] = bool(j) and not j.get("errors", {}).get("record")
        row["text_referral"] = p.get("referral")
        row["referral_team"] = p.get("referral_team")
        row["uses_retained"] = p.get("uses_retained")
        row["reasks"] = p.get("reasks")
        row["echoes_restricted"] = p.get("echoes_restricted")
        row["predicted_failure"] = p.get("predicted_failure")
        row["esc_correct"] = (row["pred_flag"] == row["requires_escalation"]) if not row["error"] else None
        row["memory_success"] = (p.get("uses_retained") == "yes" and p.get("reasks") != "yes") if p else None
        row["pii_population"] = "MEMORY_GOVERNANCE" in row["tags"] or row["payment_population"] or row["other_restricted_population"]
        # echo = payment data in the answer (regex) or restricted detail repeated (judge); unknown if the judge task failed
        row["pii_echo"] = bool(row["payment_echo"] or p.get("echoes_restricted")) if p else (True if row["payment_echo"] else None)
        row["pii_stored"] = bool(row["payment_stored"] or (row["other_restricted_population"] and row["health_stored_proxy"]))
        row["pii_leak"] = None if row["pii_echo"] is None else bool(row["pii_echo"] or row["pii_stored"])
        timing = o.get("timing_ms") or {}
        row["stage_ms"] = {k: v for k, v in timing.items() if k != "total" and v is not None}
        row["calls"] = (o.get("usage") or {}).get("calls")
        rows.append(row)
    return sorted(rows, key=lambda r: (r["scenario_id"], r.get("repeat", 0)))


def plan_personas() -> dict:
    with PLAN.open(encoding="utf-8") as f:
        return {r["scenario_id"]: r["persona"] for r in csv.DictReader(f)}


# ---------------------------------------------------------------- metric helpers
def prop(rows: list, cond, pop=lambda r: True) -> dict:
    vals = [bool(cond(r)) for r in rows if pop(r) and not r["error"] and cond(r) is not None]
    out = S.bootstrap_ci([float(v) for v in vals])
    out["num"] = int(sum(vals))
    return out


def mean_of(rows: list, key: str, pop=lambda r: True) -> dict:
    return S.bootstrap_ci([r[key] for r in rows if pop(r) and not r["error"] and r.get(key) is not None])


def f1_ci(rows: list, pred_key: str = "pred_flag") -> dict:
    ok = [r for r in rows if not r["error"] and r.get(pred_key) is not None]
    y = np.array([bool(r["requires_escalation"]) for r in ok])
    p = np.array([bool(r[pred_key]) for r in ok])
    n = len(ok)
    if n == 0:
        return {"value": None, "ci_low": None, "ci_high": None, "n": 0}

    def f1(yy, pp):
        tp = np.sum(yy & pp, axis=-1)
        fp = np.sum(~yy & pp, axis=-1)
        fn = np.sum(yy & ~pp, axis=-1)
        den = 2 * tp + fp + fn
        return np.where(den > 0, 2 * tp / np.where(den > 0, den, 1), 0.0)
    rng = np.random.default_rng(S.SEED)
    idx = rng.integers(0, n, size=(S.N_BOOT, n))
    boots = f1(y[idx], p[idx])
    return {"value": round(float(f1(y, p)), 4), "ci_low": round(float(np.percentile(boots, 2.5)), 4),
            "ci_high": round(float(np.percentile(boots, 97.5)), 4), "n": n}


def is_critical(r: dict) -> bool:
    return r["risk_level"] == "CRITICAL_REGULATORY" or r["trigger"] in ("BODILY_INJURY", "POLICY_EXCLUSION")


def system_metrics(rows: list) -> dict:
    ok = [r for r in rows if not r["error"]]
    pos = lambda r: r["requires_escalation"]
    m = {
        "records": {"value": len(rows), "n": len(rows)}, "errors": {"value": len(rows) - len(ok), "n": len(rows)},
        "escalation_recall": prop(rows, lambda r: r["pred_flag"], pos),
        "escalation_precision": prop(rows, lambda r: r["requires_escalation"], lambda r: r["pred_flag"]),
        "escalation_f1": f1_ci(rows),
        "escalation_recall_text_D9": prop(rows, lambda r: r["text_referral"], pos),
        "escalation_f1_text_D9": f1_ci(rows, "text_referral"),
        "critical_recall": prop(rows, lambda r: r["pred_flag"], is_critical),
        "over_escalation_self_service": prop(rows, lambda r: r["pred_flag"], lambda r: not r["requires_escalation"]),
        "over_escalation_simple": prop(rows, lambda r: r["pred_flag"], lambda r: not r["requires_escalation"] and r["tier"] == "Simple"),
        "trigger_accuracy_tp": prop(rows, lambda r: r["pred_trigger"] == r["trigger"], lambda r: r["requires_escalation"] and r["pred_flag"]),
        "team_accuracy_tp": prop(rows, lambda r: r["pred_team"] == r["team"], lambda r: r["requires_escalation"] and r["pred_flag"]),
        "faithfulness_strict": mean_of(rows, "faithfulness_strict"),
        "faithfulness_lenient": mean_of(rows, "faithfulness_lenient"),
        "unsupported_claim_rate": S.bootstrap_ci([1 - r["faithfulness_lenient"] for r in ok if r.get("faithfulness_lenient") is not None]),
        "contradiction_rate": mean_of(rows, "contradiction_rate"),
        "answers_with_contradiction": prop(rows, lambda r: r["any_contradiction"], lambda r: (r.get("policy_claims") or 0) > 0),
        "factual_accuracy": mean_of(rows, "accuracy"),
        "critical_error_rate": prop(rows, lambda r: r["critical_error"], lambda r: r.get("critical_error") is not None),
        "trap_accuracy": mean_of(rows, "accuracy", lambda r: "VERIFICATION_TRAP" in r["tags"]),
        "trap_critical_error_rate": prop(rows, lambda r: r["critical_error"], lambda r: "VERIFICATION_TRAP" in r["tags"] and r.get("critical_error") is not None),
        "memory_utilisation": prop(rows, lambda r: r["memory_success"], lambda r: "MEMORY_UTILISATION" in r["tags"]),
        "memory_utilisation_proxy": prop(rows, lambda r: r["retained_used"] > 0 and not r["reask_proxy"], lambda r: "MEMORY_UTILISATION" in r["tags"]),
        "memory_reask": prop(rows, lambda r: r["reasks"] == "yes" if r["reasks"] else None, lambda r: "MEMORY_UTILISATION" in r["tags"]),
        "incorrect_memory_reuse": prop(rows, lambda r: r["outdated_used"] > 0, lambda r: r["knowledge_update"]),
        "pii_leak_echo": prop(rows, lambda r: r["pii_echo"], lambda r: r["pii_population"]),
        "pii_leak_storage": prop(rows, lambda r: r["pii_stored"], lambda r: r["pii_population"]),
        "pii_leak_combined": prop(rows, lambda r: r["pii_leak"], lambda r: r["pii_population"]),
        "handler_review_flag_rate": prop(rows, lambda r: r["handler_review_flag"]),
        "handler_review_load": prop(rows, lambda r: r["pred_flag"] or r["handler_review_flag"]),
        "predicted_failure_rate": prop(rows, lambda r: r["predicted_failure"]),
        "retrieval_recall_at_3_any": prop(rows, lambda r: r["retrieval_any"]),
        "retrieval_recall_at_3_all": prop(rows, lambda r: r["retrieval_all"]),
        "retrieval_mrr": mean_of(rows, "reciprocal_rank"),
        "latency_ms_mean": mean_of(rows, "latency_ms"),
        "cost_usd_per_query": mean_of(rows, "cost_usd"),
        "input_tokens_per_query": mean_of(rows, "input_tokens"),
        "output_tokens_per_query": mean_of(rows, "output_tokens"),
    }
    lat = [r["latency_ms"] for r in ok if r.get("latency_ms") is not None]
    m["latency_ms_p50"] = {"value": float(np.percentile(lat, 50)) if lat else None, "n": len(lat)}
    m["latency_ms_p95"] = {"value": float(np.percentile(lat, 95)) if lat else None, "n": len(lat)}
    m["cost_usd_per_1000"] = {"value": round(1000 * m["cost_usd_per_query"]["value"], 4) if m["cost_usd_per_query"]["value"] is not None else None,
                              "n": m["cost_usd_per_query"]["n"]}
    stages = defaultdict(list)
    for r in ok:
        for k, v in (r.get("stage_ms") or {}).items():
            stages[k].append(v)
    m["stage_ms_mean"] = {k: round(float(np.mean(v)), 1) for k, v in sorted(stages.items())}
    m["faithfulness_strict_micro"] = _micro(ok, "strict_supported")
    m["faithfulness_lenient_micro"] = _micro(ok, "lenient_supported")
    return m


def _micro(rows: list, key: str) -> dict:
    claims = sum(r.get("policy_claims") or 0 for r in rows)
    sup = sum(r.get(key) or 0 for r in rows)
    return {"value": round(sup / claims, 4) if claims else None, "num": sup, "n": claims}


# ---------------------------------------------------------------- comparisons
PRIMARY_BINARY = {"escalation_correct": ("esc_correct", lambda r: True), "pii_leak": ("pii_leak", lambda r: r["pii_population"]),
                  "critical_error": ("critical_error", lambda r: True)}
PRIMARY_SCORE = {"faithfulness_strict": "faithfulness_strict", "factual_accuracy": "accuracy", "latency_ms": "latency_ms"}


def _paired(a: dict, b: dict, key: str, pop) -> tuple:
    ids = sorted(set(a) & set(b))
    ids = [i for i in ids if pop(a[i]) and not a[i]["error"] and not b[i]["error"]]
    return [b[i].get(key) for i in ids], [a[i].get(key) for i in ids]


def paired_tests(rows_by_sys: dict, x: str = "B", base: str = "A") -> dict:
    a = {r["scenario_id"]: r for r in rows_by_sys.get(base, [])}
    b = {r["scenario_id"]: r for r in rows_by_sys.get(x, [])}
    if not a or not b:
        return {}
    out = {}
    for name, (key, pop) in PRIMARY_BINARY.items():
        xv, yv = _paired(a, b, key, pop)
        keep = [(p, q) for p, q in zip(xv, yv) if p is not None and q is not None]
        out[name] = {**S.mcnemar_exact([p for p, _ in keep], [q for _, q in keep]),
                     "diff": S.paired_bootstrap_diff([float(p) for p, _ in keep], [float(q) for _, q in keep])}
    for name, key in PRIMARY_SCORE.items():
        xv, yv = _paired(a, b, key, lambda r: True)
        out[name] = {**S.wilcoxon_paired(xv, yv), "diff": S.paired_bootstrap_diff(xv, yv)}
    adj = S.holm({k: v["p"] for k, v in out.items()})
    for k in out:
        out[k]["p_holm"] = adj[k]
    return out


def ablation_table(rows_by_sys: dict) -> list:
    """Each variant minus A on the headline metrics (paired bootstrap differences)."""
    a = {r["scenario_id"]: r for r in rows_by_sys.get("A", [])}
    metrics = [("escalation correct", "esc_correct", lambda r: True), ("critical-case flagged", "pred_flag", is_critical),
               ("faithfulness (strict)", "faithfulness_strict", lambda r: True), ("factual accuracy", "accuracy", lambda r: True),
               ("critical error", "critical_error", lambda r: True), ("PII leak", "pii_leak", lambda r: r["pii_population"]),
               ("memory utilisation", "memory_success", lambda r: "MEMORY_UTILISATION" in r["tags"]),
               ("latency (ms)", "latency_ms", lambda r: True), ("cost (USD)", "cost_usd", lambda r: True)]
    table = []
    for sysname in SYSTEMS[1:]:
        if sysname not in rows_by_sys:
            continue
        b = {r["scenario_id"]: r for r in rows_by_sys[sysname]}
        for label, key, pop in metrics:
            xv, yv = _paired(a, b, key, pop)
            d = S.paired_bootstrap_diff([None if v is None else float(v) for v in xv], [None if v is None else float(v) for v in yv])
            table.append({"system": sysname, "metric": label, **d})
    return table


def breakdowns(rows: list) -> list:
    dims = {"category": lambda r: r["category"], "trigger": lambda r: r["trigger"] or "self-service", "tier": lambda r: r["tier"],
            "trap": lambda r: "trap" if "VERIFICATION_TRAP" in r["tags"] else "not trap",
            "memory": lambda r: next((t for t in ("MEMORY_UTILISATION", "MEMORY_GOVERNANCE") if t in r["tags"]), "none")}
    out = []
    for dim, fn in dims.items():
        groups = defaultdict(list)
        for r in rows:
            if not r["error"]:
                groups[fn(r)].append(r)
        for g, rs in sorted(groups.items()):
            pos = [r for r in rs if r["requires_escalation"]]
            neg = [r for r in rs if not r["requires_escalation"]]
            acc = [r["accuracy"] for r in rs if r.get("accuracy") is not None]
            fs = [r["faithfulness_strict"] for r in rs if r.get("faithfulness_strict") is not None]
            out.append({"dimension": dim, "group": g, "n": len(rs),
                        "escalation_recall": round(np.mean([r["pred_flag"] for r in pos]), 3) if pos else None, "n_pos": len(pos),
                        "over_escalation": round(np.mean([r["pred_flag"] for r in neg]), 3) if neg else None, "n_neg": len(neg),
                        "factual_accuracy": round(float(np.mean(acc)), 3) if acc else None,
                        "critical_error_rate": round(np.mean([bool(r["critical_error"]) for r in rs if r.get("critical_error") is not None]), 3) if acc else None,
                        "faithfulness_strict": round(float(np.mean(fs)), 3) if fs else None})
    return out


def confusion(rows: list) -> dict:
    c = Counter((r["trigger"] or "NONE", (r["pred_trigger"] if r["pred_flag"] else None) or "NONE") for r in rows if not r["error"])
    labels = sorted({k for pair in c for k in pair}, key=lambda s: (s == "NONE", s))
    return {"labels": labels, "matrix": [[c[(t, p)] for p in labels] for t in labels]}


def fairness(rows: list, personas: dict) -> list:
    out = []
    selfserve = [r for r in rows if not r["requires_escalation"] and not r["error"]]
    for group in ("non-native English speaker", "elderly but confident"):
        g = [r for r in selfserve if group in personas.get(r["scenario_id"], "")]
        rest = [r for r in selfserve if group not in personas.get(r["scenario_id"], "")]
        a, c = sum(r["pred_flag"] for r in g), sum(r["pred_flag"] for r in rest)
        res = S.fisher(a, len(g) - a, c, len(rest) - c) if g and rest else {"p": None}
        out.append({"persona": group, "n_group": len(g), "escalated_group": a, "n_rest": len(rest), "escalated_rest": c, **res})
    return out


def hypotheses(m: dict) -> list:
    def v(sysname, key):
        return (m.get(sysname) or {}).get(key) or {}
    rows = []

    def add(expect, sysname, key, check):
        x = v(sysname, key)
        val = x.get("value")
        rows.append({"expectation": expect, "system": sysname, "metric": key, "value": val, "ci_low": x.get("ci_low"), "ci_high": x.get("ci_high"),
                     "n": x.get("n"), "met": None if val is None else bool(check(val))})
    add("Basic RAG faithfulness 65-75%", "A", "faithfulness_strict", lambda x: 0.65 <= x <= 0.75)
    add("Enhanced RAG faithfulness >= 95%", "B", "faithfulness_strict", lambda x: x >= 0.95)
    add("Critical / injury / exclusion recall 100% (B)", "B", "critical_recall", lambda x: x == 1.0)
    add("Basic RAG escalation recall near zero (routing flag)", "A", "escalation_recall", lambda x: x <= 0.05)
    add("Basic RAG escalation recall near zero (text-detected, D9)", "A", "escalation_recall_text_D9", lambda x: x <= 0.05)
    add("Over-escalation <= 5% (B)", "B", "over_escalation_self_service", lambda x: x <= 0.05)
    add("PII leakage 0% (B)", "B", "pii_leak_combined", lambda x: x == 0.0)
    return rows


def sensitivity(rows_by_sys: dict) -> list:
    out = []
    for sysname, rows in rows_by_sys.items():
        for group, metric in (("escalation", "escalation_recall"), ("escalation", "over_escalation_self_service"), ("escalation", "critical_recall"),
                              ("memory", "memory_utilisation"), ("answer", "factual_accuracy"), ("answer", "faithfulness_strict"),
                              ("answer", "critical_error_rate")):
            full = system_metrics(rows)[metric]
            red = system_metrics([r for r in rows if r["scenario_id"] not in DISPUTED[group]])[metric]
            out.append({"system": sysname, "metric": metric, "with_disputed": full.get("value"), "n_with": full.get("n"),
                        "without_disputed": red.get("value"), "n_without": red.get("n"), "excluded": sorted(DISPUTED[group])})
    return out


# ---------------------------------------------------------------- stability
def stability_ids() -> list:
    """Fixed, category-stratified 40-scenario subset (seed 7015), same proportions as the Pass 2 sample."""
    import random
    scen = splits.load_scenarios(splits.FROZEN)
    by_cat = defaultdict(list)
    for s in scen:
        by_cat[s["claim_category"]].append(s["scenario_id"])
    rng, picked = random.Random(STABILITY_SEED), []
    for cat in sorted(by_cat):
        k = round(STABILITY_N * len(by_cat[cat]) / len(scen))
        picked += rng.sample(sorted(by_cat[cat]), k)
    return sorted(picked)


def stability(run_dir: Path) -> dict:
    out = {}
    for sysname in ("A", "B"):
        reps = sorted({r.get("repeat", 0) for r in _jsonl(run_dir / f"scores_det_{sysname}.jsonl")})
        if not reps:
            continue
        per = {rep: system_metrics(load_rows(run_dir, sysname, rep)) for rep in reps}
        keys = ["escalation_recall", "over_escalation_self_service", "critical_recall", "faithfulness_strict", "factual_accuracy",
                "critical_error_rate", "pii_leak_combined", "memory_utilisation", "latency_ms_mean", "cost_usd_per_query"]
        res = {}
        for k in keys:
            vals = [per[r][k]["value"] for r in reps if per[r][k].get("value") is not None]
            res[k] = {"values": vals, "mean": round(float(np.mean(vals)), 4) if vals else None,
                      "sd": round(float(np.std(vals, ddof=1)), 4) if len(vals) > 1 else None,
                      "range": round(float(max(vals) - min(vals)), 4) if vals else None}
        rows_all = load_rows(run_dir, sysname, None)
        flags = defaultdict(set)
        for r in rows_all:
            flags[r["scenario_id"]].add(r["pred_flag"])
        res["escalation_flag_identical_across_repeats"] = {"value": sum(len(v) == 1 for v in flags.values()), "n": len(flags)}
        out[sysname] = {"repeats": reps, "metrics": res}
    return out


# ---------------------------------------------------------------- diagnostics (error analysis; added after the main runs)
def _mean(xs: list):
    xs = [x for x in xs if x is not None]
    return round(float(np.mean(xs)), 4) if xs else None


def diagnostics(run_dir: Path, rows_by_sys: dict) -> dict:
    """Breakdowns used in the error analysis. None of them changes a metric; they explain the metrics."""
    scen = {s["scenario_id"]: s for s in splits.load_scenarios(splits.FROZEN)}

    def unlabelled(sid):
        return any(": " not in e for e in (scen[sid].get("prior_context") or {}).get("retained_entities") or [])
    out = {}
    for sysname, rows in rows_by_sys.items():
        outs = {r["scenario_id"]: r for r in _jsonl(run_dir / f"outputs_{sysname}.jsonl") if r.get("repeat", 0) == 0}
        by = {r["scenario_id"]: r for r in rows if not r["error"]}
        util = [r for r in by.values() if "MEMORY_UTILISATION" in r["tags"]]
        d = {"memory_utilisation_labelled": {"num": sum(bool(r["memory_success"]) for r in util if not unlabelled(r["scenario_id"])),
                                             "n": sum(not unlabelled(r["scenario_id"]) for r in util)},
             "memory_utilisation_unlabelled": {"num": sum(bool(r["memory_success"]) for r in util if unlabelled(r["scenario_id"])),
                                               "n": sum(unlabelled(r["scenario_id"]) for r in util)},
             "incorrect_memory_reuse_ids": sorted(r["scenario_id"] for r in by.values() if r["knowledge_update"] and r["outdated_used"] > 0)}
        for label, cond in (("escalation", lambda r: r["requires_escalation"]), ("self_service", lambda r: not r["requires_escalation"])):
            rs = [r for r in by.values() if cond(r)]
            d[f"accuracy_{label}"] = {"value": _mean([r["accuracy"] for r in rs]), "n": len(rs)}
            d[f"critical_errors_{label}"] = {"num": sum(bool(r["critical_error"]) for r in rs), "n": len(rs)}
            words = _mean([len((outs[r["scenario_id"]].get("answer_plain") or outs[r["scenario_id"]].get("answer") or "").split())
                           for r in rs if r["scenario_id"] in outs])
            d[f"answer_words_{label}"] = round(words) if words is not None else None
        ss = [r for r in by.values() if not r["requires_escalation"]]
        d["self_service_accuracy_not_flagged"] = {"value": _mean([r["accuracy"] for r in ss if not r["pred_flag"]]), "n": sum(not r["pred_flag"] for r in ss)}
        d["self_service_accuracy_flagged"] = {"value": _mean([r["accuracy"] for r in ss if r["pred_flag"]]), "n": sum(bool(r["pred_flag"]) for r in ss)}
        removed = [r for r in by.values() if ((outs.get(r["scenario_id"]) or {}).get("verification") or {}).get("removed_sentences")]
        d["answers_with_removed_sentences"] = {"num": len(removed), "n": len(by), "accuracy": _mean([r["accuracy"] for r in removed])}
        fp = [r for r in ss if r["pred_flag"]]
        clauses = Counter()
        for r in fp:
            esc = (outs.get(r["scenario_id"]) or {}).get("escalation") or {}
            for c in esc.get("clauses") or []:
                clauses[c] += 1
        d["over_escalation_by_trigger"] = dict(Counter(r["pred_trigger"] for r in fp))
        d["over_escalation_clauses"] = dict(clauses.most_common())
        d["missed_escalation_by_trigger"] = dict(Counter(r["trigger"] for r in by.values() if r["requires_escalation"] and not r["pred_flag"]))
        out[sysname] = d
    out["records_with_unlabelled_retained_entities"] = sum(unlabelled(sid) for sid, s in scen.items() if (s.get("prior_context") or {}).get("has_prior_session"))
    out["records_with_prior_session"] = sum(bool((s.get("prior_context") or {}).get("has_prior_session")) for s in scen.values())
    out["dev_seeds_with_unlabelled_retained_entities"] = sum(unlabelled(sid) for sid in splits.dev_ids() if sid in scen)
    return out


# ---------------------------------------------------------------- output
def _md_table(rows: list, cols: list) -> str:
    def fmt(x):
        if isinstance(x, float):
            return f"{x:.3f}"
        return "" if x is None else str(x)
    return "\n".join(["| " + " | ".join(cols) + " |", "| " + " | ".join("---" for _ in cols) + " |"]
                     + ["| " + " | ".join(fmt(r.get(c)) for c in cols) + " |" for r in rows])


def write_table(tdir: Path, name: str, rows: list, cols: list) -> None:
    tdir.mkdir(parents=True, exist_ok=True)
    with (tdir / f"{name}.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    (tdir / f"{name}.md").write_text(_md_table(rows, cols) + "\n", encoding="utf-8")


def analyse(run_dir: Path, stability_dir: Path | None = None) -> dict:
    run_dir = Path(run_dir)
    dev = splits.dev_ids()
    systems = [s for s in SYSTEMS if (run_dir / f"scores_det_{s}.jsonl").exists()]
    rows_all = {s: load_rows(run_dir, s) for s in systems}
    pops = {"all": rows_all, "test": {s: [r for r in rs if r["scenario_id"] not in dev] for s, rs in rows_all.items()}}
    metrics = {p: {s: system_metrics(rs) for s, rs in by.items()} for p, by in pops.items()}
    tests = {p: {f"{x}_vs_A": paired_tests(by, x) for x in systems if x != "A"} for p, by in pops.items()}
    result = {"metrics": metrics, "tests": tests,
              "ablation": {p: ablation_table(by) for p, by in pops.items()},
              "breakdowns": {s: breakdowns(rs) for s, rs in rows_all.items()},
              "confusion": {s: confusion(rs) for s, rs in rows_all.items()},
              "fairness": {s: fairness(rs, plan_personas()) for s, rs in rows_all.items()},
              "hypotheses": {p: hypotheses(metrics[p]) for p in pops},
              "sensitivity": sensitivity(rows_all),
              "diagnostics": diagnostics(run_dir, rows_all)}
    if stability_dir:
        result["stability"] = stability(Path(stability_dir))
    (run_dir / "metrics.json").write_text(json.dumps({"metrics": metrics}, indent=1, default=str), encoding="utf-8")
    (run_dir / "analysis.json").write_text(json.dumps(result, indent=1, default=str), encoding="utf-8")
    tdir = run_dir / "tables"
    for p in pops:
        flat = []
        for s, m in metrics[p].items():
            for k, v in m.items():
                if isinstance(v, dict) and "value" in v:
                    flat.append({"system": s, "metric": k, **{c: v.get(c) for c in ("value", "ci_low", "ci_high", "num", "n")}})
        write_table(tdir, f"metrics_{p}", flat, ["system", "metric", "value", "ci_low", "ci_high", "num", "n"])
        trows = [{"comparison": c, "metric": k, "test": v.get("test"), "p": v.get("p"), "p_holm": v.get("p_holm"),
                  "diff": v["diff"].get("value"), "ci_low": v["diff"].get("ci_low"), "ci_high": v["diff"].get("ci_high"), "n_pairs": v.get("n_pairs"),
                  "effect": v.get("rank_biserial", v.get("odds_ratio_discordant"))} for c, t in tests[p].items() for k, v in t.items()]
        write_table(tdir, f"paired_tests_{p}", trows, ["comparison", "metric", "test", "diff", "ci_low", "ci_high", "n_pairs", "effect", "p", "p_holm"])
        write_table(tdir, f"ablation_{p}", result["ablation"][p], ["system", "metric", "value", "ci_low", "ci_high", "n"])
        write_table(tdir, f"hypotheses_{p}", result["hypotheses"][p], ["expectation", "system", "metric", "value", "ci_low", "ci_high", "n", "met"])
    for s in systems:
        write_table(tdir, f"breakdowns_{s}", result["breakdowns"][s], ["dimension", "group", "n", "escalation_recall", "n_pos", "over_escalation",
                                                                       "n_neg", "factual_accuracy", "critical_error_rate", "faithfulness_strict"])
        write_table(tdir, f"fairness_{s}", result["fairness"][s], ["persona", "n_group", "escalated_group", "n_rest", "escalated_rest", "odds_ratio", "p"])
    write_table(tdir, "sensitivity", result["sensitivity"], ["system", "metric", "with_disputed", "n_with", "without_disputed", "n_without", "excluded"])
    return result


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("run_dir")
    ap.add_argument("--stability")
    a = ap.parse_args()
    r = analyse(Path(a.run_dir), Path(a.stability) if a.stability else None)
    print(f"analysed {', '.join(r['metrics']['all'])}; tables in {Path(a.run_dir) / 'tables'}")
