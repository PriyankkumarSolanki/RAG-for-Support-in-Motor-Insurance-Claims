# T8_a9_posthoc_test178: POST HOC: B v2 on the test 178 beside the frozen A and B v1 (A9, reference only)

| Metric | A | B v1 | B v2 |
| --- | --- | --- | --- |
| Escalation recall | 0.000 (0/68) [0.000, 0.000] | 0.853 (58/68) [0.765, 0.926] | 0.941 (64/68) [0.882, 0.985] |
| Critical recall | 0.000 (0/29) [0.000, 0.000] | 1.000 (29/29) [1.000, 1.000] | 0.966 (28/29) [0.897, 1.000] |
| Over-escalation | 0.000 (0/110) [0.000, 0.000] | 0.127 (14/110) [0.073, 0.191] | 0.082 (9/110) [0.036, 0.136] |
| Memory utilisation (judge) | 0.906 (29/32) [0.781, 1.000] | 0.719 (23/32) [0.562, 0.875] | 0.906 (29/32) [0.781, 1.000] |
| Restricted-data leakage | 1.000 (21/21) [1.000, 1.000] | 0.000 (0/21) [0.000, 0.000] | 0.000 (0/21) [0.000, 0.000] |
| Factual accuracy (judge) | 0.664 [0.618, 0.707] | 0.627 [0.582, 0.671] | 0.626 [0.584, 0.667] |
| Critical error rate (judge) | 0.337 (60/178) [0.270, 0.410] | 0.169 (30/178) [0.118, 0.225] | 0.146 (26/178) [0.096, 0.197] |
| Faithfulness, strict (judge) | 0.345 [0.308, 0.381] | 0.550 [0.505, 0.596] | 0.589 [0.543, 0.635] |

Source: `results/20261123-1839_dd61885_a9posthoc/posthoc_v2_comparison.json`. v2 was designed after the v1 results and tuned on the dev seeds; not evidence for v2 (D71).
