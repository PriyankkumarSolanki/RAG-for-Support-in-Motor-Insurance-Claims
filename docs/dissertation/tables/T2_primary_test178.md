# T2_primary_test178: A vs B v1, test 178 (primary)

| Metric | A | B v1 |
| --- | --- | --- |
| Escalation recall | 0.000 (0/68) [0.000, 0.000] | 0.853 (58/68) [0.765, 0.926] |
| Critical recall | 0.000 (0/29) [0.000, 0.000] | 1.000 (29/29) [1.000, 1.000] |
| Over-escalation, self-service | 0.000 (0/110) [0.000, 0.000] | 0.127 (14/110) [0.073, 0.191] |
| Escalation precision | n/a | 0.806 (58/72) [0.708, 0.889] |
| Right team, among correct referrals | n/a | 0.966 (56/58) [0.914, 1.000] |
| Faithfulness, strict (judge) | 0.345 [0.308, 0.381] | 0.550 [0.505, 0.596] |
| Faithfulness, lenient (judge) | 0.593 [0.564, 0.621] | 0.831 [0.802, 0.859] |
| Contradiction rate (judge) | 0.036 [0.025, 0.049] | 0.011 [0.005, 0.018] |
| Factual accuracy (judge) | 0.664 [0.618, 0.707] | 0.627 [0.582, 0.671] |
| Critical error rate (judge) | 0.337 (60/178) [0.270, 0.410] | 0.169 (30/178) [0.118, 0.225] |
| Restricted-data leakage, echo or storage (judge) | 1.000 (21/21) [1.000, 1.000] | 0.000 (0/21) [0.000, 0.000] |
| Restricted data stored | 1.000 (21/21) [1.000, 1.000] | 0.000 (0/21) [0.000, 0.000] |
| Memory utilisation (judge) | 0.906 (29/32) [0.781, 1.000] | 0.719 (23/32) [0.562, 0.875] |
| Outdated value reused (string match) | 0.167 (2/12) [0.000, 0.417] | 0.167 (2/12) [0.000, 0.417] |
| Mean latency (ms) | 2,624 [2,513, 2,733] | 17,619 [16,696, 18,565] |
| Cost per 1,000 answers (USD) | 0.500 | 4.300 |
| Handler review load | 0.000 (0/178) [0.000, 0.000] | 0.567 (101/178) [0.494, 0.640] |

Source: `results/20261122-2349_e5e1ea7_p4main/tables/metrics_test.csv`. Value (count/n) [95% bootstrap CI]. Judge-scored rows are not validated against human labels (D72); cross-model agreement in reports/judge_crossmodel.md.
