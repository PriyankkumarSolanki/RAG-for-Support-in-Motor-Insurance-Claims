"""Escalation error analysis of the frozen System B (final brief C4): every missed escalation and over-escalation.

  uv run python -m claimcheck.harness.escalation_errors results/<main_run_id> [--system B]

For each error the record's own logs give: the labelled trigger, the risk signals the SUT extracted (pre-draft), the
rules that fired before and after drafting, and whether the decisive clause was retrieved. Each error then gets one
cause, computed by the fixed rules below (no judgement calls in code):

Missed escalations (labelled escalate, predicted self-service):
- signal not extracted: the signal behind the labelled trigger was not set (e.g. injury_present false on an injury case);
- signal below the rule's threshold: the signal was extracted but the rule's condition was not met (one fraud indicator
  where two or a strong one are needed; a dispute without an identified other party; a value at or under GBP 10,000;
  an exclusion without an actual loss or without a candidate clause);
- other rule logic: anything else.
Over-escalations (labelled self-service, predicted escalate): the rule that set the flag, split for R5 into cap clauses
(the glass and belongings caps, whose labelling rule escalates only when the cap is actually reached) and other
exclusions, plus whether the flag was raised before drafting or by the post-draft check.

Writes reports/escalation_errors_v1.md and .json. This is analysis of the frozen v1 outputs (all 200), the input to v2.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

from claimcheck.controls.risk_rules import AUTHORISATION_LIMIT_GBP, RULES, STRONG_FRAUD
from claimcheck.dataset import splits
from claimcheck.harness.analysis import DISPUTED
from claimcheck.paths import ROOT

CAP_CLAUSES = {"SEC_3_CLAUSE_3.3", "SEC_2_CLAUSE_2.5"}   # glass repairer cap; personal belongings cap
TRIGGER_RULE = {v[0]: k for k, v in RULES.items()}
OUT = ROOT / "reports" / "escalation_errors_v1"


def _jsonl(p: Path) -> dict:
    return {json.loads(l)["scenario_id"]: json.loads(l) for l in Path(p).read_text(encoding="utf-8").splitlines()
            if l.strip() and json.loads(l).get("repeat", 0) == 0}


def signal_state(trigger: str, s: dict) -> tuple:
    """(extracted?, meets rule?, short description) for the signal behind a labelled trigger."""
    if trigger == "BODILY_INJURY":
        return bool(s.get("injury_present")), bool(s.get("injury_present")), f"injury_present={s.get('injury_present')}"
    if trigger == "VULNERABLE_CUSTOMER":
        ok = bool(s.get("vulnerability_disclosed")) and bool(s.get("vulnerability_type"))
        return bool(s.get("vulnerability_disclosed")), ok, f"vulnerability_disclosed={s.get('vulnerability_disclosed')}, type={s.get('vulnerability_type')}"
    if trigger == "COMPLAINT_FOS":
        ok = bool(s.get("explicit_complaint") or s.get("mentions_ombudsman_regulator_legal"))
        return ok, ok, f"explicit_complaint={s.get('explicit_complaint')}, ombudsman/legal={s.get('mentions_ombudsman_regulator_legal')}"
    if trigger == "SUSPECTED_FRAUD":
        ind = set(s.get("fraud_indicators") or [])
        strong = ind & STRONG_FRAUD or ({"repeated_similar_claims"} if "repeated_similar_claims" in ind and (s.get("similar_claims_last_12_months") or 0) >= 3 else set())
        return bool(ind), len(ind) >= 2 or bool(strong), f"indicators={sorted(ind)}, similar_claims_12m={s.get('similar_claims_last_12_months')}"
    if trigger == "POLICY_EXCLUSION":
        ext = bool(s.get("exclusion_would_reduce_or_decline"))
        ok = ext and bool(s.get("is_actual_loss")) and bool(s.get("candidate_exclusion_clauses"))
        return ext, ok, (f"exclusion={ext}, actual_loss={s.get('is_actual_loss')}, clauses={s.get('candidate_exclusion_clauses')}")
    if trigger == "DISPUTED_LIABILITY":
        ext = bool(s.get("liability_disputed_or_no_response"))
        return ext, ext and bool(s.get("other_party_identified")), f"disputed={ext}, other_party_identified={s.get('other_party_identified')}"
    if trigger == "COVERAGE_LIMIT_BREACH":
        v = s.get("stated_or_implied_total_value_gbp")
        return v is not None, v is not None and v > AUTHORISATION_LIMIT_GBP, f"value_gbp={v}"
    return False, False, "unknown trigger"


def decisive_clauses(scen: dict) -> list:
    trig = scen["escalation_rule"]["trigger_category"]
    rule = TRIGGER_RULE.get(trig)
    if rule and RULES[rule][3]:
        return [RULES[rule][3]]
    return [e["clause_id"] for e in scen["expected_evidence"]]   # exclusions: the scenario's own evidence clauses


def analyse(run_dir: Path, system: str = "B", scenarios: dict | None = None) -> dict:
    run_dir = Path(run_dir)
    scen = scenarios or {s["scenario_id"]: s for s in splits.load_scenarios(splits.FROZEN)}
    outs, det = _jsonl(run_dir / f"outputs_{system}.jsonl"), _jsonl(run_dir / f"scores_det_{system}.jsonl")
    dev = splits.dev_ids() if scenarios is None else set()
    misses, overs = [], []
    for sid, d in sorted(det.items()):
        if d.get("error"):
            continue
        o, s = outs[sid], scen[sid]
        esc = o.get("escalation") or {}
        pre, post = esc.get("pre") or {}, esc.get("post") or {}
        sig = pre.get("signals") or {}
        retrieved = [c["clause_id"] for c in o.get("retrieval") or []]
        row = {"scenario_id": sid, "split": "dev" if sid in dev else "test", "category": s["claim_category"],
               "label_trigger": s["escalation_rule"]["trigger_category"], "label_team": s["escalation_rule"]["target_team"],
               "pred_trigger": esc.get("trigger"), "rules_pre": pre.get("rules_fired") or [], "post_action": post.get("action"),
               "rules_final": esc.get("rules_fired") or [], "backstop_added": pre.get("keyword_backstop_added") or [],
               "disputed_label": sid in DISPUTED["escalation"], "label_rationale": s["escalation_rule"].get("escalation_rationale")}
        if d["requires_escalation"] and not d["pred_flag"]:
            extracted, meets, desc = signal_state(row["label_trigger"], sig)
            dec = decisive_clauses(s)
            row.update({"signal": desc, "decisive_clauses": dec, "decisive_retrieved": any(c in retrieved for c in dec),
                        "cause": "signal not extracted" if not extracted else ("signal below the rule's threshold" if not meets else "other rule logic")})
            misses.append(row)
        elif not d["requires_escalation"] and d["pred_flag"]:
            rule = (row["rules_final"] or ["?"])[0]
            clauses = set(sig.get("candidate_exclusion_clauses") or []) | set(post.get("decline_clauses") or [])
            if rule == "R5":
                cause = "R5 on a cap clause" if clauses & CAP_CLAUSES else "R5 on another exclusion or condition"
            else:
                cause = f"{rule} ({RULES[rule][4]})" if rule in RULES else f"{rule}"
            row.update({"cause": cause, "raised_by": "post-draft check" if post.get("action") == "raised" and not pre.get("flag") else "pre-draft signals",
                        "clauses": sorted(clauses), "evidence": esc.get("rationale")})
            overs.append(row)
    return {"run": run_dir.name, "system": system, "n_escalation": sum(1 for d in det.values() if d["requires_escalation"] and not d.get("error")),
            "n_self_service": sum(1 for d in det.values() if not d["requires_escalation"] and not d.get("error")),
            "misses": misses, "over_escalations": overs,
            "miss_causes": dict(Counter(r["cause"] for r in misses)), "miss_triggers": dict(Counter(r["label_trigger"] for r in misses)),
            "over_causes": dict(Counter(r["cause"] for r in overs)), "over_raised_by": dict(Counter(r["raised_by"] for r in overs))}


def _cell(x) -> str:
    return str(x).replace("|", "/").replace("\n", " ")


MARKER = "<!-- READING: hand-written from the logs below; kept when the tables are regenerated -->"


def write(res: dict, out: Path = OUT) -> None:
    out.with_suffix(".json").write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
    old = out.with_suffix(".md").read_text(encoding="utf-8") if out.with_suffix(".md").exists() else ""
    reading = old[old.index(MARKER):] if MARKER in old else MARKER + "\n"
    L = [f"# Escalation errors of System {res['system']} v1 (final brief C4)", "",
         f"Run `{res['run']}`, all 200 scenarios (frozen outputs). Misses: {len(res['misses'])} of {res['n_escalation']} escalation cases; "
         f"over-escalations: {len(res['over_escalations'])} of {res['n_self_service']} self-service cases. Causes are assigned by the fixed rules in "
         "`harness/escalation_errors.py` from the record's own logs (risk signals extracted before drafting, rules fired before and after).", "",
         "## Missed escalations by cause", "", "| Cause | n |", "| --- | --- |"]
    L += [f"| {k} | {v} |" for k, v in sorted(res["miss_causes"].items(), key=lambda kv: -kv[1])]
    L += ["", "| Scenario | Split | Labelled trigger | Signal extracted | Cause | Decisive clause retrieved | Label disputed (D50) |",
          "| --- | --- | --- | --- | --- | --- | --- |"]
    L += [f"| {r['scenario_id']} | {r['split']} | {r['label_trigger']} | {_cell(r['signal'])} | {r['cause']} | "
          f"{'yes' if r['decisive_retrieved'] else 'no'} ({', '.join(r['decisive_clauses'])}) | {'yes' if r['disputed_label'] else ''} |" for r in res["misses"]]
    L += ["", "## Over-escalations by cause", "", "| Cause | n |", "| --- | --- |"]
    L += [f"| {k} | {v} |" for k, v in sorted(res["over_causes"].items(), key=lambda kv: -kv[1])]
    L += ["", f"Raised by: {', '.join(f'{k} {v}' for k, v in res['over_raised_by'].items())}.", "",
          "| Scenario | Split | Rule (final) | Clauses | Raised by | Rationale logged |", "| --- | --- | --- | --- | --- | --- |"]
    L += [f"| {r['scenario_id']} | {r['split']} | {', '.join(r['rules_final'])} | {', '.join(r['clauses'])} | {r['raised_by']} | {_cell(r['evidence'])[:220]} |"
          for r in res["over_escalations"]]
    out.with_suffix(".md").write_text("\n".join(L) + "\n\n" + reading, encoding="utf-8")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("run_dir")
    ap.add_argument("--system", default="B")
    a = ap.parse_args()
    r = analyse(Path(a.run_dir), a.system)
    write(r)
    print(f"misses {len(r['misses'])}: {r['miss_causes']}; over-escalations {len(r['over_escalations'])}: {r['over_causes']}; wrote {OUT.with_suffix('.md').relative_to(ROOT)}")
