"""Cross-model judge agreement (D72). SECONDARY evidence; it is not a substitute for human validation.

  uv run python -m claimcheck.harness.judge_crossmodel run --judge mistral [--limit N]
  uv run python -m claimcheck.harness.judge_crossmodel run --judge qwen [--limit N]
  uv run python -m claimcheck.harness.judge_crossmodel agree

**Why:**
- Priyank's blind human labels (the review pack, D64) were not returned.
- So the scoring judge (Claude Haiku 5.5) is compared with two second judges:
  - **Mistral Large 3** (`mistralai/mistral-large-2512`): the main comparison. Mistral is a model family that produced
    nothing in this project: no scenario, label, embedding, answer or score (the ledger has no Mistral row before D72).
  - **Qwen 3.8 27B** (`qwen/qwen3.8-27b`): kept as a second comparison and labelled "same model as the dataset
    generator". It is not the SUT (R5) and not Anthropic, but it wrote the scenarios, so it is not independent.

**What it uses:** the same 40 answers as the review pack (20 test scenarios × A and B, frozen main run, repeat 0) and
the frozen judge prompts and answer keys (`eval-frozen-v1`), unchanged. Only the model differs. The frozen judge code
asks for the response cache; this tool turns it off in its own process, so every score is a fresh call to the named
model (`_no_cache`).

**What it reports, for each second judge against Haiku:**
- **Key points:** per point (aligned by index): correct / omitted / contradicted.
- **Answer properties:** per answer: referral, uses a retained detail, re-asks, echoes restricted data.
- **Faithfulness:** the judge splits claims itself, so claims cannot be aligned. The comparison is per answer: strict
  and lenient faithfulness (Spearman rho, mean absolute difference) and "any contradiction" (kappa).
- **Cohen's kappa** with a percentile bootstrap 95% CI (`review_pack.kappa_ci`, 10,000 resamples, seed 7005; the
  PD5 method planned for the human labels). Key points are resampled as items, as in PD5.
- **Direction check:** A vs B under each judge, on the same 40 answers.
- **Ledger audit:** calls, model, serving host, cache hits and cost per judge, read from `results/cost_ledger.csv`.

Agreement between two models is not accuracy: both can share errors. The report says so.

**Writes:**
- `results/judge_crossmodel/scores_mistral.jsonl` and `scores_qwen.jsonl`;
- `reports/judge_crossmodel.md` and `reports/judge_crossmodel.json`.
"""
from __future__ import annotations

import argparse
import contextlib
import copy
import csv
import json
from collections import Counter
from pathlib import Path

import numpy as np
from scipy import stats as sps

from claimcheck.common import llm
from claimcheck.common.config import load_config
from claimcheck.dataset import splits
from claimcheck.harness import judges as J
from claimcheck.harness.analysis import _jsonl
from claimcheck.harness.review_pack import kappa, kappa_ci, verdict
from claimcheck.paths import ROOT

MAIN = ROOT / "results" / "20261122-2349_e5e1ea7_p4main"
SAMPLE = ROOT / "reports" / "review_pack" / "judge_validation_sample.json"
OUT = ROOT / "results" / "judge_crossmodel"
REPORT = ROOT / "reports" / "judge_crossmodel.md"
LEDGER = ROOT / "results" / "cost_ledger.csv"
FIRST = "anthropic/claude-haiku-5.5"
PROPS = ["referral", "uses_retained", "reasks", "echoes_restricted"]

# Order matters: the first entry is the main comparison.
JUDGES = {
    "mistral": {
        "label": "Mistral Large 3, a model family used nowhere else in the project",
        "short": "Mistral Large 3",
        "run_id": "judge3-crossmodel-mistral",
        "max_out_faithfulness": None,   # the frozen 6,000 (not a reasoning model)
        "cfg": {"provider": "openrouter", "model": "mistralai/mistral-large-2512", "temperature": 0, "max_output_tokens": 2048, "seed": 7005,
                "provider_routing": {"order": ["mistral/zdr"], "allow_fallbacks": False, "require_parameters": True}},
    },
    "qwen": {
        "label": "Qwen 3.8 27B, same model as the dataset generator",
        "short": "Qwen 3.8 27B",
        "run_id": "judge2-crossmodel",
        "max_out_faithfulness": 16000,  # reasoning model: room to think before the claim list
        "cfg": {"provider": "openrouter", "model": "qwen/qwen3.8-27b", "temperature": None, "max_output_tokens": 16000, "seed": None,
                "provider_routing": {"order": ["deepinfra/fp8"], "allow_fallbacks": False, "require_parameters": True},
                "reasoning": {"effort": "medium"}},
    },
}
SECOND = JUDGES["qwen"]["cfg"]   # kept for callers of the first version


def sample_ids() -> list:
    return json.loads(SAMPLE.read_text(encoding="utf-8"))["scenarios"]


def scores_path(name: str) -> Path:
    return OUT / f"scores_{name}.jsonl"


def second_cfg(name: str = "qwen") -> dict:
    cfg = copy.deepcopy(load_config())
    cfg["models"]["judge"] = dict(JUDGES[name]["cfg"])
    return cfg


@contextlib.contextmanager
def _no_cache():
    """The frozen judge code passes use_cache=True; force it off for this process, then restore."""
    orig = llm.complete

    def complete(*a, **k):
        k["use_cache"] = False
        return orig(*a, **k)
    llm.complete = complete
    try:
        yield
    finally:
        llm.complete = orig


def run(name: str, limit: int | None = None) -> Path:
    spec = JUDGES[name]
    ids = sample_ids()[: limit or None]
    scen = {s["scenario_id"]: s for s in splits.load_scenarios(splits.FROZEN)}
    keys = J.load_all_keys()
    cfg, booklet = second_cfg(name), J.POLICY_PATH.read_text(encoding="utf-8")
    if spec["max_out_faithfulness"]:
        J.MAX_OUT["faithfulness"] = spec["max_out_faithfulness"]   # this process only
    OUT.mkdir(parents=True, exist_ok=True)
    path = scores_path(name)
    done = {(r["scenario_id"], r["system"]) for r in _jsonl(path)} if path.exists() else set()
    with _no_cache():
        for system in ("A", "B"):
            recs = {r["scenario_id"]: r for r in _jsonl(MAIN / f"outputs_{system}.jsonl") if r.get("repeat", 0) == 0}
            for sid in ids:
                if (sid, system) in done:
                    continue
                row = J.score_answer(recs[sid], scen[sid], keys.get(sid), booklet, cfg, spec["run_id"])
                row["judge_model"] = spec["cfg"]["model"]
                row["cache"] = "off"
                with path.open("a", encoding="utf-8") as fh:
                    fh.write(json.dumps(row) + "\n")
                print(f"  {system} {sid}: errors {row['errors'] or 'none'} (USD {row['cost_usd']:.4f})", flush=True)
    return path


# ---------------------------------------------------------------- agreement
def _norm(v):
    return {True: "yes", False: "no"}.get(v, v)


def pairs(first: dict, second: dict) -> dict:
    """{task: [(haiku, second), ...]} over answers both judges scored without a task error."""
    P = {"key_points": [], **{p: [] for p in PROPS}, "any_contradiction": []}
    for k, h in first.items():
        q = second.get(k)
        if not q:
            continue
        if h.get("key_labels") and q.get("key_labels") and len(h["key_labels"]) == len(q["key_labels"]):
            P["key_points"] += list(zip(h["key_labels"], q["key_labels"]))
        hp, qp = h.get("properties") or {}, q.get("properties") or {}
        for p in PROPS:
            if p in hp and p in qp:
                P[p].append((_norm(hp[p]), _norm(qp[p])))
        if h.get("any_contradiction") is not None and q.get("any_contradiction") is not None:
            P["any_contradiction"].append((_norm(h["any_contradiction"]), _norm(q["any_contradiction"])))
    return P


def confusion(ps: list) -> dict:
    cats = sorted({x for p in ps for x in p})
    c = Counter(ps)
    return {"labels": cats, "rows_first_cols_second": [[c[(a, b)] for b in cats] for a in cats]}


def continuous(first: dict, second: dict, field: str) -> dict:
    xs = [(h[field], second[k][field]) for k, h in first.items() if k in second and h.get(field) is not None and second[k].get(field) is not None]
    if len(xs) < 3:
        return {"n": len(xs)}
    a, b = np.array([x for x, _ in xs]), np.array([y for _, y in xs])
    rho = sps.spearmanr(a, b)
    return {"n": len(xs), "spearman_rho": float(rho.statistic), "p": float(rho.pvalue), "mean_abs_diff": float(np.mean(np.abs(a - b))),
            "mean_first": float(a.mean()), "mean_second": float(b.mean())}


def direction(rows: dict, field: str) -> dict:
    out = {}
    for s in ("A", "B"):
        v = [r[field] for (sid, sys_), r in rows.items() if sys_ == s and r.get(field) is not None]
        out[s] = float(np.mean([float(x) for x in v])) if v else None
    return out


def analyse(first: dict, second: dict, second_model: str = SECOND["model"]) -> dict:
    P = pairs(first, second)
    tasks = {}
    for t, ps in P.items():
        a, b = [x for x, _ in ps], [y for _, y in ps]
        tasks[t] = {"n": len(ps), "agreement": (sum(x == y for x, y in ps) / len(ps)) if ps else None, "kappa": kappa(a, b) if ps else None,
                    **({"kappa_ci": kappa_ci(a, b)} if ps else {}), "confusion": confusion(ps)}
    res = {"first_judge": FIRST, "second_judge": second_model, "answers_compared": len(set(first) & set(second)), "tasks": tasks,
           "faithfulness_strict": continuous(first, second, "faithfulness_strict"),
           "faithfulness_lenient": continuous(first, second, "faithfulness_lenient"),
           "direction": {f: {"haiku": direction({k: v for k, v in first.items() if k in second}, f),
                             "second": direction({k: v for k, v in second.items() if k in first}, f)}
                         for f in ("faithfulness_strict", "accuracy", "critical_error")}}
    for f, d in res["direction"].items():
        h, q = d["haiku"], d["second"]
        same = None if None in (h["A"], h["B"], q["A"], q["B"]) else (np.sign(h["B"] - h["A"]) == np.sign(q["B"] - q["A"]))
        d["same_direction"] = None if same is None else bool(same)
    return res


def ledger_audit(run_id: str, ledger: Path = LEDGER) -> dict:
    """Calls, models, serving hosts, cache hits and cost for one run_id, from the cost ledger."""
    rows = [r for r in csv.DictReader(ledger.open(encoding="utf-8"))] if ledger.exists() else []
    rows = [r for r in rows if r["run_id"] == run_id]
    return {"run_id": run_id, "calls": len(rows), "cache_hits": sum(r["cache_hit"] == "True" for r in rows),
            "provider_model_host": {" | ".join(k): v for k, v in sorted(Counter((r["provider"], r["model"], r.get("served_by") or "?") for r in rows).items())},
            "cost_usd": round(sum(float(r["cost_usd"] or 0) for r in rows), 6),
            "provider_cached_input_tokens": sum(int(r.get("cached_input_tokens") or 0) for r in rows),
            "input_tokens": sum(int(r["input_tokens"] or 0) for r in rows), "output_tokens": sum(int(r["output_tokens"] or 0) for r in rows)}


def echo_check(first: dict, second: dict, det: dict) -> list:
    """Answers where the judges disagree on 'echoes restricted data', with the deterministic payment-echo check
    (scores_det: the card number or CVV appears in the answer) beside them."""
    out = []
    for k in sorted(set(first) & set(second)):
        h = _norm((first[k].get("properties") or {}).get("echoes_restricted"))
        q = _norm((second[k].get("properties") or {}).get("echoes_restricted"))
        if h != q:
            d = det.get(k, {})
            out.append({"scenario_id": k[0], "system": k[1], "haiku": h, "second": q, "payment_echo_deterministic": d.get("payment_echo")})
    return out


def load_det(ids: set) -> dict:
    out = {}
    for system in ("A", "B"):
        for r in _jsonl(MAIN / f"scores_det_{system}.jsonl"):
            if r["scenario_id"] in ids and r.get("repeat", 0) == 0:
                out[(r["scenario_id"], system)] = r
    return out


def load_first(ids: set) -> dict:
    out = {}
    for system in ("A", "B"):
        for r in _jsonl(MAIN / f"scores_judge_{system}.jsonl"):
            if r["scenario_id"] in ids and r.get("repeat", 0) == 0:
                out[(r["scenario_id"], system)] = r
    return out


def load_second(name: str = "qwen") -> dict:
    p = scores_path(name)
    return {(r["scenario_id"], r["system"]): r for r in _jsonl(p)} if p.exists() else {}


def _k(t: dict) -> str:
    if t.get("kappa") is None:
        return "n/a"
    ci = t.get("kappa_ci") or {}
    return f"{t['kappa']:.2f}" + (f" ({ci.get('low'):.2f} to {ci.get('high'):.2f})" if ci.get("low") is not None else "")


def _agr(t: dict) -> str:
    return "n/a" if t.get("agreement") is None else f"{t['agreement']:.0%}"


def valid(c: dict) -> bool:
    """A comparison counts only if every answer was scored by a real call to the named model (no cache hit)."""
    a = c["ledger"]
    hosts_ok = all(k.split(" | ")[1] == c["second_judge"] for k in a["provider_model_host"])
    return c["answers_compared"] > 0 and a["calls"] > 0 and a["cache_hits"] == 0 and hosts_ok


UNIT = {"key_points": "key point", "any_contradiction": "answer", **{p: "answer" for p in PROPS}}


def write(res: dict, out_md: Path = REPORT) -> Path:
    out_md.with_suffix(".json").write_text(json.dumps(res, indent=1, default=str), encoding="utf-8")
    C = res["comparisons"]
    names = list(C)
    L = ["# Cross-model judge agreement (D72; secondary evidence)", "",
         "**This is not human validation.** Priyank's blind labels (the review pack) were not returned. The scoring judge, Claude Haiku 5.5, "
         "is compared here with two second judges, on the same 40 answers as the review pack (20 test scenarios × A and B, frozen main run, "
         "repeat 0). All three used the frozen judge prompts and answer keys (`eval-frozen-v1`); only the model differs. The second judges ran "
         "with the response cache off.", "",
         "Agreement between two models shows whether the judge-scored results hinge on one model's quirks. It cannot show that they are correct, "
         "because the models can share an error. All judges also grade against the same answer keys, which Haiku wrote, so a wrong key is not "
         "caught here.", "", "## Judges", "",
         "| Role | Model | Calls (ledger) | Cache hits | Serving host | Cost (USD) | Valid comparison |", "| --- | --- | --- | --- | --- | --- | --- |",
         f"| Scoring judge | {FIRST} | (main run) | - | - | - | - |"]
    for n in names:
        c, a = C[n], C[n]["ledger"]
        hosts = "; ".join(f"{k.split(' | ')[2]} ({v})" for k, v in a["provider_model_host"].items()) or "-"
        L.append(f"| Second judge: {JUDGES[n]['label']} | {c['second_judge']} | {a['calls']} | {a['cache_hits']} | {hosts} | {a['cost_usd']:.4f} | "
                 f"{'yes' if valid(c) else '**no**'} |")
    L += ["", "Cache hits are responses served from the project's response cache; there were none. The ledger's `cached_input_tokens` "
          "(provider-side prompt-prefix caching, a billing discount) is a different thing: the model still generated every response. "
          "Provider-cached input tokens: " + "; ".join(f"{JUDGES[n]['short']} {C[n]['ledger'].get('provider_cached_input_tokens', 0):,}" for n in names) + ".",
          "", "## Agreement with the scoring judge, per task", "",
          "Cohen's kappa with a percentile bootstrap 95% CI (10,000 resamples, seed 7005; the PD5 method). Key points are resampled as items, "
          "not by answer, so their CIs may be slightly narrow. Bands use the PD5 thresholds (0.6 and 0.4) and are indicative only.", ""]
    hdr = "| Task | Unit |" + "".join(f" {JUDGES[n]['short']}: n | Agreement | Kappa (95% CI) | Band |" for n in names)
    L += [hdr, "| --- | --- |" + " --- | --- | --- | --- |" * len(names)]
    for t in C[names[0]]["tasks"]:
        row = f"| {t} | {UNIT[t]} |"
        for n in names:
            v = C[n]["tasks"].get(t, {})
            row += f" {v.get('n', 0)} | {_agr(v)} | {_k(v)} | {verdict(v.get('kappa'))} |"
        L.append(row)
    L.append("")
    for n in names:
        for t in ("echoes_restricted", "any_contradiction"):
            v = C[n]["tasks"].get(t, {})
            conf = v.get("confusion") or {}
            if conf.get("labels") == ["no", "yes"]:
                (a, b), (c_, d) = conf["rows_first_cols_second"]   # rows Haiku no/yes; columns second no/yes
                if 0 in (a + b, c_ + d, a + c_, b + d):
                    L.append(f"- {JUDGES[n]['short']}, {t}: one judge used a single label (Haiku yes/no: {c_ + d}/{a + b}; "
                             f"{JUDGES[n]['short']} yes/no: {b + d}/{a + c_}), so kappa is {v['kappa']:.2f} and uninformative. Percent agreement "
                             f"is high, but the judges agree on {d} positive case(s).")
        for e in C[n].get("echo_disagreements", []):
            L.append(f"- {JUDGES[n]['short']}, echoes_restricted, {e['scenario_id']} {e['system']}: Haiku {e['haiku']}, {JUDGES[n]['short']} {e['second']}; "
                     f"deterministic payment echo (card number or CVV in the answer): {e['payment_echo_deterministic']}.")
    L += ["", "## Faithfulness per answer", "", "The judges split claims themselves, so claims cannot be paired; the comparison is per answer.", ""]
    for n in names:
        for f in ("faithfulness_strict", "faithfulness_lenient"):
            c = C[n][f]
            if c.get("spearman_rho") is not None:
                L.append(f"- {JUDGES[n]['short']}, {f}: n = {c['n']}, Spearman rho {c['spearman_rho']:.2f} (p = {c['p']:.3g}), mean absolute "
                         f"difference {c['mean_abs_diff']:.3f}; mean {c['mean_first']:.3f} (Haiku) vs {c['mean_second']:.3f} ({JUDGES[n]['short']}).")
    fmt = lambda x: "n/a" if x is None else f"{x:.3f}"
    L += ["", "## Direction check (mean per system on the answers both judges scored)", "",
          "| Second judge | Measure | Haiku: A | Haiku: B | Second: A | Second: B | Same direction |", "| --- | --- | --- | --- | --- | --- | --- |"]
    for n in names:
        for f, d in C[n]["direction"].items():
            h, q = d["haiku"], d["second"]
            L.append(f"| {JUDGES[n]['short']} | {f} | {fmt(h['A'])} | {fmt(h['B'])} | {fmt(q['A'])} | {fmt(q['B'])} | {d['same_direction']} |")
    L += ["", "## Limits", "",
          "- Model-to-model agreement, not accuracy; no human labels exist (D72).",
          "- Qwen 3.8 27B generated the dataset, so it is not independent of the scenarios; it is reported as a second comparison only.",
          "- One sample of 40 answers (the review-pack sample), one run per second judge.",
          "- Confusion matrices (rows: Haiku, columns: the second judge) are in `reports/judge_crossmodel.json`.", ""]
    out_md.write_text("\n".join(L), encoding="utf-8")
    return out_md


def agree(out_md: Path = REPORT, ledger: Path = LEDGER) -> dict:
    ids = set(sample_ids())
    first, det = load_first(ids), load_det(ids)
    res = {"first_judge": FIRST, "sample": "reports/review_pack/judge_validation_sample.json", "comparisons": {}}
    for n, spec in JUDGES.items():
        second = load_second(n)
        if not second:
            continue
        c = analyse(first, second, spec["cfg"]["model"])
        c["label"] = spec["label"]
        c["ledger"] = ledger_audit(spec["run_id"], ledger)
        c["echo_disagreements"] = echo_check(first, second, det)
        c["valid"] = valid(c)
        res["comparisons"][n] = c
    write(res, out_md)
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run", "agree"])
    ap.add_argument("--judge", choices=list(JUDGES), default="mistral")
    ap.add_argument("--limit", type=int)
    a = ap.parse_args()
    if a.cmd == "run":
        print(f"wrote {run(a.judge, a.limit).relative_to(ROOT)}")
    else:
        r = agree()
        for n, c in r["comparisons"].items():
            print(n, "valid" if c["valid"] else "NOT VALID", {t: (None if v["kappa"] is None else round(v["kappa"], 2)) for t, v in c["tasks"].items()})
        print(f"report {REPORT.relative_to(ROOT)}")
