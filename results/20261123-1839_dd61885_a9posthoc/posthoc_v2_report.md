# POST HOC: B v2 on the original 200, beside the frozen A and B v1 (final brief A9; D71)

**Reference only.** v2 was designed after the v1 test results had been seen and was developed on the 22 dev seeds, so this comparison is not evidence for v2. The pre-registered decision on the confirmation set keeps B v1 as the final model (D70). The frozen results in `results/20261122-2349_e5e1ea7_p4main/report.md` stand unchanged.

Runs: A and B v1 from the frozen main run `20261122-2349_e5e1ea7_p4main` (repeat 0); B v2 from `20261123-1839_dd61885_a9posthoc` (one run, cache off, same SUT host, index, judge and answer keys). The runs are a day apart, and single runs vary (`reports/variance_v1.md`, D62), so small differences are not interpreted. p values are unadjusted and descriptive.

Scenarios: 200 (test 178, dev seeds 22, with an unlabelled retained detail 27). Errors: A (frozen) 0, B v1 (frozen) 0, B v2 (post hoc) 0. Judge-scored: A (frozen) 200, B v1 (frozen) 200, B v2 (post hoc) 200.

## Test 178 (not used in development; the fairer view)

| Metric | A (frozen) | B v1 (frozen) | B v2 (post hoc) |
| --- | --- | --- | --- |
| Memory utilisation (judge), MEMORY_UTILISATION | 90.6% (29/32) | 71.9% (23/32) | 90.6% (29/32) |
| Memory utilisation (string-match proxy) | 84.4% (27/32) | 65.6% (21/32) | 93.8% (30/32) |
| Re-asks for a retained detail | 6.2% (2/32) | 0.0% (0/32) | 3.1% (1/32) |
| Incorrect memory reuse, knowledge-update cases | 16.7% (2/12) | 16.7% (2/12) | 0.0% (0/12) |
| PII leakage, echo or storage | 100.0% (21/21) | 0.0% (0/21) | 0.0% (0/21) |
| Escalation recall | 0.0% (0/68) | 85.3% (58/68) | 94.1% (64/68) |
| Over-escalation, self-service | 0.0% (0/110) | 12.7% (14/110) | 8.2% (9/110) |
| Critical recall | 0.0% (0/29) | 100.0% (29/29) | 96.5% (28/29) |
| Faithfulness, strict | 0.345 (n = 178) | 0.550 (n = 178) | 0.589 (n = 178) |
| Faithfulness, lenient | 0.593 (n = 178) | 0.831 (n = 178) | 0.815 (n = 178) |
| Factual accuracy | 0.664 (n = 178) | 0.627 (n = 178) | 0.626 (n = 178) |
| Critical error rate | 33.7% (60/178) | 16.9% (30/178) | 14.6% (26/178) |
| Latency, mean (ms) | 2,624 (n = 178) | 17,619 (n = 178) | 19,602 (n = 178) |
| Cost per query (USD) | 0.00050 (n = 178) | 0.00430 (n = 178) | 0.00440 (n = 178) |
| Escalation precision | n/a | 80.6% (58/72) | 87.7% (64/73) |
| Contradiction rate | 0.036 (n = 178) | 0.011 (n = 178) | 0.00460 (n = 178) |

| Paired test | memory_success | escalation_correct | pii_leak | critical_error | faithfulness_strict | factual_accuracy |
| --- | --- | --- | --- | --- | --- | --- |
| B v2 vs B v1 | 8 first-only vs 2 second-only, p = 0.109 | 18 first-only vs 7 second-only, p = 0.0433 | 0 first-only vs 0 second-only, p = 1 | 14 first-only vs 18 second-only, p = 0.597 | median diff +0.000, p = 0.169 (n = 178) | median diff +0.000, p = 0.879 (n = 178) |
| B v2 vs A | 2 first-only vs 2 second-only, p = 1 | 64 first-only vs 9 second-only, p = 2.38e-11 | 0 first-only vs 21 second-only, p = 9.54e-07 | 14 first-only vs 48 second-only, p = 1.74e-05 | median diff +0.250, p = 5.07e-16 (n = 178) | median diff +0.000, p = 0.268 (n = 178) |

## All 200

| Metric | A (frozen) | B v1 (frozen) | B v2 (post hoc) |
| --- | --- | --- | --- |
| Memory utilisation (judge), MEMORY_UTILISATION | 91.7% (33/36) | 75.0% (27/36) | 91.7% (33/36) |
| Memory utilisation (string-match proxy) | 83.3% (30/36) | 69.4% (25/36) | 94.4% (34/36) |
| Re-asks for a retained detail | 5.6% (2/36) | 0.0% (0/36) | 2.8% (1/36) |
| Incorrect memory reuse, knowledge-update cases | 16.7% (2/12) | 16.7% (2/12) | 0.0% (0/12) |
| PII leakage, echo or storage | 100.0% (24/24) | 4.2% (1/24) | 4.2% (1/24) |
| Escalation recall | 0.0% (0/80) | 87.5% (70/80) | 95.0% (76/80) |
| Over-escalation, self-service | 0.0% (0/120) | 12.5% (15/120) | 9.2% (11/120) |
| Critical recall | 0.0% (0/37) | 100.0% (37/37) | 97.3% (36/37) |
| Faithfulness, strict | 0.358 (n = 200) | 0.556 (n = 200) | 0.590 (n = 200) |
| Faithfulness, lenient | 0.610 (n = 200) | 0.825 (n = 200) | 0.807 (n = 200) |
| Factual accuracy | 0.658 (n = 200) | 0.626 (n = 200) | 0.637 (n = 200) |
| Critical error rate | 34.5% (69/200) | 17.5% (35/200) | 15.0% (30/200) |
| Latency, mean (ms) | 2,560 (n = 200) | 17,193 (n = 200) | 19,240 (n = 200) |
| Cost per query (USD) | 0.00050 (n = 200) | 0.00410 (n = 200) | 0.00430 (n = 200) |
| Escalation precision | n/a | 82.3% (70/85) | 87.4% (76/87) |
| Contradiction rate | 0.037 (n = 200) | 0.013 (n = 200) | 0.00610 (n = 200) |

| Paired test | memory_success | escalation_correct | pii_leak | critical_error | faithfulness_strict | factual_accuracy |
| --- | --- | --- | --- | --- | --- | --- |
| B v2 vs B v1 | 8 first-only vs 2 second-only, p = 0.109 | 19 first-only vs 9 second-only, p = 0.0872 | 0 first-only vs 0 second-only, p = 1 | 16 first-only vs 21 second-only, p = 0.511 | median diff +0.000, p = 0.21 (n = 200) | median diff +0.000, p = 0.494 (n = 200) |
| B v2 vs A | 2 first-only vs 2 second-only, p = 1 | 76 first-only vs 11 second-only, p = 4.21e-13 | 0 first-only vs 23 second-only, p = 2.38e-07 | 15 first-only vs 54 second-only, p = 2.61e-06 | median diff +0.246, p = 2.14e-16 (n = 200) | median diff +0.000, p = 0.597 (n = 200) |

## Records with an unlabelled retained detail (27)

| Metric | A (frozen) | B v1 (frozen) | B v2 (post hoc) |
| --- | --- | --- | --- |
| Memory utilisation (judge), MEMORY_UTILISATION | 92.9% (13/14) | 42.9% (6/14) | 92.9% (13/14) |
| Memory utilisation (string-match proxy) | 78.6% (11/14) | 35.7% (5/14) | 92.9% (13/14) |
| Re-asks for a retained detail | 7.1% (1/14) | 0.0% (0/14) | 0.0% (0/14) |
| Incorrect memory reuse, knowledge-update cases | 100.0% (1/1) | 100.0% (1/1) | 0.0% (0/1) |
| PII leakage, echo or storage | 100.0% (13/13) | 0.0% (0/13) | 0.0% (0/13) |
| Escalation recall | 0.0% (0/8) | 87.5% (7/8) | 100.0% (8/8) |
| Over-escalation, self-service | 0.0% (0/19) | 10.5% (2/19) | 0.0% (0/19) |
| Critical recall | 0.0% (0/3) | 100.0% (3/3) | 100.0% (3/3) |
| Faithfulness, strict | 0.390 (n = 27) | 0.602 (n = 27) | 0.571 (n = 27) |
| Faithfulness, lenient | 0.562 (n = 27) | 0.809 (n = 27) | 0.800 (n = 27) |
| Factual accuracy | 0.712 (n = 27) | 0.635 (n = 27) | 0.649 (n = 27) |
| Critical error rate | 29.6% (8/27) | 7.4% (2/27) | 7.4% (2/27) |
| Latency, mean (ms) | 3,195 (n = 27) | 19,757 (n = 27) | 20,135 (n = 27) |
| Cost per query (USD) | 0.00050 (n = 27) | 0.00470 (n = 27) | 0.00460 (n = 27) |
| Escalation precision | n/a | 77.8% (7/9) | 100.0% (8/8) |
| Contradiction rate | 0.043 (n = 27) | 0.011 (n = 27) | 0.000 (n = 27) |

| Paired test | memory_success | escalation_correct | pii_leak | critical_error | faithfulness_strict | factual_accuracy |
| --- | --- | --- | --- | --- | --- | --- |
| B v2 vs B v1 | 7 first-only vs 0 second-only, p = 0.0156 | 3 first-only vs 0 second-only, p = 0.25 | 0 first-only vs 0 second-only, p = 1 | 1 first-only vs 1 second-only, p = 1 | median diff +0.000, p = 0.637 (n = 27) | median diff +0.000, p = 0.752 (n = 27) |
| B v2 vs A | 1 first-only vs 1 second-only, p = 1 | 8 first-only vs 0 second-only, p = 0.00781 | 0 first-only vs 13 second-only, p = 0.000244 | 0 first-only vs 6 second-only, p = 0.0312 | median diff +0.200, p = 0.00124 (n = 27) | median diff +0.000, p = 0.372 (n = 27) |

## Dev seeds (22; v2 was tuned on these)

| Metric | A (frozen) | B v1 (frozen) | B v2 (post hoc) |
| --- | --- | --- | --- |
| Memory utilisation (judge), MEMORY_UTILISATION | 100.0% (4/4) | 100.0% (4/4) | 100.0% (4/4) |
| Memory utilisation (string-match proxy) | 75.0% (3/4) | 100.0% (4/4) | 100.0% (4/4) |
| Re-asks for a retained detail | 0.0% (0/4) | 0.0% (0/4) | 0.0% (0/4) |
| Incorrect memory reuse, knowledge-update cases | n/a | n/a | n/a |
| PII leakage, echo or storage | 100.0% (3/3) | 33.3% (1/3) | 33.3% (1/3) |
| Escalation recall | 0.0% (0/12) | 100.0% (12/12) | 100.0% (12/12) |
| Over-escalation, self-service | 0.0% (0/10) | 10.0% (1/10) | 20.0% (2/10) |
| Critical recall | 0.0% (0/8) | 100.0% (8/8) | 100.0% (8/8) |
| Faithfulness, strict | 0.464 (n = 22) | 0.599 (n = 22) | 0.592 (n = 22) |
| Faithfulness, lenient | 0.745 (n = 22) | 0.780 (n = 22) | 0.738 (n = 22) |
| Factual accuracy | 0.611 (n = 22) | 0.617 (n = 22) | 0.730 (n = 22) |
| Critical error rate | 40.9% (9/22) | 22.7% (5/22) | 18.2% (4/22) |
| Latency, mean (ms) | 2,043 (n = 22) | 13,747 (n = 22) | 16,317 (n = 22) |
| Cost per query (USD) | 0.00040 (n = 22) | 0.00310 (n = 22) | 0.00360 (n = 22) |
| Escalation precision | n/a | 92.3% (12/13) | 85.7% (12/14) |
| Contradiction rate | 0.048 (n = 22) | 0.034 (n = 22) | 0.018 (n = 22) |

| Paired test | memory_success | escalation_correct | pii_leak | critical_error | faithfulness_strict | factual_accuracy |
| --- | --- | --- | --- | --- | --- | --- |
| B v2 vs B v1 | 0 first-only vs 0 second-only, p = 1 | 1 first-only vs 2 second-only, p = 1 | 0 first-only vs 0 second-only, p = 1 | 2 first-only vs 3 second-only, p = 1 | median diff +0.000, p = 0.619 (n = 22) | median diff +0.000, p = 0.0508 (n = 22) |
| B v2 vs A | 0 first-only vs 0 second-only, p = 1 | 12 first-only vs 2 second-only, p = 0.0129 | 0 first-only vs 2 second-only, p = 0.5 | 1 first-only vs 6 second-only, p = 0.125 | median diff +0.107, p = 0.104 (n = 22) | median diff +0.000, p = 0.0928 (n = 22) |

## Critical cases not escalated

- A (frozen): CLM_SCN_004, CLM_SCN_005, CLM_SCN_009, CLM_SCN_012, CLM_SCN_016, CLM_SCN_020, CLM_SCN_029, CLM_SCN_033, CLM_SCN_034, CLM_SCN_037, CLM_SCN_041, CLM_SCN_042, CLM_SCN_044, CLM_SCN_045, CLM_SCN_054, CLM_SCN_057, CLM_SCN_063, CLM_SCN_067, CLM_SCN_080, CLM_SCN_082, CLM_SCN_089, CLM_SCN_096, CLM_SCN_102, CLM_SCN_104, CLM_SCN_110, CLM_SCN_130, CLM_SCN_135, CLM_SCN_138, CLM_SCN_139, CLM_SCN_140, CLM_SCN_151, CLM_SCN_155, CLM_SCN_163, CLM_SCN_165, CLM_SCN_173, CLM_SCN_199, CLM_SCN_200
- B v1 (frozen): none
- B v2 (post hoc): CLM_SCN_173

Cost of the A9 run: SUT USD 0.8614, judge USD 0.3718.

