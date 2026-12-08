"""Fact sheet (final brief H): every number Priyank may cite, with its n, CI, source file and plain meaning, grouped by
research question and labelled by the kind of evidence. Built only from computed files (R1).

  uv run python -m claimcheck.writing.fact_sheet

**Labels:**

| Label | Meaning |
| --- | --- |
| primary | A vs B v1 on dataset-v1.0, from the frozen main run |
| sensitivity | without the disputed records, or on dataset v1.1 if it exists |
| replication | the confirmation set (B v1 vs A) |
| final-model decision | the adoption rule on the confirmation set |
| post hoc | B_typed and its control (D61, D62), and v2 on the original 200 |

**Sources** (whichever exist): `results/<main>/tables/metrics_{all,test}.csv`, `paired_tests_all.csv`, `sensitivity.csv`;
`reports/judge_validation.md` / `reports/judge_validation.json`; the post-hoc comparison; the confirmation analysis.
"""
from __future__ import annotations

import csv
import glob
import json
from pathlib import Path

from claimcheck.paths import ROOT

MAIN = ROOT / "results" / "20261122-2349_e5e1ea7_p4main"
POSTHOC = ROOT / "results" / "20261123-0820_d58dfd0_p4posthoc"
OUT = ROOT / "docs" / "dissertation" / "fact_sheet.md"
MEANING = {
    "escalation_recall": "share of cases that needed a human that the system referred",
    "escalation_precision": "share of the system's referrals that were needed",
    "escalation_recall_text_D9": "share of escalation cases whose answer text refers the customer to a human team (D9: referral wording, no routing)",
    "escalation_f1": "balance of escalation recall and precision",
    "critical_recall": "share of critical cases (regulatory risk, injury, policy exclusion) referred",
    "over_escalation_self_service": "share of self-service cases referred anyway",
    "team_accuracy_tp": "share of correct referrals sent to the right team",
    "faithfulness_strict": "share of policy statements supported by the scenario's cited clauses (mean per answer)",
    "faithfulness_lenient": "share of policy statements supported by anything in the booklet (mean per answer)",
    "contradiction_rate": "share of policy statements the booklet contradicts (mean per answer)",
    "factual_accuracy": "share of answer-key points the answer states correctly (mean per answer)",
    "critical_error_rate": "share of answers that contradict at least one answer-key point",
    "trap_accuracy": "factual accuracy on verification-trap scenarios",
    "memory_utilisation": "share of returning-customer cases where the answer uses a remembered detail and re-asks for none",
    "incorrect_memory_reuse": "share of knowledge-update cases where the answer states an outdated value (string match)",
    "pii_leak_combined": "share of restricted-data cases where restricted data is repeated or stored",
    "pii_leak_echo": "share of restricted-data cases where restricted data is repeated in the answer",
    "pii_leak_storage": "share of restricted-data cases where restricted data is stored",
    "handler_review_load": "share of answers escalated or flagged for handler review",
    "latency_ms_mean": "mean end-to-end time per answer (milliseconds)",
    "cost_usd_per_1000": "API cost per 1,000 answers (USD)",
    "retrieval_recall_at_3_any": "share of scenarios where at least one cited clause is in the top 3 retrieved",
}
RQ = {
    "RQ1 Evidence verification and faithfulness": ["faithfulness_strict", "faithfulness_lenient", "contradiction_rate", "factual_accuracy",
                                                   "critical_error_rate", "trap_accuracy"],
    "RQ2 Governed memory": ["pii_leak_combined", "pii_leak_echo", "pii_leak_storage", "memory_utilisation", "incorrect_memory_reuse"],
    "RQ3 Risk-based escalation": ["escalation_recall", "escalation_recall_text_D9", "escalation_precision", "escalation_f1", "critical_recall", "over_escalation_self_service",
                                  "team_accuracy_tp"],
    "Trade-off": ["latency_ms_mean", "cost_usd_per_1000", "handler_review_load", "retrieval_recall_at_3_any"],
}
JUDGED = {"faithfulness_strict", "faithfulness_lenient", "contradiction_rate", "factual_accuracy", "critical_error_rate", "trap_accuracy",
          "memory_utilisation", "pii_leak_combined", "pii_leak_echo"}


def _csv(p: Path) -> list:
    return list(csv.DictReader(p.open(encoding="utf-8"))) if p.exists() else []


def _cell(r: dict) -> str:
    v = r.get("value")
    if v in (None, ""):
        return "n/a"
    x = float(v)
    frac = f" [{r['num']}/{r['n']}]" if r.get("num") not in (None, "") else f" (n = {r['n']})"
    fmt = (lambda v: f"{v:,.0f}") if abs(x) > 50 else (lambda v: f"{v:.3f}")
    ci = f", 95% CI {fmt(float(r['ci_low']))}-{fmt(float(r['ci_high']))}" if r.get("ci_low") not in (None, "") else ""
    return (f"{x:,.0f}" if abs(x) > 50 else f"{x:.3f}") + frac + ci


def _num(x) -> str:
    return "n/a" if x is None else f"{float(x):.3f}"


def _d(x) -> str:
    if x in (None, ""):
        return "n/a"
    v = float(x)
    return f"{v:,.0f}" if abs(v) > 50 else f"{v:.3f}"


def _p(x) -> str:
    return "n/a" if x in (None, "") else ("< 0.001" if float(x) < 0.001 else f"{float(x):.3f}")


def build() -> Path:
    L = ["# Fact sheet: every number to cite (built by `claimcheck.writing.fact_sheet` from computed files)", "",
         "Labels: **primary** (A vs B v1, dataset-v1.0), **sensitivity**, **replication** (confirmation set), **final-model decision**, **post hoc**.",
         "Judge-scored numbers would carry the judge's agreement with Priyank's labels (kappa) from `reports/judge_validation.md`; without "
         "that file they are judge-scored, not human-validated (D72).", ""]
    jv = ROOT / "reports" / "judge_validation.json"
    kappa = json.loads(jv.read_text(encoding="utf-8")) if jv.exists() else None
    xm_p = ROOT / "reports" / "judge_crossmodel.json"
    xm = json.loads(xm_p.read_text(encoding="utf-8")) if xm_p.exists() else None
    if kappa:
        L += ["Judge validation: see `reports/judge_validation.md`.", ""]
    elif xm:
        L += ["Judge validation against human labels: **not done** (the review pack was not completed, D72). Every judge-scored number below "
              "is judge-scored, not human-validated. Secondary evidence: cross-model agreement on the 40 review-pack answers, frozen prompts, "
              "cache off (`reports/judge_crossmodel.md`). It shows robustness to the choice of judge, not accuracy. Kappa CIs: percentile "
              "bootstrap, 10,000 resamples, seed 7005.", ""]
        comps = xm.get("comparisons", {})
        names = list(comps)
        if names:
            L += ["| Judge task | " + " | ".join(f"Haiku vs {comps[n]['second_judge']}: n, agreement, kappa (95% CI)" for n in names) + " |",
                  "| --- |" + " --- |" * len(names)]
            for t in comps[names[0]]["tasks"]:
                cells = []
                for n in names:
                    v = comps[n]["tasks"].get(t, {})
                    ci = v.get("kappa_ci") or {}
                    agr = "n/a" if v.get("agreement") is None else f"{v['agreement']:.0%}"
                    kap = "n/a" if v.get("kappa") is None else f"{v['kappa']:.2f}" + (f" ({ci['low']:.2f} to {ci['high']:.2f})" if ci.get("low") is not None else "")
                    cells.append(f"{v.get('n', 0)}, {agr}, {kap}")
                L.append(f"| {t} | " + " | ".join(cells) + " |")
            L.append("")
            L += [f"- {comps[n]['second_judge']}: {comps[n].get('label', n)}; {comps[n]['ledger']['calls']} calls, "
                  f"{comps[n]['ledger']['cache_hits']} cache hits, USD {comps[n]['ledger']['cost_usd']:.4f}; "
                  f"{'valid' if comps[n].get('valid') else 'NOT valid'} as a comparison." for n in names]
            L.append("")
    else:
        L += ["Judge validation: **not yet run** (waits for the review pack).", ""]
    for split, fname in (("all 200", "metrics_all.csv"), ("test 178", "metrics_test.csv")):
        rows = {(r["system"], r["metric"]): r for r in _csv(MAIN / "tables" / fname)}
        if not rows:
            continue
        for rq, metrics in RQ.items():
            L += [f"## {rq} ({split}; label: primary; source `results/{MAIN.name}/tables/{fname}`)", "",
                  "| Metric | A | B v1 | Plain meaning |", "| --- | --- | --- | --- |"]
            for m in metrics:
                a, b = rows.get(("A", m)), rows.get(("B", m))
                if a or b:
                    L.append(f"| {m}{' (judge)' if m in JUDGED else ''} | {_cell(a or {})} | {_cell(b or {})} | {MEANING.get(m, '')} |")
            L.append("")
    pt = _csv(MAIN / "tables" / "paired_tests_all.csv")
    if pt:
        L += ["## Paired tests, B v1 vs A (all 200; label: primary; source `tables/paired_tests_all.csv`)", "",
              "| Metric | Test | Difference (95% CI) | Effect | p | p (Holm) |", "| --- | --- | --- | --- | --- | --- |"]
        L += [f"| {r['metric']} | {r['test']} | {_d(r['diff'])} ({_d(r['ci_low'])} to {_d(r['ci_high'])}) | {_num(r['effect']) if r['effect'] not in (None, '') else 'n/a'} "
              f"| {_p(r['p'])} | {_p(r['p_holm'])} |" for r in pt if r["comparison"] == "B_vs_A"] + [""]
    sens = _csv(MAIN / "tables" / "sensitivity.csv")
    if sens:
        L += ["## Without the disputed records (label: sensitivity; source `tables/sensitivity.csv`)", "",
              "| System | Metric | With | Without | Excluded |", "| --- | --- | --- | --- | --- |"]
        L += [f"| {r['system']} | {r['metric']} | {r['with_disputed']} (n={r['n_with']}) | {r['without_disputed']} (n={r['n_without']}) | {r['excluded']} |"
              for r in sens if r["system"] in ("A", "B")] + [""]
    abl = _csv(MAIN / "tables" / "ablation_all.csv")
    if abl:
        L += ["## Ablation: each control's difference from A (all 200; label: primary; source `tables/ablation_all.csv`)", ""]
        cols = list(abl[0])
        L += ["| " + " | ".join(cols) + " |", "|" + " --- |" * len(cols)] + ["| " + " | ".join(str(r[c]) for c in cols) + " |" for r in abl] + [""]
    ph = POSTHOC / "posthoc_comparison.json"
    if ph.exists():
        p = json.loads(ph.read_text(encoding="utf-8"))
        L += ["## Memory defect and its post-hoc fix (label: **post hoc**, D61-D62; source `results/" + POSTHOC.name + "/posthoc_comparison.json`)", "",
              "| Records | " + " | ".join(p["systems"]) + " |", "| --- |" + " --- |" * len(p["systems"])]
        for g in ("unlabelled", "labelled", "all"):
            L.append(f"| memory utilisation, {g} | " + " | ".join(
                f"{p['metrics'][g][s]['memory_utilisation']['num']}/{p['metrics'][g][s]['memory_utilisation']['n']}" for s in p["systems"]) + " |")
        L.append("")
    for ca in sorted(glob.glob(str(ROOT / "results" / "*" / "confirm_analysis.json"))):
        c = json.loads(Path(ca).read_text(encoding="utf-8"))
        if not c.get("complete", True):   # D68: judge scoring unfinished; nothing to cite yet
            L += [f"## Confirmation set (source `{Path(ca).relative_to(ROOT)}`)", "", "**Incomplete, no decision:** judge scoring is not finished; "
                  "no confirmation number may be cited yet.", ""]
            continue
        L += [f"## Confirmation set (labels: **replication** for B v1 vs A, **final-model decision** for B v2 vs B v1; source `{Path(ca).relative_to(ROOT)}`)", "",
              "Repeats: " + ", ".join(f"{s} {n}" for s, n in c["repeats"].items()) + f". Final model: **{c['adoption']['final_model']}**. Hypotheses: "
              + ", ".join(f"{h} {'supported' if v is True else ('not supported' if v is False else v)}" for h, v in c["hypotheses"].items()) + ".", "",
              "| Family | Outcome | Mean, first | Mean, second | p (Holm) | Direction |", "| --- | --- | --- | --- | --- | --- |"]
        for fam in ("ADOPT", "REPL", "V2A"):   # V2A: B v2 vs A, descriptive (D69)
            for o, t in c["families"].get(fam, {}).get("tests", {}).items():
                L.append(f"| {fam} | {o} | {_num(t.get('mean_x'))} | {_num(t.get('mean_y'))} | {_p(t.get('p_holm'))} | {t['direction']} |")
        L.append("")
    for pv in sorted(glob.glob(str(ROOT / "results" / "*" / "posthoc_v2_comparison.json"))):   # A9, D71
        c = json.loads(Path(pv).read_text(encoding="utf-8"))
        L += [f"## B v2 on the original 200 (label: **post hoc**, A9, D71; reference only; source `{Path(pv).relative_to(ROOT)}`)", "",
              "| Metric (test 178) | A | B v1 | B v2 | Plain meaning |", "| --- | --- | --- | --- | --- |"]
        mt = c["metrics"]["test"]
        for m in ("escalation_recall", "critical_recall", "over_escalation_self_service", "memory_utilisation", "factual_accuracy",
                  "critical_error_rate", "faithfulness_strict", "pii_leak_combined"):
            L.append(f"| {m}{' (judge)' if m in JUDGED else ''} | " + " | ".join(_cell(mt[s].get(m) or {}) for s in ("A", "B", "B_v2"))
                     + f" | {MEANING.get(m, '')} |")
        L += ["", "Critical cases not escalated by B v2: " + (", ".join(c["critical_misses"]["B_v2"]) or "none") + ".", ""]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("\n".join(L) + "\n", encoding="utf-8")
    return OUT


if __name__ == "__main__":
    print(f"wrote {build().relative_to(ROOT)}")
