# T3_paired_tests_all200: Paired tests, B v1 vs A, all 200 (primary)

| Outcome | Test | Difference [95% CI] | Effect | p | p (Holm) |
| --- | --- | --- | --- | --- | --- |
| escalation_correct | McNemar exact | 0.275 [0.195, 0.355] | 4.667 | < 0.001 | < 0.001 |
| pii_leak | McNemar exact | -0.958 [-1.000, -0.875] | 0.000 | < 0.001 | < 0.001 |
| critical_error | McNemar exact | -0.170 [-0.245, -0.095] | 0.292 | < 0.001 | < 0.001 |
| faithfulness_strict | Wilcoxon signed-rank | 0.198 [0.152, 0.244] | 0.626 | < 0.001 | < 0.001 |
| factual_accuracy | Wilcoxon signed-rank | -0.032 [-0.084, 0.018] | -0.103 | 0.322 | 0.322 |
| latency_ms | Wilcoxon signed-rank | 14,634 [13,785, 15,525] | 1.000 | < 0.001 | < 0.001 |

Source: `results/20261122-2349_e5e1ea7_p4main/tables/paired_tests_all.csv`. Effect: odds ratio of discordant pairs (McNemar) or matched-pairs rank-biserial r (Wilcoxon).
