# Dissertation outline: evidence pointers (not prose)

> **Before writing:** check the 7005SCN module guide for the word limit, the required template and section headings, and how the word count treats references, appendices, tables and captions.
> - Count your own drafts with `uv run python -m claimcheck.writing.wordcount draft.docx`.
> - Check every number with `uv run python -m claimcheck.writing.check_numbers draft.docx`.
> - Check every citation with `uv run python -m claimcheck.writing.check_refs draft.docx`.
>
> This outline follows R13: it lists the point each section must make and where the evidence is. Priyank writes every sentence of the chapters.

**Label every number by its kind of evidence:**

| Label | Meaning |
| --- | --- |
| primary | A vs B v1 on `dataset-v1.0` |
| sensitivity | v1.1 corrections or the disputed records |
| replication | the confirmation set |
| final-model decision | the pre-registered adoption rule |
| post hoc | B_typed, its control, and v2 on the original 200 |

`docs/dissertation/fact_sheet.md` carries the label for every number.

## Abstract
- **Point:** what was built, the question, the design (design science, a pre-registered comparison), the headline results with n and CIs, the final-model decision, and the main limits.
- **Evidence:** `fact_sheet.md` (primary rows); `final_answers.md` (every number checked by `check_numbers`).

## 1. Introduction
- **Points:**
  - Motor-claims handling is high-volume and regulated (Consumer Duty, FOS), and a generative assistant that hallucinates cover, misses a vulnerable customer or stores card data causes real harm.
  - The aim, objectives and RQ1-RQ3.
- **Evidence:**
  - the proposal sections 1-3 (`docs/Project_Proposal_ClaimCheck_Priyankkumar_Solanki.docx`);
  - FCA PS22/9; the FOS decisions database; Bain & Company; Shift Technology (industry context; check these citations, H references).
- Contribution list: the benchmark (200 scenarios plus 100 confirmation), the three controls, the evaluation harness, and the honest negative and positive findings.

## 2. Literature Review
- **Points:**
  - RAG reduces but does not remove unsupported answers.
  - Verification and self-critique methods exist but are rarely evaluated with escalation and memory governance together.
  - Long-term memory brings privacy and staleness risks.
  - Abstention and escalation are under-studied in domain assistants.
  - LLM judges need validation.
- **Gap:** no study combines governed memory, evidence verification and risk-based escalation, evaluated against a basic RAG baseline on a regulated claims task.
- **Evidence:**
  - Lewis et al. (2020); Asai et al. (2024, Self-RAG); Ji et al. (2023); Es et al. (2024, RAGAS); Wu et al. (2025, LongMemEval); Wen et al. (2025, abstention); Barnett et al. (2024, RAG failure points);
  - Min et al. (2023, FActScore) and Honovich et al. (2022, TRUE) for claim-level faithfulness;
  - Zheng et al. (2023) for judge self-preference.
  - All twelve are verified in `references.md` (Crossref DOI records, NeurIPS proceedings, OpenReview). Two page ranges are flagged for a check against the PDF.

## 3. Methodology
- **Points:**
  - design science (Hevner et al., 2004; Peffers et al., 2007);
  - a controlled comparison with an ablation;
  - the dev/test split, frozen by tags;
  - pre-registration for v2 and a fresh confirmation set;
  - statistics.
- **Evidence:**
  - **Rules R1-R18:** `docs/decisions.md` and `HANDBOOK.md` section 5.
  - **Decisions:** D11 (split), D15 (cache off), D57-D58 (freezes), D63 (final brief), D65 (pre-registration).
  - **Statistics:** `docs/methodology/m5_evaluation.md` sections 3-4 (metrics and statistics); `docs/preregistration_v2.md`.
  - **Dataset:** `docs/dataset_card.md`; the sampling plan (D10, D50); the confirmation plan (D65, controlled rounding).
  - **Judge validation:** design in D64, results in `reports/judge_validation.md` (PD5 thresholds).
  - **Ethics:** fictional data only (R6); no protected characteristics in escalation; keys never printed; the appendix ethics summary.

## 4. Design and Implementation
- **Points:**
  - System A;
  - System B as a LangGraph graph with the three controls;
  - the ablations;
  - v2's changes C1-C8, each traced to an observed v1 error;
  - the handler console.
- **Evidence:**
  - architecture diagrams (`docs/dissertation/figures/`, Mermaid source);
  - `src/claimcheck/systems/system_b.py` docstring; `system_b_v2.py` docstring;
  - the Memory Governor (D8, D30, D61); the Risk Escalator rules table (`docs/labelling_rules.md`, `controls/risk_rules.py`); the Evidence Verifier steps (`controls/evidence_verifier.py`);
  - v2 inputs: `reports/escalation_errors_v1.md`, `reports/completeness_v1.md`, `reports/variance_v1.md`; the v2 dev log (`docs/methodology/v2_dev_log.md`);
  - console screenshots (`docs/dissertation/figures/ui_*.png`).

## 5. Evaluation and Results
- **Points:**
  - **RQ1, faithfulness:** B is more faithful, but its factual accuracy is not higher.
  - **RQ2, memory governance:** leakage falls from 24/24 to 1/24, but memory use drops on unlabelled details (the defect D60, and the post-hoc evidence D61-D62).
  - **RQ3, escalation:** recall 70/80 and critical recall 37/37, against 0 for A, with over-escalation 15/120.
  - **Trade-off:** latency and cost.
  - **Ablation:** each control's own effect.
  - **Judge agreement:** Cohen's kappa per task, which qualifies every judge-scored number.
  - **Replication (H8):** on the fresh confirmation set (3 repeats), B v1 beats A on escalation recall, critical error rate and leakage (Holm p < 0.001 each).
  - **Final model:** B v1 by the pre-registered rule. B v2 improved memory (Holm p = 0.012) but missed a critical case in 2 of 3 repeats (D70).
  - **Post hoc (A9):** B v2 on the original 200 shows the same pattern (D71). Reference only.
- **Evidence:**
  - `results/20261122-2349_e5e1ea7_p4main/report.md`, `tables/`, `figures/fig1`-`fig8`;
  - `reports/judge_validation.md`;
  - the confirmation report (`results/20261123-1547_ff008c2_confirm/report.md`), `docs/final_model_decision.md` and `reports/checkpoints/E5_confirmation.md`;
  - A9: `results/20261123-1839_dd61885_a9posthoc/posthoc_v2_report.md` (post hoc);
  - `results/20261123-0820_d58dfd0_p4posthoc/posthoc_report.md` (post hoc).

## 6. Discussion
- **Points:**
  - what the controls buy and what they cost;
  - why completeness fell: 75% of B's missing key points were never drafted;
  - run-to-run variance: the same system flips 9 of 36 memory outcomes;
  - what v2 fixed (memory on unlabelled details) and what it broke: two critical misses, both LLM extraction errors that the code checks cannot see (D70, D71). Rule-based arithmetic is only as good as the numbers fed to it;
  - external validity.
- **Evidence:** `reports/completeness_v1.md`, `reports/variance_v1.md`, `reports/escalation_errors_v1.md`; `limitations.md`.

## 7. Conclusion and Future Work
- **Points:**
  - the answers to RQ1-RQ3, with the strength of evidence for each;
  - limits;
  - next steps: real handler data with consent, an independent expert audit, more SUT models, and deterministic signal extraction.
- **Evidence:** `final_answers.md`; `limitations.md`.

## References
- Use only entries verified in `docs/dissertation/references.md` / `references.bib`.

## Appendices
- `docs/dissertation/appendices/`:
  - the booklet; the labelling rules; the schema; every prompt; the escalation rules table;
  - the governor record schema; the PII policy;
  - both dataset cards; the pre-registration; the decision log;
  - the ethics summary.
