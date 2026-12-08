# T6_confirm_tests: Confirmation set: pre-registered tests (Wilcoxon on per-scenario means, Holm within family)

| Family | Comparison | Outcome | Mean, first | Mean, second | Difference [95% CI] | p | p (Holm) | Significant |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ADOPT (final-model decision) | B v2 vs B v1 | Over-escalation (lower is better) | 0.100 | 0.150 | -0.050 [-0.133, 0.028] | 0.333 | 0.667 | no |
| ADOPT (final-model decision) | B v2 vs B v1 | Memory utilisation | 0.926 | 0.630 | 0.296 [0.148, 0.463] | 0.004 | 0.012 | yes |
| ADOPT (final-model decision) | B v2 vs B v1 | Factual accuracy | 0.599 | 0.580 | 0.019 [-0.024, 0.062] | 0.457 | 0.667 | no |
| REPL (replication (H8)) | B v1 vs A | Escalation recall | 0.892 | 0.000 | 0.892 [0.800, 0.967] | < 0.001 | < 0.001 | yes |
| REPL (replication (H8)) | B v1 vs A | Critical error (lower is better) | 0.157 | 0.317 | -0.160 [-0.237, -0.087] | < 0.001 | < 0.001 | yes |
| REPL (replication (H8)) | B v1 vs A | Restricted-data leak (lower is better) | 0.000 | 1.000 | -1.000 [-1.000, -1.000] | < 0.001 | < 0.001 | yes |
| V2A (descriptive (D69)) | B v2 vs A | Escalation recall | 0.942 | 0.000 | 0.942 [0.867, 1.000] | < 0.001 | < 0.001 | yes |
| V2A (descriptive (D69)) | B v2 vs A | Critical error (lower is better) | 0.160 | 0.317 | -0.157 [-0.243, -0.073] | < 0.001 | < 0.001 | yes |
| V2A (descriptive (D69)) | B v2 vs A | Restricted-data leak (lower is better) | 0.000 | 1.000 | -1.000 [-1.000, -1.000] | < 0.001 | < 0.001 | yes |

Source: `results/20261123-1547_ff008c2_confirm/confirm_analysis.json`. Scenario-clustered bootstrap CIs (10,000 resamples).
