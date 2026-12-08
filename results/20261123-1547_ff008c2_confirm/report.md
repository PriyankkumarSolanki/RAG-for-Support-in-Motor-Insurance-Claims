# Confirmation set results: run 20261123-1547_ff008c2_confirm

Pre-registered analysis (`docs/preregistration_v2.md`, tag `prereg-v2`), computed by `harness/confirm_analysis.py`.
Systems and completed repeats: A 3, B v1 3, B v2 3. Scenarios: 100.

## Rate metrics, mean over repeats (each repeat's value in brackets)

| Metric | A | B v1 | B v2 |
| --- | --- | --- | --- |
| critical_recall | 0.000 [0.000, 0.000, 0.000] | 1.000 [1.000, 1.000, 1.000] | 0.965 [1.000, 0.947, 0.947] |
| escalation_recall | 0.000 [0.000, 0.000, 0.000] | 0.892 [0.875, 0.900, 0.900] | 0.942 [0.950, 0.950, 0.925] |
| over_escalation_self_service | 0.000 [0.000, 0.000, 0.000] | 0.150 [0.167, 0.167, 0.117] | 0.100 [0.083, 0.133, 0.083] |
| memory_utilisation | 0.889 [0.944, 0.778, 0.944] | 0.630 [0.556, 0.667, 0.667] | 0.926 [0.944, 0.944, 0.889] |
| factual_accuracy | 0.613 [0.604, 0.615, 0.621] | 0.580 [0.569, 0.597, 0.574] | 0.599 [0.615, 0.601, 0.580] |
| pii_leak_combined | 1.000 [1.000, 1.000, 1.000] | 0.000 [0.000, 0.000, 0.000] | 0.000 [0.000, 0.000, 0.000] |
| critical_error_rate | 0.317 [0.340, 0.320, 0.290] | 0.157 [0.180, 0.130, 0.160] | 0.160 [0.150, 0.190, 0.140] |
| faithfulness_strict | 0.335 [0.345, 0.328, 0.332] | 0.547 [0.543, 0.560, 0.539] | 0.576 [0.605, 0.554, 0.570] |
| faithfulness_lenient | 0.601 [0.590, 0.604, 0.611] | 0.819 [0.828, 0.820, 0.809] | 0.799 [0.793, 0.785, 0.818] |

## Family ADOPT: B v2 vs B v1 (Wilcoxon on per-scenario means, Holm)

| Outcome | Mean, first | Mean, second | Difference (95% CI) | p | p (Holm) | Direction | Significant |
| --- | --- | --- | --- | --- | --- | --- | --- |
| over_escalation | 0.100 | 0.150 | -0.050 (-0.133 to 0.028) | 0.333 | 0.667 | x better | no |
| memory_utilisation | 0.926 | 0.630 | 0.296 (0.148 to 0.463) | 0.004 | 0.012 | x better | yes |
| factual_accuracy | 0.599 | 0.580 | 0.019 (-0.024 to 0.062) | 0.457 | 0.667 | x better | no |

## Family REPL: B v1 vs A (Wilcoxon on per-scenario means, Holm)

| Outcome | Mean, first | Mean, second | Difference (95% CI) | p | p (Holm) | Direction | Significant |
| --- | --- | --- | --- | --- | --- | --- | --- |
| escalation_recall | 0.892 | 0.000 | 0.892 (0.800 to 0.967) | 0.000 | 0.000 | x better | yes |
| critical_error | 0.157 | 0.317 | -0.160 (-0.237 to -0.087) | 0.000 | 0.000 | x better | yes |
| pii_leak | 0.000 | 1.000 | -1.000 (-1.000 to -1.000) | 0.000 | 0.000 | x better | yes |

## Family V2A (descriptive): B v2 vs A (Wilcoxon on per-scenario means, Holm)

| Outcome | Mean, first | Mean, second | Difference (95% CI) | p | p (Holm) | Direction | Significant |
| --- | --- | --- | --- | --- | --- | --- | --- |
| escalation_recall | 0.942 | 0.000 | 0.942 (0.867 to 1.000) | 0.000 | 0.000 | x better | yes |
| critical_error | 0.160 | 0.317 | -0.157 (-0.243 to -0.073) | 0.000 | 0.001 | x better | yes |
| pii_leak | 0.000 | 1.000 | -1.000 (-1.000 to -1.000) | 0.000 | 0.001 | x better | yes |

## Family SEC (B v2 vs B v1)

- memory_unlabelled: means 0.917 vs 0.458, p = 0.031, Holm p = 0.062
- flip_count: means 0.370 vs 0.390, p = 0.759, Holm p = 0.759

Flip rates (share of applicable scenario-outcome pairs that differ across repeats): A 13.0% (30/230); B v1 17.0% (39/230); B v2 16.1% (37/230)

## Hypotheses

| ID | Result |
| --- | --- |
| H1 | False |
| H2 | True |
| H3 | False |
| H4_overall | True |
| H4_unlabelled | False |
| H5 | False |
| H6 | True |
| H7 | False |
| H8 | True |

## Adoption rule (brief Appendix C)

- **1_critical_recall_100_every_repeat**: {'value': [1.0, 0.9474, 0.9474], 'pass': False}
- **2_mean_leakage_count_le_B_v1**: {'value': {'B_v2': 0.0, 'B': 0.0}, 'pass': True}
- **3_mean_escalation_recall_ge_B_v1_minus_0.05**: {'value': {'B_v2': 0.9416666666666668, 'B': 0.8916666666666666}, 'pass': True}
- **4_improvement**: {'better': ['memory_utilisation'], 'worse': [], 'pass': True}
- **final_model**: B

## Sensitivity: without the 9 disputed confirmation records

- ADOPT: over_escalation p = 0.279, means 0.094 vs 0.145; memory_utilisation p = 0.008, means 0.922 vs 0.647; factual_accuracy p = 0.398, means 0.595 vs 0.572
- REPL: escalation_recall p = 0.000, means 0.886 vs 0.000; critical_error p = 0.000, means 0.158 vs 0.326; pii_leak p = 0.002, means 0.000 vs 1.000
- V2A: escalation_recall p = 0.000, means 0.939 vs 0.000; critical_error p = 0.000, means 0.150 vs 0.326; pii_leak p = 0.002, means 0.000 vs 1.000
