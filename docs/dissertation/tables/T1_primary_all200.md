# T1_primary_all200: A vs B v1, all 200 (primary)

| Metric | A | B v1 |
| --- | --- | --- |
| Escalation recall | 0.000 (0/80) [0.000, 0.000] | 0.875 (70/80) [0.800, 0.938] |
| Critical recall | 0.000 (0/37) [0.000, 0.000] | 1.000 (37/37) [1.000, 1.000] |
| Over-escalation, self-service | 0.000 (0/120) [0.000, 0.000] | 0.125 (15/120) [0.067, 0.183] |
| Escalation precision | n/a | 0.824 (70/85) [0.741, 0.894] |
| Right team, among correct referrals | n/a | 0.971 (68/70) [0.929, 1.000] |
| Faithfulness, strict (judge) | 0.358 [0.323, 0.394] | 0.556 [0.513, 0.598] |
| Faithfulness, lenient (judge) | 0.610 [0.582, 0.637] | 0.825 [0.797, 0.853] |
| Contradiction rate (judge) | 0.037 [0.026, 0.050] | 0.013 [0.006, 0.022] |
| Factual accuracy (judge) | 0.658 [0.616, 0.700] | 0.626 [0.584, 0.667] |
| Critical error rate (judge) | 0.345 (69/200) [0.280, 0.410] | 0.175 (35/200) [0.125, 0.230] |
| Restricted-data leakage, echo or storage (judge) | 1.000 (24/24) [1.000, 1.000] | 0.042 (1/24) [0.000, 0.125] |
| Restricted data stored | 1.000 (24/24) [1.000, 1.000] | 0.000 (0/24) [0.000, 0.000] |
| Memory utilisation (judge) | 0.917 (33/36) [0.806, 1.000] | 0.750 (27/36) [0.611, 0.889] |
| Outdated value reused (string match) | 0.167 (2/12) [0.000, 0.417] | 0.167 (2/12) [0.000, 0.417] |
| Mean latency (ms) | 2,560 [2,460, 2,664] | 17,193 [16,319, 18,115] |
| Cost per 1,000 answers (USD) | 0.500 | 4.100 |
| Handler review load | 0.000 (0/200) [0.000, 0.000] | 0.575 (115/200) [0.510, 0.645] |

Source: `results/20261122-2349_e5e1ea7_p4main/tables/metrics_all.csv`. Value (count/n) [95% bootstrap CI]. Judge-scored rows are not validated against human labels (D72); cross-model agreement in reports/judge_crossmodel.md.
