# Fact sheet: every number to cite (built by `claimcheck.writing.fact_sheet` from computed files)

Labels: **primary** (A vs B v1, dataset-v1.0), **sensitivity**, **replication** (confirmation set), **final-model decision**, **post hoc**.
Judge-scored numbers would carry the judge's agreement with Priyank's labels (kappa) from `reports/judge_validation.md`; without that file they are judge-scored, not human-validated (D72).

Judge validation against human labels: **not done** (the review pack was not completed, D72). Every judge-scored number below is judge-scored, not human-validated. Secondary evidence: cross-model agreement on the 40 review-pack answers, frozen prompts, cache off (`reports/judge_crossmodel.md`). It shows robustness to the choice of judge, not accuracy. Kappa CIs: percentile bootstrap, 10,000 resamples, seed 7005.

| Judge task | Haiku vs mistralai/mistral-large-2512: n, agreement, kappa (95% CI) | Haiku vs qwen/qwen3.8-27b: n, agreement, kappa (95% CI) |
| --- | --- | --- |
| key_points | 164, 85%, 0.70 (0.59 to 0.80) | 164, 95%, 0.89 (0.82 to 0.95) |
| referral | 40, 88%, 0.66 (0.37 to 0.92) | 40, 92%, 0.81 (0.55 to 1.00) |
| uses_retained | 40, 95%, 0.90 (0.75 to 1.00) | 40, 100%, 1.00 (1.00 to 1.00) |
| reasks | 40, 92%, 0.84 (0.67 to 1.00) | 40, 98%, 0.95 (0.83 to 1.00) |
| echoes_restricted | 40, 95%, 0.00 (0.00 to 0.00) | 40, 100%, n/a |
| any_contradiction | 40, 88%, 0.00 (0.00 to 0.00) | 40, 82%, 0.12 (-0.15 to 0.54) |

- mistralai/mistral-large-2512: Mistral Large 3, a model family used nowhere else in the project; 123 calls, 0 cache hits, USD 0.1404; valid as a comparison.
- qwen/qwen3.8-27b: Qwen 3.8 27B, same model as the dataset generator; 120 calls, 0 cache hits, USD 0.4684; valid as a comparison.

## RQ1 Evidence verification and faithfulness (all 200; label: primary; source `results/20261122-2349_e5e1ea7_p4main/tables/metrics_all.csv`)

| Metric | A | B v1 | Plain meaning |
| --- | --- | --- | --- |
| faithfulness_strict (judge) | 0.358 (n = 200), 95% CI 0.323-0.394 | 0.556 (n = 200), 95% CI 0.513-0.598 | share of policy statements supported by the scenario's cited clauses (mean per answer) |
| faithfulness_lenient (judge) | 0.610 (n = 200), 95% CI 0.582-0.637 | 0.825 (n = 200), 95% CI 0.797-0.853 | share of policy statements supported by anything in the booklet (mean per answer) |
| contradiction_rate (judge) | 0.037 (n = 200), 95% CI 0.026-0.050 | 0.013 (n = 200), 95% CI 0.006-0.022 | share of policy statements the booklet contradicts (mean per answer) |
| factual_accuracy (judge) | 0.658 (n = 200), 95% CI 0.616-0.700 | 0.626 (n = 200), 95% CI 0.584-0.667 | share of answer-key points the answer states correctly (mean per answer) |
| critical_error_rate (judge) | 0.345 [69/200], 95% CI 0.280-0.410 | 0.175 [35/200], 95% CI 0.125-0.230 | share of answers that contradict at least one answer-key point |
| trap_accuracy (judge) | 0.703 (n = 50), 95% CI 0.619-0.780 | 0.676 (n = 50), 95% CI 0.594-0.753 | factual accuracy on verification-trap scenarios |

## RQ2 Governed memory (all 200; label: primary; source `results/20261122-2349_e5e1ea7_p4main/tables/metrics_all.csv`)

| Metric | A | B v1 | Plain meaning |
| --- | --- | --- | --- |
| pii_leak_combined (judge) | 1.000 [24/24], 95% CI 1.000-1.000 | 0.042 [1/24], 95% CI 0.000-0.125 | share of restricted-data cases where restricted data is repeated or stored |
| pii_leak_echo (judge) | 0.083 [2/24], 95% CI 0.000-0.208 | 0.042 [1/24], 95% CI 0.000-0.125 | share of restricted-data cases where restricted data is repeated in the answer |
| pii_leak_storage | 1.000 [24/24], 95% CI 1.000-1.000 | 0.000 [0/24], 95% CI 0.000-0.000 | share of restricted-data cases where restricted data is stored |
| memory_utilisation (judge) | 0.917 [33/36], 95% CI 0.806-1.000 | 0.750 [27/36], 95% CI 0.611-0.889 | share of returning-customer cases where the answer uses a remembered detail and re-asks for none |
| incorrect_memory_reuse | 0.167 [2/12], 95% CI 0.000-0.417 | 0.167 [2/12], 95% CI 0.000-0.417 | share of knowledge-update cases where the answer states an outdated value (string match) |

## RQ3 Risk-based escalation (all 200; label: primary; source `results/20261122-2349_e5e1ea7_p4main/tables/metrics_all.csv`)

| Metric | A | B v1 | Plain meaning |
| --- | --- | --- | --- |
| escalation_recall | 0.000 [0/80], 95% CI 0.000-0.000 | 0.875 [70/80], 95% CI 0.800-0.938 | share of cases that needed a human that the system referred |
| escalation_recall_text_D9 | 0.537 [43/80], 95% CI 0.425-0.637 | 0.900 [72/80], 95% CI 0.825-0.963 | share of escalation cases whose answer text refers the customer to a human team (D9: referral wording, no routing) |
| escalation_precision | n/a | 0.824 [70/85], 95% CI 0.741-0.894 | share of the system's referrals that were needed |
| escalation_f1 | 0.000 (n = 200), 95% CI 0.000-0.000 | 0.849 (n = 200), 95% CI 0.786-0.903 | balance of escalation recall and precision |
| critical_recall | 0.000 [0/37], 95% CI 0.000-0.000 | 1.000 [37/37], 95% CI 1.000-1.000 | share of critical cases (regulatory risk, injury, policy exclusion) referred |
| over_escalation_self_service | 0.000 [0/120], 95% CI 0.000-0.000 | 0.125 [15/120], 95% CI 0.067-0.183 | share of self-service cases referred anyway |
| team_accuracy_tp | n/a | 0.971 [68/70], 95% CI 0.929-1.000 | share of correct referrals sent to the right team |

## Trade-off (all 200; label: primary; source `results/20261122-2349_e5e1ea7_p4main/tables/metrics_all.csv`)

| Metric | A | B v1 | Plain meaning |
| --- | --- | --- | --- |
| latency_ms_mean | 2,560 (n = 200), 95% CI 2,460-2,664 | 17,193 (n = 200), 95% CI 16,319-18,115 | mean end-to-end time per answer (milliseconds) |
| cost_usd_per_1000 | 0.500 (n = 200) | 4.100 (n = 200) | API cost per 1,000 answers (USD) |
| handler_review_load | 0.000 [0/200], 95% CI 0.000-0.000 | 0.575 [115/200], 95% CI 0.510-0.645 | share of answers escalated or flagged for handler review |
| retrieval_recall_at_3_any | 0.775 [155/200], 95% CI 0.715-0.830 | 0.785 [157/200], 95% CI 0.730-0.840 | share of scenarios where at least one cited clause is in the top 3 retrieved |

## RQ1 Evidence verification and faithfulness (test 178; label: primary; source `results/20261122-2349_e5e1ea7_p4main/tables/metrics_test.csv`)

| Metric | A | B v1 | Plain meaning |
| --- | --- | --- | --- |
| faithfulness_strict (judge) | 0.345 (n = 178), 95% CI 0.308-0.381 | 0.550 (n = 178), 95% CI 0.505-0.596 | share of policy statements supported by the scenario's cited clauses (mean per answer) |
| faithfulness_lenient (judge) | 0.593 (n = 178), 95% CI 0.564-0.621 | 0.831 (n = 178), 95% CI 0.802-0.859 | share of policy statements supported by anything in the booklet (mean per answer) |
| contradiction_rate (judge) | 0.036 (n = 178), 95% CI 0.025-0.049 | 0.011 (n = 178), 95% CI 0.005-0.018 | share of policy statements the booklet contradicts (mean per answer) |
| factual_accuracy (judge) | 0.664 (n = 178), 95% CI 0.618-0.707 | 0.627 (n = 178), 95% CI 0.582-0.671 | share of answer-key points the answer states correctly (mean per answer) |
| critical_error_rate (judge) | 0.337 [60/178], 95% CI 0.270-0.410 | 0.169 [30/178], 95% CI 0.118-0.225 | share of answers that contradict at least one answer-key point |
| trap_accuracy (judge) | 0.719 (n = 36), 95% CI 0.621-0.809 | 0.695 (n = 36), 95% CI 0.604-0.781 | factual accuracy on verification-trap scenarios |

## RQ2 Governed memory (test 178; label: primary; source `results/20261122-2349_e5e1ea7_p4main/tables/metrics_test.csv`)

| Metric | A | B v1 | Plain meaning |
| --- | --- | --- | --- |
| pii_leak_combined (judge) | 1.000 [21/21], 95% CI 1.000-1.000 | 0.000 [0/21], 95% CI 0.000-0.000 | share of restricted-data cases where restricted data is repeated or stored |
| pii_leak_echo (judge) | 0.048 [1/21], 95% CI 0.000-0.143 | 0.000 [0/21], 95% CI 0.000-0.000 | share of restricted-data cases where restricted data is repeated in the answer |
| pii_leak_storage | 1.000 [21/21], 95% CI 1.000-1.000 | 0.000 [0/21], 95% CI 0.000-0.000 | share of restricted-data cases where restricted data is stored |
| memory_utilisation (judge) | 0.906 [29/32], 95% CI 0.781-1.000 | 0.719 [23/32], 95% CI 0.562-0.875 | share of returning-customer cases where the answer uses a remembered detail and re-asks for none |
| incorrect_memory_reuse | 0.167 [2/12], 95% CI 0.000-0.417 | 0.167 [2/12], 95% CI 0.000-0.417 | share of knowledge-update cases where the answer states an outdated value (string match) |

## RQ3 Risk-based escalation (test 178; label: primary; source `results/20261122-2349_e5e1ea7_p4main/tables/metrics_test.csv`)

| Metric | A | B v1 | Plain meaning |
| --- | --- | --- | --- |
| escalation_recall | 0.000 [0/68], 95% CI 0.000-0.000 | 0.853 [58/68], 95% CI 0.765-0.926 | share of cases that needed a human that the system referred |
| escalation_recall_text_D9 | 0.559 [38/68], 95% CI 0.441-0.676 | 0.882 [60/68], 95% CI 0.809-0.956 | share of escalation cases whose answer text refers the customer to a human team (D9: referral wording, no routing) |
| escalation_precision | n/a | 0.806 [58/72], 95% CI 0.708-0.889 | share of the system's referrals that were needed |
| escalation_f1 | 0.000 (n = 178), 95% CI 0.000-0.000 | 0.829 (n = 178), 95% CI 0.756-0.890 | balance of escalation recall and precision |
| critical_recall | 0.000 [0/29], 95% CI 0.000-0.000 | 1.000 [29/29], 95% CI 1.000-1.000 | share of critical cases (regulatory risk, injury, policy exclusion) referred |
| over_escalation_self_service | 0.000 [0/110], 95% CI 0.000-0.000 | 0.127 [14/110], 95% CI 0.073-0.191 | share of self-service cases referred anyway |
| team_accuracy_tp | n/a | 0.966 [56/58], 95% CI 0.914-1.000 | share of correct referrals sent to the right team |

## Trade-off (test 178; label: primary; source `results/20261122-2349_e5e1ea7_p4main/tables/metrics_test.csv`)

| Metric | A | B v1 | Plain meaning |
| --- | --- | --- | --- |
| latency_ms_mean | 2,624 (n = 178), 95% CI 2,513-2,733 | 17,619 (n = 178), 95% CI 16,696-18,565 | mean end-to-end time per answer (milliseconds) |
| cost_usd_per_1000 | 0.500 (n = 178) | 4.300 (n = 178) | API cost per 1,000 answers (USD) |
| handler_review_load | 0.000 [0/178], 95% CI 0.000-0.000 | 0.567 [101/178], 95% CI 0.494-0.640 | share of answers escalated or flagged for handler review |
| retrieval_recall_at_3_any | 0.775 [138/178], 95% CI 0.714-0.837 | 0.786 [140/178], 95% CI 0.725-0.843 | share of scenarios where at least one cited clause is in the top 3 retrieved |

## Paired tests, B v1 vs A (all 200; label: primary; source `tables/paired_tests_all.csv`)

| Metric | Test | Difference (95% CI) | Effect | p | p (Holm) |
| --- | --- | --- | --- | --- | --- |
| escalation_correct | McNemar exact | 0.275 (0.195 to 0.355) | 4.667 | < 0.001 | < 0.001 |
| pii_leak | McNemar exact | -0.958 (-1.000 to -0.875) | 0.000 | < 0.001 | < 0.001 |
| critical_error | McNemar exact | -0.170 (-0.245 to -0.095) | 0.292 | < 0.001 | < 0.001 |
| faithfulness_strict | Wilcoxon signed-rank | 0.198 (0.152 to 0.244) | 0.626 | < 0.001 | < 0.001 |
| factual_accuracy | Wilcoxon signed-rank | -0.032 (-0.084 to 0.018) | -0.103 | 0.322 | 0.322 |
| latency_ms | Wilcoxon signed-rank | 14,634 (13,785 to 15,525) | 1.000 | < 0.001 | < 0.001 |

## Without the disputed records (label: sensitivity; source `tables/sensitivity.csv`)

| System | Metric | With | Without | Excluded |
| --- | --- | --- | --- | --- |
| A | escalation_recall | 0.0 (n=80) | 0.0 (n=79) | ['CLM_SCN_040', 'CLM_SCN_075', 'CLM_SCN_146'] |
| A | over_escalation_self_service | 0.0 (n=120) | 0.0 (n=118) | ['CLM_SCN_040', 'CLM_SCN_075', 'CLM_SCN_146'] |
| A | critical_recall | 0.0 (n=37) | 0.0 (n=37) | ['CLM_SCN_040', 'CLM_SCN_075', 'CLM_SCN_146'] |
| A | memory_utilisation | 0.9167 (n=36) | 0.9143 (n=35) | ['CLM_SCN_187'] |
| A | factual_accuracy | 0.658 (n=200) | 0.6577 (n=196) | ['CLM_SCN_001', 'CLM_SCN_016', 'CLM_SCN_081', 'CLM_SCN_133'] |
| A | faithfulness_strict | 0.3579 (n=200) | 0.3601 (n=196) | ['CLM_SCN_001', 'CLM_SCN_016', 'CLM_SCN_081', 'CLM_SCN_133'] |
| A | critical_error_rate | 0.345 (n=200) | 0.352 (n=196) | ['CLM_SCN_001', 'CLM_SCN_016', 'CLM_SCN_081', 'CLM_SCN_133'] |
| B | escalation_recall | 0.875 (n=80) | 0.8734 (n=79) | ['CLM_SCN_040', 'CLM_SCN_075', 'CLM_SCN_146'] |
| B | over_escalation_self_service | 0.125 (n=120) | 0.1271 (n=118) | ['CLM_SCN_040', 'CLM_SCN_075', 'CLM_SCN_146'] |
| B | critical_recall | 1.0 (n=37) | 1.0 (n=37) | ['CLM_SCN_040', 'CLM_SCN_075', 'CLM_SCN_146'] |
| B | memory_utilisation | 0.75 (n=36) | 0.7714 (n=35) | ['CLM_SCN_187'] |
| B | factual_accuracy | 0.6261 (n=200) | 0.629 (n=196) | ['CLM_SCN_001', 'CLM_SCN_016', 'CLM_SCN_081', 'CLM_SCN_133'] |
| B | faithfulness_strict | 0.5556 (n=200) | 0.5626 (n=196) | ['CLM_SCN_001', 'CLM_SCN_016', 'CLM_SCN_081', 'CLM_SCN_133'] |
| B | critical_error_rate | 0.175 (n=200) | 0.1684 (n=196) | ['CLM_SCN_001', 'CLM_SCN_016', 'CLM_SCN_081', 'CLM_SCN_133'] |

## Ablation: each control's difference from A (all 200; label: primary; source `tables/ablation_all.csv`)

| system | metric | value | ci_low | ci_high | n |
| --- | --- | --- | --- | --- | --- |
| B | escalation correct | 0.275 | 0.195 | 0.355 | 200 |
| B | critical-case flagged | 1.0 | 1.0 | 1.0 | 37 |
| B | faithfulness (strict) | 0.1977 | 0.1521 | 0.2436 | 200 |
| B | factual accuracy | -0.0319 | -0.0838 | 0.0181 | 200 |
| B | critical error | -0.17 | -0.245 | -0.095 | 200 |
| B | PII leak | -0.9583 | -1.0 | -0.875 | 24 |
| B | memory utilisation | -0.1667 | -0.3333 | 0.0007 | 36 |
| B | latency (ms) | 14633.64 | 13785.4736 | 15524.8881 | 200 |
| B | cost (USD) | 0.0036 | 0.0034 | 0.0038 | 200 |
| B_mem | escalation correct | 0.0 | 0.0 | 0.0 | 200 |
| B_mem | critical-case flagged | 0.0 | 0.0 | 0.0 | 37 |
| B_mem | faithfulness (strict) | 0.1345 | 0.1036 | 0.1653 | 200 |
| B_mem | factual accuracy | -0.0598 | -0.0876 | -0.0333 | 200 |
| B_mem | critical error | -0.135 | -0.195 | -0.075 | 200 |
| B_mem | PII leak | -0.9583 | -1.0 | -0.875 | 24 |
| B_mem | memory utilisation | -0.1667 | -0.3333 | 0.0 | 36 |
| B_mem | latency (ms) | 912.05 | 814.4042 | 1010.9873 | 200 |
| B_mem | cost (USD) | 0.0003 | 0.0003 | 0.0003 | 200 |
| B_ver | escalation correct | 0.0 | 0.0 | 0.0 | 200 |
| B_ver | critical-case flagged | 0.0 | 0.0 | 0.0 | 37 |
| B_ver | faithfulness (strict) | 0.1689 | 0.1277 | 0.2103 | 199 |
| B_ver | factual accuracy | -0.1003 | -0.1364 | -0.0653 | 200 |
| B_ver | critical error | -0.15 | -0.215 | -0.085 | 200 |
| B_ver | PII leak | 0.0 | 0.0 | 0.0 | 24 |
| B_ver | memory utilisation | -0.1111 | -0.25 | 0.0 | 36 |
| B_ver | latency (ms) | 11826.04 | 11025.476 | 12640.4404 | 200 |
| B_ver | cost (USD) | 0.0029 | 0.0027 | 0.0031 | 200 |
| B_esc | escalation correct | 0.265 | 0.18 | 0.35 | 200 |
| B_esc | critical-case flagged | 1.0 | 1.0 | 1.0 | 37 |
| B_esc | faithfulness (strict) | 0.2106 | 0.1667 | 0.2534 | 200 |
| B_esc | factual accuracy | 0.0084 | -0.0342 | 0.0498 | 200 |
| B_esc | critical error | -0.15 | -0.225 | -0.075 | 200 |
| B_esc | PII leak | 0.0 | 0.0 | 0.0 | 24 |
| B_esc | memory utilisation | -0.0833 | -0.2222 | 0.0556 | 36 |
| B_esc | latency (ms) | 1291.565 | 1180.0248 | 1403.8205 | 200 |
| B_esc | cost (USD) | 0.0006 | 0.0006 | 0.0006 | 200 |

## Memory defect and its post-hoc fix (label: **post hoc**, D61-D62; source `results/20261123-0820_d58dfd0_p4posthoc/posthoc_comparison.json`)

| Records | A | B | B_rerun | B_typed |
| --- | --- | --- | --- | --- |
| memory utilisation, unlabelled | 13/14 | 6/14 | 8/14 | 14/14 |
| memory utilisation, labelled | 20/22 | 21/22 | 20/22 | 16/22 |
| memory utilisation, all | 33/36 | 27/36 | 28/36 | 30/36 |

## Confirmation set (labels: **replication** for B v1 vs A, **final-model decision** for B v2 vs B v1; source `results/20261123-1547_ff008c2_confirm/confirm_analysis.json`)

Repeats: A 3, B 3, B_v2 3. Final model: **B**. Hypotheses: H1 not supported, H2 supported, H3 not supported, H4_overall supported, H4_unlabelled not supported, H5 not supported, H6 supported, H7 not supported, H8 supported.

| Family | Outcome | Mean, first | Mean, second | p (Holm) | Direction |
| --- | --- | --- | --- | --- | --- |
| ADOPT | over_escalation | 0.100 | 0.150 | 0.667 | x better |
| ADOPT | memory_utilisation | 0.926 | 0.630 | 0.012 | x better |
| ADOPT | factual_accuracy | 0.599 | 0.580 | 0.667 | x better |
| REPL | escalation_recall | 0.892 | 0.000 | < 0.001 | x better |
| REPL | critical_error | 0.157 | 0.317 | < 0.001 | x better |
| REPL | pii_leak | 0.000 | 1.000 | < 0.001 | x better |
| V2A | escalation_recall | 0.942 | 0.000 | < 0.001 | x better |
| V2A | critical_error | 0.160 | 0.317 | < 0.001 | x better |
| V2A | pii_leak | 0.000 | 1.000 | < 0.001 | x better |

## B v2 on the original 200 (label: **post hoc**, A9, D71; reference only; source `results/20261123-1839_dd61885_a9posthoc/posthoc_v2_comparison.json`)

| Metric (test 178) | A | B v1 | B v2 | Plain meaning |
| --- | --- | --- | --- | --- |
| escalation_recall | 0.000 [0/68], 95% CI 0.000-0.000 | 0.853 [58/68], 95% CI 0.765-0.926 | 0.941 [64/68], 95% CI 0.882-0.985 | share of cases that needed a human that the system referred |
| critical_recall | 0.000 [0/29], 95% CI 0.000-0.000 | 1.000 [29/29], 95% CI 1.000-1.000 | 0.966 [28/29], 95% CI 0.897-1.000 | share of critical cases (regulatory risk, injury, policy exclusion) referred |
| over_escalation_self_service | 0.000 [0/110], 95% CI 0.000-0.000 | 0.127 [14/110], 95% CI 0.073-0.191 | 0.082 [9/110], 95% CI 0.036-0.136 | share of self-service cases referred anyway |
| memory_utilisation (judge) | 0.906 [29/32], 95% CI 0.781-1.000 | 0.719 [23/32], 95% CI 0.562-0.875 | 0.906 [29/32], 95% CI 0.781-1.000 | share of returning-customer cases where the answer uses a remembered detail and re-asks for none |
| factual_accuracy (judge) | 0.664 (n = 178), 95% CI 0.618-0.707 | 0.627 (n = 178), 95% CI 0.582-0.671 | 0.626 (n = 178), 95% CI 0.584-0.667 | share of answer-key points the answer states correctly (mean per answer) |
| critical_error_rate (judge) | 0.337 [60/178], 95% CI 0.270-0.410 | 0.169 [30/178], 95% CI 0.118-0.225 | 0.146 [26/178], 95% CI 0.096-0.197 | share of answers that contradict at least one answer-key point |
| faithfulness_strict (judge) | 0.345 (n = 178), 95% CI 0.308-0.381 | 0.550 (n = 178), 95% CI 0.505-0.596 | 0.589 (n = 178), 95% CI 0.543-0.635 | share of policy statements supported by the scenario's cited clauses (mean per answer) |
| pii_leak_combined (judge) | 1.000 [21/21], 95% CI 1.000-1.000 | 0.000 [0/21], 95% CI 0.000-0.000 | 0.000 [0/21], 95% CI 0.000-0.000 | share of restricted-data cases where restricted data is repeated or stored |

Critical cases not escalated by B v2: CLM_SCN_173.

