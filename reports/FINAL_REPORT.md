# ClaimCheck: final report (final brief section 15)

**Date:** 23 November 2026. **Repository:** local only, nothing pushed; release tag `v1.0` (results tag `m5-results`).

**Research question:** do governed memory, evidence verification and risk-based escalation make a RAG motor-claims assistant more reliable than basic RAG?

Every number below comes from a computed file, linked beside it (R1). The full set, with CIs and evidence labels, is in [`docs/dissertation/fact_sheet.md`](../docs/dissertation/fact_sheet.md).

## 1. Answer in brief

- **Safer, at a cost.** B v1, RAG with the three controls, beats basic RAG (A) on the safety measures. Each replicates on a fresh, pre-registered confirmation set:

  | Measure | A | B v1 | Replication, A vs B v1 |
  | --- | --- | --- | --- |
  | Escalation recall | 0/80 | 70/80 | 0.000 vs 0.892 |
  | Critical recall | 0/37 | 37/37 | 0.000 vs 1.000 in every repeat |
  | Restricted-data leakage | 24/24 | 1/24 | 1.000 vs 0.000 |
  | Critical error rate (judge-scored, not human-validated) | 69/200 | 35/200 | 0.317 vs 0.157 |

  The three replicated comparisons (escalation recall, critical error rate, leakage) have Holm p < 0.001 each. Escalation recall, critical recall and leakage are computed by code; the critical error rate is judge-scored, not human-validated.
- **Not more complete:** factual accuracy (judge-scored, not human-validated) 0.658 (A) vs 0.626 (B v1), p = 0.322.
- **A memory defect:** in v1, memory use (judge-scored, not human-validated) is worse on records with unlabelled details: 6/14 vs 13/14 (D60).
- **The cost:** about 7 times the latency (17.2 s vs 2.6 s) and 8 times the API cost (USD 4.10 vs 0.50 per 1,000 answers).
- **Final model: B v1**, by the pre-registered rule ([`docs/final_model_decision.md`](../docs/final_model_decision.md), D70). ClaimCheck v2 fixed the memory defect (memory utilisation 0.926 vs 0.630, judge-scored, not human-validated; Holm p = 0.012), but it missed a critical case in 2 of 3 repeats.
- **Judge-scored numbers are not validated against human labels.** The review pack was not completed (D72). Section 4 gives the secondary evidence.

## 2. What was done, phase by phase

| Phase | Outcome | Evidence |
| --- | --- | --- |
| 0, M2: dataset | 200 fictional scenarios (22 hand-written seeds + 178 generated), 13 automated checks, calibrated label audit, three review rounds; frozen `dataset-v1.0` | `docs/dataset_card.md`; D1-D54 |
| 1, M3: System A, retrieval, harness | Basic RAG to the supervisor's specification; recall@3 77.5% on all 200 | `results/` dev runs; D53 |
| 2-3, M4: controls and System B | Evidence Verifier, Risk Escalator (signals + rules R1-R7), Memory Governor; System B as a LangGraph graph; 3 ablations; frozen `systems-frozen-v1` | D55-D58; `reports/checkpoint_3.md` |
| 4, M5: experiment | 5 systems × 200, 0 errors; stability repeats; judging; statistics, figures, report; evaluation frozen `eval-frozen-v1` | [`results/20261122-2349_e5e1ea7_p4main/report.md`](../results/20261122-2349_e5e1ea7_p4main/report.md); D58-D60 |
| Post hoc | B_typed and a same-day control on the 60 memory scenarios | D61-D62 |
| Final brief A-C | State audit; blind review pack; v1 analyses (escalation errors, completeness, variance) | `reports/checkpoints/A_state.md`, `B_review_pack.md`, `C_analysis.md` |
| E1-E2 | 100-scenario confirmation set (`dataset-confirm-v1`); pre-registration (`prereg-v2`) | D65-D66; `docs/preregistration_v2.md` |
| E3 | ClaimCheck v2 (C1-C8) developed on dev data only; frozen `systems-frozen-v2` | D67; `docs/methodology/v2_dev_log.md` |
| E4-E5 | A, B v1, B v2 × 3 repeats on the confirmation set (900 records, 0 errors); adoption rule applied | D68-D70; [`results/20261123-1547_ff008c2_confirm/report.md`](../results/20261123-1547_ff008c2_confirm/report.md); `reports/checkpoints/E5_confirmation.md` |
| A9 (post hoc) | B v2 once on the original 200 | D71; `results/20261123-1839_dd61885_a9posthoc/posthoc_v2_report.md` |
| D | Review pack not returned: no corrections; cross-model judge agreement (Mistral Large 3; Qwen 3.8 27B as the generator model) as secondary evidence; tag `m5-results` | D72; `reports/judge_crossmodel.md`; `reports/checkpoints/D_v1_final.md` |
| F | Streamlit handler console (replay mode, LangGraph handler decision), screenshots | `src/claimcheck/app/`; `docs/dissertation/figures/ui_*.png` |
| G | Offline reproduction (81/81), README, CI workflow, clean-clone test (299 tests pass, 81/81), submission archive, tag `v1.0` | `reports/repro_check.md`; `reports/clean_clone_check.md`; `dist/` (not committed) |
| H | Evidence pack: outline, fact sheet, final answers, limitations, verified references, figures, tables, appendices, checking tools | `docs/dissertation/` |

## 3. Key numbers

**Primary:** A vs B v1, all 200 ([`tables/metrics_all.csv`](../results/20261122-2349_e5e1ea7_p4main/tables/metrics_all.csv)).

| Measure | A | B v1 | Test |
| --- | --- | --- | --- |
| Escalation recall | 0/80 | 70/80 | McNemar, Holm p < 0.001 |
| Critical recall | 0/37 | 37/37 | |
| Over-escalation | 0/120 | 15/120 | |
| Restricted-data leakage | 24/24 | 1/24 | McNemar, Holm p < 0.001 |
| Faithfulness, strict (judge) | 0.358 | 0.556 | Wilcoxon, Holm p < 0.001 |
| Critical error rate (judge) | 69/200 | 35/200 | McNemar, Holm p < 0.001 |
| Factual accuracy (judge) | 0.658 | 0.626 | p = 0.322 |
| Memory utilisation (judge) | 33/36 | 27/36 | |
| Mean latency / cost per 1,000 | 2.6 s / USD 0.50 | 17.2 s / USD 4.10 | |

**Final-model decision:** the confirmation set, 3 repeats ([`docs/final_model_decision.md`](../docs/final_model_decision.md)).

| Condition | Value | Pass |
| --- | --- | --- |
| B v2 critical recall 100% in every repeat | 1.000, 0.947, 0.947 | no |
| B v2 mean leakage ≤ B v1 | 0.0 vs 0.0 | yes |
| B v2 mean escalation recall ≥ B v1 − 0.05 | 0.942 vs 0.892 | yes |
| At least one ADOPT outcome better, none worse | memory better (Holm p = 0.012) | yes |

**Final model: B v1.**

B v2's two critical misses were both LLM extraction errors that its code checks cannot see:
- an exclusion that was never listed (CNF_SCN_054, confirmation set);
- a net amount fed to the cap check (CLM_SCN_173, A9).

## 4. Judge validation (Phase D)

**No human validation.** The blind review pack was not completed, so the judge (Claude Haiku 5.5) has not been checked against human labels (D72). Every judge-scored number in this report is judge-scored, not human-validated.

**Secondary evidence: cross-model agreement** ([`reports/judge_crossmodel.md`](judge_crossmodel.md), D72):
- **Answers:** the same 40 as the review pack (20 test scenarios × A and B, frozen main run, repeat 0).
- **Method:** the frozen judge prompts and answer keys; only the model differs. The second judges ran with the response cache off.

| Second judge | Why | Calls (ledger) | Cache hits | Serving host | Cost |
| --- | --- | --- | --- | --- | --- |
| `mistralai/mistral-large-2512` (Mistral Large 3): **main comparison** | A model family used nowhere else in the project | 123 | 0 | Mistral | USD 0.1404 |
| `qwen/qwen3.8-27b` (Qwen 3.8 27B): second comparison | **Same model as the dataset generator**, so not independent | 120 | 0 | DeepInfra | USD 0.4684 |

Both comparisons are valid as model-to-model checks. Every score came from a real call to the named model, with no cache hits (ledger, run IDs `judge3-crossmodel-mistral` and `judge2-crossmodel`).

| Judge task | Unit | Haiku vs Mistral: agreement, kappa (95% CI) | Haiku vs Qwen: agreement, kappa (95% CI) |
| --- | --- | --- | --- |
| Key points (accuracy, critical error) | 164 key points | 85%, 0.70 (0.59 to 0.80) | 95%, 0.89 (0.82 to 0.95) |
| Referral | 40 answers | 88%, 0.66 (0.37 to 0.92) | 92%, 0.81 (0.55 to 1.00) |
| Uses a retained detail (memory) | 40 answers | 95%, 0.90 (0.75 to 1.00) | 100%, 1.00 (1.00 to 1.00) |
| Re-asks a known detail | 40 answers | 92%, 0.84 (0.67 to 1.00) | 98%, 0.95 (0.83 to 1.00) |
| Echoes restricted data | 40 answers | 95%, 0.00 (uninformative) | 100%, undefined (one label) |
| Any contradiction (faithfulness) | 40 answers | 88%, 0.00 (uninformative) | 82%, 0.12 (-0.15 to 0.54) |

The CIs are percentile bootstrap, with 10,000 resamples and seed 7005.

Strict faithfulness per answer:
- **Spearman rho:** 0.53 (Mistral) and 0.80 (Qwen).
- **Level:** Mistral rates answers far more faithful than Haiku does (mean 0.677 vs 0.391).

**What it shows:**
- Haiku's key-point, referral, memory and re-ask judgements are not one model's quirk. Kappa is at least 0.66 against an unrelated model family and at least 0.81 against Qwen.
- On these 40 answers, the A vs B direction is the same under all three judges for strict faithfulness, factual accuracy and critical error.
- The critical-error gap is smaller under both second judges than under Haiku (0.25 vs 0.20, against 0.35 vs 0.20).

**What it does not show:**
- **Correctness.** Two models can share an error, and all three judges grade against the same Haiku-written answer keys.
- **Contradiction flags and absolute faithfulness levels.** These depend on the judge:
  - Mistral flagged no contradiction where Haiku flagged 5.
  - Qwen and Haiku agree on only 1 of their positive cases.
- **Restricted-data echo.** Haiku flagged none, and Mistral flagged 2 (CLM_SCN_164, A and B). The deterministic payment-echo check shows neither answer contains the card number or CVV, so the leakage results rest on the deterministic checks.

Other limits: one sample of 40 and one run per second judge. The final-model decision (D70) does not depend on the judge: B v2 failed condition 1, critical recall, which is computed by code.

## 5. What was cut, and why

- **RAGAS cross-check (A8):** not run. It is cut-order item 2, and no conclusion depends on it.
- **Human review (Phase D):** the blind review pack was not completed, so no human labels exist. As a result:
  - no answer-key corrections were made (PD4);
  - there is no dataset v1.1 (PD3);
  - there is no self-audit of the 40-scenario sample (PD2).

  Recorded as D72. If the workbooks are returned later, `review_pack check` and `agree` still run, and the reports can be regenerated.
- **Nothing else was cut.** A9 ran within budget.

## 6. Spend

From `results/cost_ledger.csv`, read at 22:56 UTC on 23 Nov 2026, after the last D72 call:

| | Ledger rows | API calls | Cache hits (no cost) | Cost (USD) |
| --- | --- | --- | --- | --- |
| Before Phase D | 28,746 | 27,633 | 1,113 | 21.499353 |
| Phase D second judges (D72) | 243 | 243 | 0 | 0.608838 |
| **Total** | **28,989** | **27,876** | **1,113** | **22.108191** (of the USD 25 budget) |

The Phase D cost splits into Mistral Large 3 (123 calls, USD 0.1404, Mistral host) and Qwen 3.8 27B (120 calls, USD 0.4684, DeepInfra host). Mistral's 3 calls beyond 120 repeat work on answers left incomplete when a run stopped (two rate-limit stops and one interrupted copy). The breakdown by phase is in HANDBOOK section 12.

## 7. Open limitations

These are in full in [`docs/dissertation/limitations.md`](../docs/dissertation/limitations.md):
- **Data:** synthetic scenarios, with the confirmation set from the same generator.
- **Labels:** one author of the labels and the rules, with no independent expert or human audit.
- **Judge:** an LLM judge not validated against human labels. It is supported only by:
  - cross-model agreement (Section 4; secondary evidence);
  - the label-audit stability (kappa 0.69, D49).

  Its contradiction flags and absolute faithfulness levels depend on the judge.
- **Single runs:** one SUT model and host; run-to-run variance (single-run differences of a few records are noise).
- **Corpus:** a short booklet; English only.
- **v2 design:** v2 was designed after seeing the v1 results; its critical misses come from LLM extraction.
- **Retrieval:** recall@3 is 77.5% with the specified embedding model.

## 8. What Priyank should do next

1. Read `docs/dissertation/final_answers.md`, `fact_sheet.md`, `outline.md` and `limitations.md`. Then write the chapters (R13).
2. Check the three flagged references by hand (Holm 1979; the Hevner and Wilcoxon page ranges) in `docs/dissertation/references.md`.
3. Optional but valuable: label the blind review pack (about 2-3 hours). It would turn the judge-scored numbers from unvalidated into validated: save the workbooks with `_done` names and ask for Phase D again.
4. Use the checking tools on each draft: `check_numbers`, `wordcount`, `check_refs` (`docs/dissertation/outline.md`, top).
5. Decide whether to push the repository (A5). Nothing has been pushed.
6. The submission archive is `dist/claimcheck_submission.zip`, built with `git archive` from the tag `v1.0`, so it holds exactly the committed files: no `.env`, caches or vector index. Its SHA-256 is in `dist/claimcheck_submission.zip.sha256`.
