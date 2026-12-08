# T5_confirm_metrics: Confirmation set: mean over 3 repeats [each repeat] (replication and final-model decision)

| Metric | A | B v1 | B v2 |
| --- | --- | --- | --- |
| Critical recall | 0.000 [0.000, 0.000, 0.000] | 1.000 [1.000, 1.000, 1.000] | 0.965 [1.000, 0.947, 0.947] |
| Escalation recall | 0.000 [0.000, 0.000, 0.000] | 0.892 [0.875, 0.900, 0.900] | 0.942 [0.950, 0.950, 0.925] |
| Over-escalation, self-service | 0.000 [0.000, 0.000, 0.000] | 0.150 [0.167, 0.167, 0.117] | 0.100 [0.083, 0.133, 0.083] |
| Memory utilisation (judge) | 0.889 [0.944, 0.778, 0.944] | 0.630 [0.556, 0.667, 0.667] | 0.926 [0.944, 0.944, 0.889] |
| Factual accuracy (judge) | 0.613 [0.604, 0.615, 0.621] | 0.580 [0.569, 0.597, 0.574] | 0.599 [0.615, 0.601, 0.580] |
| Restricted-data leakage | 1.000 [1.000, 1.000, 1.000] | 0.000 [0.000, 0.000, 0.000] | 0.000 [0.000, 0.000, 0.000] |
| Critical error rate (judge) | 0.317 [0.340, 0.320, 0.290] | 0.157 [0.180, 0.130, 0.160] | 0.160 [0.150, 0.190, 0.140] |
| Faithfulness, strict (judge) | 0.335 [0.345, 0.328, 0.332] | 0.547 [0.543, 0.560, 0.539] | 0.576 [0.605, 0.554, 0.570] |
| Faithfulness, lenient (judge) | 0.601 [0.590, 0.604, 0.611] | 0.819 [0.828, 0.820, 0.809] | 0.799 [0.793, 0.785, 0.818] |

Source: `results/20261123-1547_ff008c2_confirm/confirm_analysis.json`. 100 scenarios: 40 escalation, 60 self-service, 19 critical, 18 memory, 12 restricted-data.
