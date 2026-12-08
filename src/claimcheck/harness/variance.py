"""Run-to-run variance of the frozen systems (final brief C6), from logged outputs only.

  uv run python -m claimcheck.harness.variance results/<main> results/<stab> results/<control>

Runs used:
- **A and B on the fixed 40-scenario stability subset:** the three stability repeats plus the main run's record, so 4 runs.
- **B on the 60 prior-session scenarios:** the main run and the D62 control, so 2 runs.

Per metric: the flip rate, which is the share of scenarios whose outcome is not the same in every run. Binary outcomes:
escalation flag, escalation correct, critical error, memory success, PII leak. For the scores (factual accuracy, strict
faithfulness): the share of scenarios that differ, and the mean within-scenario SD.

Per stage (which SUT call drives the variation), the share of scenarios whose logged stage output is identical in every run:
- memory entities (store, deterministic) and governed summary (SUT call);
- retrieved clauses (deterministic);
- risk signals (SUT call) and the rule decision built from them (flag, trigger, rules);
- post-draft action;
- first draft (SUT call), verifier result (removed sentences; SUT calls), and the final answer.

**Attribution:**
- for each escalation-flag flip, whether the pre-draft rule decision differed, or only the post-draft check;
- for each memory-success flip, whether the governed summary differed.

Writes reports/variance_v1.md and .json.
"""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

from claimcheck.harness.analysis import _jsonl, load_rows
from claimcheck.paths import ROOT

OUT = ROOT / "reports" / "variance_v1"
READING = "## Reading (hand-written"
BINARY = {"escalation flag": ("pred_flag", lambda r: True), "escalation correct": ("esc_correct", lambda r: True),
          "critical error": ("critical_error", lambda r: True), "memory success": ("memory_success", lambda r: "MEMORY_UTILISATION" in r["tags"]),
          "PII leak": ("pii_leak", lambda r: r["pii_population"])}
SCORES = {"factual accuracy": "accuracy", "faithfulness (strict)": "faithfulness_strict"}


def _summary(rec):
    return [e for e in (rec.get("memory") or {}).get("read") or [] if str(e).startswith("summary:")]


def _entities(rec):
    return [e for e in (rec.get("memory") or {}).get("read") or [] if not str(e).startswith("summary:")]


STAGES = {
    "memory entities (store)": _entities,
    "governed summary (SUT)": _summary,
    "retrieved clauses": lambda r: [c.get("clause_id") for c in r.get("retrieval") or []],
    "risk signals (SUT)": lambda r: ((r.get("escalation") or {}).get("pre") or {}).get("signals"),
    "rule decision from signals": lambda r: {k: ((r.get("escalation") or {}).get("pre") or {}).get(k) for k in ("flag", "trigger", "rules_fired")},
    "post-draft action": lambda r: ((r.get("escalation") or {}).get("post") or {}).get("action"),
    "first draft (SUT)": lambda r: (r.get("drafts") or [r.get("answer")])[0],
    "verifier removals (SUT)": lambda r: ((r.get("verification") or {}).get("removed_sentences")),
    "final answer": lambda r: r.get("answer"),
}


def runs_rows(sources: list, system: str, ids: set) -> list:
    """sources: [(run_dir, repeat)] -> list of {scenario_id: combined row} per run."""
    return [{r["scenario_id"]: r for r in load_rows(Path(d), system, rep) if r["scenario_id"] in ids and not r["error"]} for d, rep in sources]


def runs_outputs(sources: list, system: str, ids: set) -> list:
    out = []
    for d, rep in sources:
        out.append({r["scenario_id"]: r for r in _jsonl(Path(d) / f"outputs_{system}.jsonl")
                    if r["scenario_id"] in ids and r.get("repeat", 0) == rep and not r.get("error")})
    return out


def flips(runs: list) -> dict:
    common = sorted(set.intersection(*(set(r) for r in runs)))
    res = {}
    for name, (key, pop) in BINARY.items():
        vals = {i: [r[i].get(key) for r in runs] for i in common if pop(runs[0][i])}
        vals = {i: v for i, v in vals.items() if all(x is not None for x in v)}
        flipped = sorted(i for i, v in vals.items() if len(set(map(bool, v))) > 1)
        res[name] = {"n": len(vals), "flipped": len(flipped), "rate": len(flipped) / len(vals) if vals else None, "ids": flipped}
    for name, key in SCORES.items():
        vals = {i: [r[i].get(key) for r in runs] for i in common}
        vals = {i: v for i, v in vals.items() if all(x is not None for x in v)}
        differ = [i for i, v in vals.items() if len(set(round(x, 6) for x in v)) > 1]
        res[name] = {"n": len(vals), "differ": len(differ), "rate": len(differ) / len(vals) if vals else None,
                     "mean_within_sd": float(np.mean([np.std(v, ddof=1) for v in vals.values()])) if vals and len(runs) > 1 else None}
    return res


A_STAGES = ("retrieved clauses", "first draft (SUT)", "final answer")   # System A has no memory store, risk or verifier stage


def stage_identity(outs: list, system: str = "B") -> dict:
    """Identical-in-every-run share per stage, over the scenarios where the stage produced something in some run."""
    common = sorted(set.intersection(*(set(o) for o in outs)))
    res = {}
    for name, f in STAGES.items():
        if system == "A" and name not in A_STAGES:
            continue
        ids = [i for i in common if any(f(o[i]) for o in outs)] if name in ("governed summary (SUT)", "memory entities (store)") else common
        same = [i for i in ids if all(f(o[i]) == f(outs[0][i]) for o in outs[1:])]
        res[name] = {"n": len(ids), "identical": len(same), "rate": len(same) / len(ids) if ids else None}
    return res


def attribution(outs: list, fl: dict) -> dict:
    esc = fl["escalation flag"]["ids"]
    pre_diff = [i for i in esc if len({json.dumps(STAGES["rule decision from signals"](o[i]), sort_keys=True) for o in outs}) > 1]
    mem = fl["memory success"]["ids"]
    summ_diff = [i for i in mem if len({json.dumps(_summary(o[i])) for o in outs}) > 1]
    return {"escalation_flag_flips": len(esc), "with_pre_draft_rule_decision_differing": len(pre_diff),
            "only_post_draft_check_differing": len(esc) - len(pre_diff),
            "memory_success_flips": len(mem), "with_governed_summary_differing": len(summ_diff), "ids": {"esc": esc, "mem": mem}}


def analyse(main: Path, stab: Path, control: Path | None) -> dict:
    stab_ids = {r["scenario_id"] for r in _jsonl(Path(stab) / "outputs_B.jsonl")}
    res = {"main": Path(main).name, "stability": Path(stab).name, "control": Path(control).name if control else None, "sets": {}}
    for system in ("A", "B"):
        src = [(stab, 0), (stab, 1), (stab, 2), (main, 0)]
        rows, outs = runs_rows(src, system, stab_ids), runs_outputs(src, system, stab_ids)
        fl = flips(rows)
        entry = {"runs": 4, "scenarios": len(stab_ids), "flips": fl, "stages": stage_identity(outs, system)}
        if system == "B":
            entry["attribution"] = attribution(outs, fl)
        res["sets"][f"{system}, stability subset (3 repeats + main run)"] = entry
    if control:
        ids = {r["scenario_id"] for r in _jsonl(Path(control) / "outputs_B.jsonl")}
        src = [(main, 0), (control, 0)]
        rows, outs = runs_rows(src, "B", ids), runs_outputs(src, "B", ids)
        fl = flips(rows)
        res["sets"]["B, 60 prior-session scenarios (main run + D62 control)"] = {"runs": 2, "scenarios": len(ids), "flips": fl,
                                                                               "stages": stage_identity(outs), "attribution": attribution(outs, fl)}
    return res


def _pct(x):
    return "n/a" if x is None else f"{100 * x:.0f}%"


def write(res: dict, out: Path = OUT) -> None:
    out.with_suffix(".json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    L = ["# Run-to-run variance of the frozen systems (final brief C6)", "",
         f"From logged outputs only: main run `{res['main']}`, stability run `{res['stability']}`, control `{res['control']}`. "
         "Same SUT host, temperature 0, seed 7005, cache off throughout.", ""]
    for name, e in res["sets"].items():
        L += [f"## {name}", "", f"{e['runs']} runs of {e['scenarios']} scenarios.", "",
              "| Metric | Scenarios | Not the same in every run | Rate |", "| --- | --- | --- | --- |"]
        for m, f in e["flips"].items():
            k = f.get("flipped", f.get("differ"))
            extra = f" (mean within-scenario SD {f['mean_within_sd']:.3f})" if f.get("mean_within_sd") is not None else ""
            L.append(f"| {m} | {f['n']} | {k} | {_pct(f['rate'])}{extra} |")
        L += ["", "| Stage | Identical in every run | Rate |", "| --- | --- | --- |"]
        L += [f"| {s} | {v['identical']}/{v['n']} | {_pct(v['rate'])} |" for s, v in e["stages"].items()]
        if e.get("attribution"):
            a = e["attribution"]
            L += ["", f"Attribution: of {a['escalation_flag_flips']} escalation-flag flips, {a['with_pre_draft_rule_decision_differing']} had a different "
                  f"pre-draft rule decision (risk signals) and {a['only_post_draft_check_differing']} differed only in the post-draft check. "
                  f"Of {a['memory_success_flips']} memory-success flips, {a['with_governed_summary_differing']} had a different governed summary."]
        L.append("")
    md = out.with_suffix(".md")
    prev = md.read_text(encoding="utf-8") if md.exists() else ""
    keep = prev[prev.index(READING):] if READING in prev else ""   # the hand-written reading survives regeneration
    md.write_text("\n".join(L) + ("\n" + keep if keep else ""), encoding="utf-8")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("main")
    ap.add_argument("stab")
    ap.add_argument("control", nargs="?")
    a = ap.parse_args()
    r = analyse(Path(a.main), Path(a.stab), Path(a.control) if a.control else None)
    write(r)
    print(f"wrote {OUT.with_suffix('.md').relative_to(ROOT)}")
