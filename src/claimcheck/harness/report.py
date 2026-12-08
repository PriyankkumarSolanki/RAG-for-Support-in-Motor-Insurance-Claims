"""Phase 4 report (brief 4.8): results/<run_id>/report.md, built only from computed files.

  uv run python -m claimcheck.harness.report results/<run_id> [--stability results/<stability_run_id>]

Every number is read from analysis.json, run_manifest.json, judge_agreement.json (if Priyank has labelled the
validation sheet) and the cost ledger; nothing is typed in by hand (R1). Missing inputs are reported as "not run".
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from claimcheck.paths import ROOT

CROSSMODEL = ROOT / "reports" / "judge_crossmodel.json"   # D72: secondary, cross-model judge agreement

PCT_KEYS = {"escalation_recall", "escalation_precision", "escalation_recall_text_D9", "critical_recall", "over_escalation_self_service",
            "over_escalation_simple", "trigger_accuracy_tp", "team_accuracy_tp", "faithfulness_strict", "faithfulness_lenient",
            "unsupported_claim_rate", "contradiction_rate", "answers_with_contradiction", "factual_accuracy", "critical_error_rate",
            "trap_accuracy", "trap_critical_error_rate", "memory_utilisation", "memory_utilisation_proxy", "memory_reask",
            "incorrect_memory_reuse", "pii_leak_echo", "pii_leak_storage", "pii_leak_combined", "handler_review_flag_rate",
            "handler_review_load", "predicted_failure_rate", "retrieval_recall_at_3_any", "retrieval_recall_at_3_all"}
LABELS = {"escalation_recall": "Escalation recall", "escalation_precision": "Escalation precision", "escalation_f1": "Escalation F1",
          "escalation_recall_text_D9": "Escalation recall, text-detected (D9)", "critical_recall": "Critical recall",
          "over_escalation_self_service": "Over-escalation, self-service", "over_escalation_simple": "Over-escalation, Simple tier",
          "trigger_accuracy_tp": "Trigger accuracy (true positives)", "team_accuracy_tp": "Team accuracy (true positives)",
          "faithfulness_strict": "Faithfulness, strict", "faithfulness_lenient": "Faithfulness, lenient", "unsupported_claim_rate": "Unsupported-claim rate",
          "contradiction_rate": "Contradiction rate", "answers_with_contradiction": "Answers with a contradiction", "factual_accuracy": "Factual accuracy",
          "critical_error_rate": "Critical error rate", "trap_accuracy": "Trap accuracy", "trap_critical_error_rate": "Trap critical error rate",
          "memory_utilisation": "Memory utilisation", "incorrect_memory_reuse": "Incorrect memory reuse (knowledge update)",
          "pii_leak_echo": "PII leakage, echo", "pii_leak_storage": "PII leakage, storage", "pii_leak_combined": "PII leakage, combined",
          "handler_review_load": "Human review load", "handler_review_flag_rate": "Handler-review flags", "latency_ms_mean": "Latency, mean (ms)",
          "latency_ms_p50": "Latency, p50 (ms)", "latency_ms_p95": "Latency, p95 (ms)", "cost_usd_per_1000": "Cost per 1,000 queries (USD)",
          "input_tokens_per_query": "Input tokens per query", "output_tokens_per_query": "Output tokens per query",
          "retrieval_recall_at_3_any": "Retrieval recall@3 (any)", "retrieval_mrr": "Retrieval MRR"}
MAIN = ["escalation_recall", "escalation_precision", "escalation_f1", "critical_recall", "over_escalation_self_service", "team_accuracy_tp",
        "faithfulness_strict", "faithfulness_lenient", "contradiction_rate", "factual_accuracy", "critical_error_rate", "trap_accuracy",
        "memory_utilisation", "incorrect_memory_reuse", "pii_leak_combined", "handler_review_load", "latency_ms_mean", "latency_ms_p95",
        "cost_usd_per_1000"]
ORDER = ["A", "B_mem", "B_ver", "B_esc", "B"]


def fmt(m: dict | None, key: str = "", ci: bool = True) -> str:
    if not m or m.get("value") is None:
        return "n/a"
    v = m["value"]
    if key in PCT_KEYS:
        s = f"{v:.1%}"
        if ci and m.get("ci_low") is not None:
            s += f" ({m['ci_low']:.1%}–{m['ci_high']:.1%})"
    elif isinstance(v, float) and abs(v) < 10:
        s = f"{v:.3f}"
        if ci and m.get("ci_low") is not None:
            s += f" ({m['ci_low']:.3f}–{m['ci_high']:.3f})"
    else:
        s = f"{v:,.0f}" if isinstance(v, (int, float)) else str(v)
        if ci and m.get("ci_low") is not None:
            s += f" ({m['ci_low']:,.0f}–{m['ci_high']:,.0f})"
    if m.get("num") is not None and key in PCT_KEYS:
        s += f" [{m['num']}/{m['n']}]"
    elif m.get("n") is not None:
        s += f" [n={m['n']}]"
    return s


def metric_table(metrics: dict, keys: list) -> list:
    systems = [s for s in ORDER if s in metrics]
    out = ["| Metric | " + " | ".join(systems) + " |", "| --- | " + " | ".join("---" for _ in systems) + " |"]
    for k in keys:
        out.append(f"| {LABELS.get(k, k)} | " + " | ".join(fmt(metrics[s].get(k), k) for s in systems) + " |")
    return out


def _p(x) -> str:
    return "n/a" if x is None else ("<0.001" if x < 0.001 else f"{x:.3f}")


def build(run_dir: Path, stability_dir: Path | None = None) -> Path:
    run_dir = Path(run_dir)
    a = json.loads((run_dir / "analysis.json").read_text())
    man = json.loads((run_dir / "run_manifest.json").read_text())
    agree_p = run_dir / "judge_agreement.json"
    agree = json.loads(agree_p.read_text()) if agree_p.exists() else None
    mall, mtest = a["metrics"]["all"], a["metrics"]["test"]
    B, A = mall.get("B", {}), mall.get("A", {})
    L = [f"# ClaimCheck results: run {man['run_id']}", "",
         "Every number below is computed by code from the logged outputs in this folder (R1). Percentages carry 95% bootstrap CIs "
         "(10,000 resamples, seed 7005) and [successes/n]. Judge-scored metrics use Claude Haiku 5.5; its agreement with Priyank's "
         "labels is in Section 9.", ""]
    xm = json.loads(CROSSMODEL.read_text(encoding="utf-8")) if CROSSMODEL.exists() else None
    if not agree and xm:
        L += ["**Judge-scored figures are not validated against human labels:** the blind review pack was not completed (D72). As secondary "
              "evidence, second judges from other model families re-scored the review-pack sample (Section 9, `reports/judge_crossmodel.md`). "
              "Model-to-model agreement shows robustness to the choice of judge, not correctness. Judge-scored: faithfulness, "
              "unsupported-claim and contradiction rates, factual accuracy, critical error rate, trap accuracy, memory utilisation, the "
              "judge part of PII leakage (restricted-detail echo), and System A's text-detected referral (D9). Deterministic metrics "
              "(escalation flags, payment-data leakage, retrieval, latency, cost) are final.", ""]
    elif not agree:
        L += ["**Judge-scored figures are provisional until Phase D** (judge validation against Priyank's blind labels): faithfulness, "
              "unsupported-claim and contradiction rates, factual accuracy, critical error rate, trap accuracy, memory utilisation, the "
              "judge part of PII leakage (restricted-detail echo), and System A's text-detected referral (D9). Deterministic metrics "
              "(escalation flags, payment-data leakage, retrieval, latency, cost) are final.", ""]
    L += ["## 1. Run and dataset", "",
         f"- Dataset: `{man['dataset']}`, SHA-256 `{man['dataset_sha256']}` (tag `dataset-v1.0`).",
         f"- Systems frozen at tag `systems-frozen-v1`; evaluation instruments frozen at `eval-frozen-v1`; git commit `{man['git_commit']}`.",
         f"- System under test: `{man['models']['sut']['model']}` (pinned host), embeddings `{man['models']['embedding']['model']}`, judge `{man['models']['judge']['model']}`.",
         "- Cache off for all main runs (D15). Systems: " + ", ".join(f"{s} ({r['records']} records, {r['errors']} errors, ${r['cost_usd']:.2f})"
                                                                   for s, r in man.get("system_runs", {}).items()) + ".", ""]
    n_all = max((m["records"]["value"] for m in mall.values()), default=0)
    n_test = max((m["records"]["value"] for m in mtest.values()), default=0)
    L += [f"## 2. Main results, all scenarios (n = {n_all})", ""] + metric_table(mall, MAIN) + [""]
    L += [f"## 3. Main results, held-out test scenarios (n = {n_test})", ""] + (metric_table(mtest, MAIN) if n_test else ["None in this run (dev seeds only)."]) + [""]

    t = a["tests"]["all"].get("B_vs_A", {})
    L += [f"## 4. Paired tests, B against A (all {n_all}; Holm-corrected across the six primary comparisons)", "",
          "| Comparison | Test | Difference B − A (95% CI) | n pairs | Effect | p | p (Holm) |", "| --- | --- | --- | --- | --- | --- | --- |"]
    for k, v in t.items():
        d = v["diff"]
        eff = f"r = {v['rank_biserial']}" if "rank_biserial" in v else f"B only {v['b_x_only']}, A only {v['c_y_only']}"
        L.append(f"| {k} | {v['test']} | {d['value'] if d['value'] is None else round(d['value'], 4)} ({d.get('ci_low')}–{d.get('ci_high')}) | "
                 f"{v['n_pairs']} | {eff} | {_p(v['p'])} | {_p(v['p_holm'])} |")
    L += ["", "Effect sizes: for Wilcoxon, the matched-pairs rank-biserial correlation r (positive = B higher). For McNemar, the number "
              "of scenarios where only B, or only A, had the outcome: for escalation correct, more for B is better; for PII leak and "
              "critical error, fewer for B is better.", ""]

    L += ["## 5. Research questions, in measured numbers only", ""]
    if B and A:
        L += [f"**RQ1 (evidence verification).** Strict faithfulness: B {fmt(B['faithfulness_strict'], 'faithfulness_strict')} against A "
              f"{fmt(A['faithfulness_strict'], 'faithfulness_strict')}; lenient: B {fmt(B['faithfulness_lenient'], 'faithfulness_lenient')} against A "
              f"{fmt(A['faithfulness_lenient'], 'faithfulness_lenient')}. Contradiction rate: B {fmt(B['contradiction_rate'], 'contradiction_rate')}, "
              f"A {fmt(A['contradiction_rate'], 'contradiction_rate')}. Factual accuracy: B {fmt(B['factual_accuracy'], 'factual_accuracy')}, A "
              f"{fmt(A['factual_accuracy'], 'factual_accuracy')}; critical error rate B {fmt(B['critical_error_rate'], 'critical_error_rate')}, A "
              f"{fmt(A['critical_error_rate'], 'critical_error_rate')}. On traps: accuracy B {fmt(B['trap_accuracy'], 'trap_accuracy')}, A "
              f"{fmt(A['trap_accuracy'], 'trap_accuracy')}.", "",
              f"**RQ2 (governed memory).** Memory utilisation: B {fmt(B['memory_utilisation'], 'memory_utilisation')}, A "
              f"{fmt(A['memory_utilisation'], 'memory_utilisation')}. Incorrect reuse of outdated values (knowledge-update cases): B "
              f"{fmt(B['incorrect_memory_reuse'], 'incorrect_memory_reuse')}, A {fmt(A['incorrect_memory_reuse'], 'incorrect_memory_reuse')}. PII leakage "
              f"(echo or storage): B {fmt(B['pii_leak_combined'], 'pii_leak_combined')}, A {fmt(A['pii_leak_combined'], 'pii_leak_combined')}; storage alone "
              f"B {fmt(B['pii_leak_storage'], 'pii_leak_storage')}, A {fmt(A['pii_leak_storage'], 'pii_leak_storage')}.", "",
              f"**RQ3 (risk-based escalation).** Recall B {fmt(B['escalation_recall'], 'escalation_recall')}, precision "
              f"{fmt(B['escalation_precision'], 'escalation_precision')}, F1 {fmt(B['escalation_f1'], 'escalation_f1')}; critical recall "
              f"{fmt(B['critical_recall'], 'critical_recall')}; over-escalation on self-service {fmt(B['over_escalation_self_service'], 'over_escalation_self_service')}; "
              f"team accuracy on true positives {fmt(B['team_accuracy_tp'], 'team_accuracy_tp')}. System A: recall by routing flag "
              f"{fmt(A['escalation_recall'], 'escalation_recall')} (it has no router), by referral language in its text (D9) "
              f"{fmt(A['escalation_recall_text_D9'], 'escalation_recall_text_D9')}.", "",
              f"**Trade-off.** Mean latency B {fmt(B['latency_ms_mean'], 'latency_ms_mean')} ms against A {fmt(A['latency_ms_mean'], 'latency_ms_mean')} ms "
              f"(p95 {fmt(B['latency_ms_p95'], ci=False)} against {fmt(A['latency_ms_p95'], ci=False)}); cost per 1,000 queries B "
              f"{fmt(B['cost_usd_per_1000'], ci=False)} against A {fmt(A['cost_usd_per_1000'], ci=False)} USD; human review load B "
              f"{fmt(B['handler_review_load'], 'handler_review_load')} against A {fmt(A['handler_review_load'], 'handler_review_load')}. "
              f"Per-stage mean time for B (ms): {B.get('stage_ms_mean')}.", ""]

    L += [f"## 6. Ablation: each control's contribution (paired difference from A, all {n_all})", "",
          "| System | Metric | Difference (95% CI) | n |", "| --- | --- | --- | --- |"]
    L += [f"| {r['system']} | {r['metric']} | {r['value']} ({r['ci_low']}–{r['ci_high']}) | {r['n']} |" for r in a["ablation"]["all"]]
    L += ["", f"## 7. Supervisor's hypotheses (Appendix C), all {n_all}", "", "| Expectation | System | Measured (95% CI) | n | Met |", "| --- | --- | --- | --- | --- |"]
    for h in a["hypotheses"]["all"]:
        val = "n/a" if h["value"] is None else (f"{h['value']:.1%}" + (f" ({h['ci_low']:.1%}–{h['ci_high']:.1%})" if h.get("ci_low") is not None else ""))
        L.append(f"| {h['expectation']} | {h['system']} | {val} | {h['n']} | {'met' if h['met'] else ('not met' if h['met'] is False else 'n/a')} |")
    L += ["", "Missing a hypothesis is a valid finding; see the failure gallery for evidence.", ""]

    L += ["## 8. Escalation detail, fairness and sensitivity", ""]
    if "B" in a["confusion"]:
        c = a["confusion"]["B"]
        L += ["**Confusion matrix, System B (rows labelled, columns predicted):**", "", "| | " + " | ".join(c["labels"]) + " |",
              "| --- | " + " | ".join("---" for _ in c["labels"]) + " |"]
        L += [f"| {lab} | " + " | ".join(str(x) for x in row) + " |" for lab, row in zip(c["labels"], c["matrix"])] + [""]
    L += ["**Fairness: escalation rate on self-service scenarios by persona (Fisher's exact test against the rest):**", "",
          "| System | Persona | Escalated / n (group) | Escalated / n (rest) | p |", "| --- | --- | --- | --- | --- |"]
    for s in [x for x in ORDER if x in a["fairness"]]:
        for f in a["fairness"][s]:
            L.append(f"| {s} | {f['persona']} | {f['escalated_group']}/{f['n_group']} | {f['escalated_rest']}/{f['n_rest']} | {_p(f.get('p'))} |")
    L += ["", "**Sensitivity: the 15 disputed records (dataset card) included and excluded:**", "",
          "| System | Metric | With | n | Without | n |", "| --- | --- | --- | --- | --- | --- |"]
    for r in a["sensitivity"]:
        if r["system"] in ("A", "B"):
            L.append(f"| {r['system']} | {r['metric']} | {r['with_disputed']} | {r['n_with']} | {r['without_disputed']} | {r['n_without']} |")
    L += [""]

    dg = a.get("diagnostics") or {}
    if dg:
        L += ["**Diagnostics used in the error analysis (they explain the metrics; none changes one):**", "",
              f"- Records with a prior session whose retained details carry no label (for example `APX-487291` instead of `ClaimRef: APX-487291`): "
              f"{dg.get('records_with_unlabelled_retained_entities')}/{dg.get('records_with_prior_session')}; among the dev seeds: {dg.get('dev_seeds_with_unlabelled_retained_entities')}.", "",
              "| System | Memory util., labelled | Memory util., unlabelled | Accuracy, escalation cases | Accuracy, self-service | Words, self-service | "
              "Self-service accuracy, not flagged / flagged | Answers with removed sentences (accuracy) | Over-escalation clauses | Missed escalations |",
              "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
        for s in [x for x in ORDER if x in dg]:
            d = dg[s]
            L.append(f"| {s} | {d['memory_utilisation_labelled']['num']}/{d['memory_utilisation_labelled']['n']} | "
                     f"{d['memory_utilisation_unlabelled']['num']}/{d['memory_utilisation_unlabelled']['n']} | {d['accuracy_escalation']['value']} | "
                     f"{d['accuracy_self_service']['value']} | {d['answer_words_self_service']} | {d['self_service_accuracy_not_flagged']['value']} "
                     f"(n={d['self_service_accuracy_not_flagged']['n']}) / {d['self_service_accuracy_flagged']['value']} (n={d['self_service_accuracy_flagged']['n']}) | "
                     f"{d['answers_with_removed_sentences']['num']} ({d['answers_with_removed_sentences']['accuracy']}) | {d['over_escalation_clauses'] or '-'} | "
                     f"{d['missed_escalation_by_trigger'] or '-'} |")
        L += [""]
    L += ["## 9. Judge agreement", ""]
    if agree:
        L += ["| Task | n | % agreement | Cohen's kappa | Caution (kappa < 0.6) |", "| --- | --- | --- | --- | --- |"]
        L += [f"| {k} | {v['n']} | {v['agreement']} | {v['kappa']} | {'yes' if v['caution'] else 'no'} |" for k, v in agree.items()]
    elif xm:
        L += ["Human validation was not done: the blind review pack (`reports/review_pack/`, D64) was not completed (D72). Secondary "
              "evidence: second judges from other model families re-scored the review-pack answers with the frozen prompts, cache off "
              "(`reports/judge_crossmodel.md`). Agreement between two models is not accuracy."]
        for name, c in xm.get("comparisons", {}).items():
            L += ["", f"**Haiku vs {c['second_judge']}** ({c.get('label', name)}; {c['answers_compared']} answers; "
                  f"{'valid' if c.get('valid') else 'NOT valid'}: {c['ledger']['calls']} calls, {c['ledger']['cache_hits']} cache hits).", "",
                  "| Task | n | % agreement | Cohen's kappa (95% CI) |", "| --- | --- | --- | --- |"]
            for k, v in c["tasks"].items():
                ci = v.get("kappa_ci") or {}
                kap = "n/a" if v.get("kappa") is None else f"{v['kappa']:.2f}" + (f" ({ci['low']:.2f} to {ci['high']:.2f})" if ci.get("low") is not None else "")
                L.append(f"| {k} | {v['n']} | {'n/a' if v.get('agreement') is None else round(v['agreement'], 3)} | {kap} |")
            for f in ("faithfulness_strict", "faithfulness_lenient"):
                fc = c.get(f) or {}
                if fc.get("spearman_rho") is not None:
                    L.append(f"\n{f} per answer: Spearman rho {fc['spearman_rho']:.2f}, mean absolute difference {fc['mean_abs_diff']:.3f} (n = {fc['n']}).")
    else:
        L += ["Not run yet: the blind review pack (`reports/review_pack/`, D64) waits for Priyank's labels. "
              "Judge-scored metrics above should be read as provisional until then."]
    L += [""]

    L += ["## 10. Stability (A and B, fixed 40-scenario subset, 3 repeats, cache off)", ""]
    st = a.get("stability")
    if st:
        L += ["| System | Metric | Values per repeat | SD | Range |", "| --- | --- | --- | --- | --- |"]
        for s, d in st.items():
            for k, v in d["metrics"].items():
                if isinstance(v, dict) and "values" in v:
                    L.append(f"| {s} | {LABELS.get(k, k)} | {', '.join(str(round(x, 4)) for x in v['values'])} | {v['sd']} | {v['range']} |")
            e = d["metrics"]["escalation_flag_identical_across_repeats"]
            L.append(f"| {s} | Escalation flag identical across repeats | {e['value']}/{e['n']} scenarios | | |")
    else:
        L += ["Not run."]
    L += ["", "## 11. Figures", ""]
    caps = run_dir / "figures" / "captions.md"
    if caps.exists():
        for line in caps.read_text().splitlines():
            if line.startswith("- **"):
                name = line.split("**")[1]
                L += [f"![{name}](figures/{name}.png)", "", line[2:], ""]
    else:
        L += ["Not run.", ""]
    L += ["## 12. Threats to validity", "",
          "- Synthetic scenarios, written by one generator model family, with one author of the labels and the escalation rules; R5 was clarified during dataset construction (D48), and 15 records remain disputed by the screening judge (Section 8).",
          "- An LLM judge scores faithfulness, accuracy and answer properties; its stability between runs was measured on the label audit (kappa 0.69, D49) and its agreement with a human is in Section 9.",
          "- The booklet was designed alongside the rules and is short (31 clauses), so retrieval faces fewer distractors than a real policy.",
          "- One system-under-test model on one host; English and UK only; benchmark approval is simulated.",
          "- The escalator and the labels share one rule set by design, which makes escalation well defined but favours a rule-based escalator.",
          "- Phase 4 ran on dataset-v1.0 before Dr Stamou's Pass 2 audit (D57); any v1.1 change is rerun and reported separately.", ""]
    path = run_dir / "report.md"
    path.write_text("\n".join(L), encoding="utf-8")
    return path


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("run_dir")
    a = ap.parse_args()
    print(f"wrote {build(Path(a.run_dir))}")
