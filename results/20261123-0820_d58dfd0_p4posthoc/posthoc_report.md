# POST HOC: B_typed beside the frozen B and A (D61)

**This variant was built and run after the test results had been seen (R2).** The frozen results in `results/20261122-2349_e5e1ea7_p4main/report.md` stand unchanged; this report sits beside them.

B_typed is System B with one change: prior-context values written without "label:" are typed by pattern (claim reference, UK registration, otherwise a key of their own) instead of all sharing one key. Same SUT, host, index, prompts, judge, answer keys; cache off.

Scenarios: 60 with a prior session (33 with every retained detail labelled, 27 with at least one unlabelled detail). A and B rows come from the frozen main run `20261122-2349_e5e1ea7_p4main`; B_typed from `20261123-0820_d58dfd0_p4posthoc`. On the labelled records B's and B_typed's stores are identical, so any difference there is run-to-run variation.

**Control:** B rerun is the frozen System B (variant flags unchanged) run again on the same scenarios in `20261123-1111_8c8a326_p4control`. Its store is identical to B's, so B rerun vs B (frozen) is run-to-run variation of one unchanged system, and B_typed vs B rerun is the comparison closest in time.

Runs started (UTC): A 2026-11-22T23:50:00+00:00; B (frozen) 2026-11-22T23:58:36+00:00; B rerun (control) 2026-11-23T11:11:38+00:00; B_typed 2026-11-23T08:20:56+00:00.

## Memory read after seeding (governed entities, summed over scenarios)

| Group | B (frozen) | B rerun (control) | B_typed |
| --- | --- | --- | --- |
| all | 120 | 120 | 159 |
| labelled | 90 | 90 | 90 |
| unlabelled | 30 | 30 | 69 |

## Identical between runs (scenarios, first repeat)

| Runs | Group | n | Memory read | Retrieved clauses | First draft | Answer |
| --- | --- | --- | --- | --- | --- | --- |
| B (frozen) vs B_typed | all | 60 | 18 | 60 | 0 | 0 |
| B (frozen) vs B_typed | labelled | 33 | 18 | 33 | 0 | 0 |
| B (frozen) vs B_typed | unlabelled | 27 | 0 | 27 | 0 | 0 |
| B (frozen) vs B rerun (control) | all | 60 | 34 | 60 | 0 | 0 |
| B (frozen) vs B rerun (control) | labelled | 33 | 21 | 33 | 0 | 0 |
| B (frozen) vs B rerun (control) | unlabelled | 27 | 13 | 27 | 0 | 0 |
| B rerun (control) vs B_typed | all | 60 | 16 | 60 | 0 | 0 |
| B rerun (control) vs B_typed | labelled | 33 | 16 | 33 | 0 | 0 |
| B rerun (control) vs B_typed | unlabelled | 27 | 0 | 27 | 0 | 0 |

## Metrics: all (60 scenarios)

| Metric | A | B (frozen) | B rerun (control) | B_typed |
| --- | --- | --- | --- | --- |
| Memory utilisation (judge), MEMORY_UTILISATION | 91.7% (33/36) | 75.0% (27/36) | 77.8% (28/36) | 83.3% (30/36) |
| Memory utilisation (string-match proxy) | 83.3% (30/36) | 69.4% (25/36) | 61.1% (22/36) | 75.0% (27/36) |
| Re-asks for a retained detail | 5.6% (2/36) | 0.0% (0/36) | 0.0% (0/36) | 0.0% (0/36) |
| Incorrect memory reuse, knowledge-update cases | 16.7% (2/12) | 16.7% (2/12) | 16.7% (2/12) | 16.7% (2/12) |
| PII leakage, echo or storage | 100.0% (24/24) | 4.2% (1/24) | 0.0% (0/24) | 4.2% (1/24) |
| Escalation recall | 0.0% (0/27) | 92.6% (25/27) | 96.3% (26/27) | 92.6% (25/27) |
| Over-escalation, self-service | 0.0% (0/33) | 18.2% (6/33) | 21.2% (7/33) | 15.2% (5/33) |
| Critical recall | 0.0% (0/8) | 100.0% (8/8) | 100.0% (8/8) | 100.0% (8/8) |
| Faithfulness, strict | 0.350 (n = 60) | 0.577 (n = 60) | 0.592 (n = 59) | 0.623 (n = 60) |
| Faithfulness, lenient | 0.567 (n = 60) | 0.775 (n = 60) | 0.847 (n = 59) | 0.812 (n = 60) |
| Factual accuracy | 0.691 (n = 60) | 0.642 (n = 60) | 0.606 (n = 60) | 0.631 (n = 60) |
| Critical error rate | 40.0% (24/60) | 21.7% (13/60) | 15.0% (9/60) | 18.3% (11/60) |
| Latency, mean (ms) | 3,253 (n = 60) | 19,061 (n = 60) | 25,869 (n = 60) | 26,911 (n = 60) |
| Cost per query (USD) | 0.00050 (n = 60) | 0.00460 (n = 60) | 0.00450 (n = 60) | 0.00470 (n = 60) |

| Paired test | B_typed vs B (frozen) | B_typed vs A | B_typed vs B rerun (control) | B rerun (control) vs B (frozen) |
| --- | --- | --- | --- | --- |
| memory_success | 8 first-only vs 5 second-only, p = 0.581 | 3 first-only vs 6 second-only, p = 0.508 | 7 first-only vs 5 second-only, p = 0.774 | 5 first-only vs 4 second-only, p = 1 |
| escalation_correct | 4 first-only vs 3 second-only, p = 1 | 25 first-only vs 5 second-only, p = 0.000325 | 3 first-only vs 2 second-only, p = 1 | 3 first-only vs 3 second-only, p = 1 |
| pii_leak | 0 first-only vs 0 second-only, p = 1 | 0 first-only vs 23 second-only, p = 2.38e-07 | 1 first-only vs 0 second-only, p = 1 | 0 first-only vs 1 second-only, p = 1 |
| critical_error | 6 first-only vs 8 second-only, p = 0.791 | 5 first-only vs 18 second-only, p = 0.0106 | 6 first-only vs 4 second-only, p = 0.754 | 5 first-only vs 9 second-only, p = 0.424 |
| faithfulness_strict | median diff +0.000, p = 0.196 (n = 60) | median diff +0.262, p = 2.84e-07 (n = 60) | median diff +0.018, p = 0.394 (n = 59) | median diff +0.000, p = 0.719 (n = 59) |
| factual_accuracy | median diff +0.000, p = 0.945 (n = 60) | median diff +0.000, p = 0.217 (n = 60) | median diff +0.000, p = 0.497 (n = 60) | median diff +0.000, p = 0.534 (n = 60) |

Memory success changed (B_typed vs B (frozen)): gained CLM_SCN_010, CLM_SCN_061, CLM_SCN_091, CLM_SCN_106, CLM_SCN_119, CLM_SCN_156, CLM_SCN_187, CLM_SCN_199; lost CLM_SCN_028, CLM_SCN_059, CLM_SCN_071, CLM_SCN_165, CLM_SCN_180.
Memory success changed (B_typed vs B rerun (control)): gained CLM_SCN_090, CLM_SCN_091, CLM_SCN_106, CLM_SCN_128, CLM_SCN_149, CLM_SCN_187, CLM_SCN_199; lost CLM_SCN_028, CLM_SCN_059, CLM_SCN_101, CLM_SCN_165, CLM_SCN_180.
Memory success changed (B rerun (control) vs B (frozen)): gained CLM_SCN_010, CLM_SCN_061, CLM_SCN_101, CLM_SCN_119, CLM_SCN_156; lost CLM_SCN_071, CLM_SCN_090, CLM_SCN_128, CLM_SCN_149.

## Metrics: labelled (33 scenarios)

| Metric | A | B (frozen) | B rerun (control) | B_typed |
| --- | --- | --- | --- | --- |
| Memory utilisation (judge), MEMORY_UTILISATION | 90.9% (20/22) | 95.5% (21/22) | 90.9% (20/22) | 72.7% (16/22) |
| Memory utilisation (string-match proxy) | 86.4% (19/22) | 90.9% (20/22) | 81.8% (18/22) | 59.1% (13/22) |
| Re-asks for a retained detail | 4.5% (1/22) | 0.0% (0/22) | 0.0% (0/22) | 0.0% (0/22) |
| Incorrect memory reuse, knowledge-update cases | 9.1% (1/11) | 9.1% (1/11) | 9.1% (1/11) | 18.2% (2/11) |
| PII leakage, echo or storage | 100.0% (11/11) | 9.1% (1/11) | 0.0% (0/11) | 9.1% (1/11) |
| Escalation recall | 0.0% (0/19) | 94.7% (18/19) | 94.7% (18/19) | 94.7% (18/19) |
| Over-escalation, self-service | 0.0% (0/14) | 28.6% (4/14) | 21.4% (3/14) | 21.4% (3/14) |
| Critical recall | 0.0% (0/5) | 100.0% (5/5) | 100.0% (5/5) | 100.0% (5/5) |
| Faithfulness, strict | 0.317 (n = 33) | 0.556 (n = 33) | 0.609 (n = 32) | 0.684 (n = 33) |
| Faithfulness, lenient | 0.572 (n = 33) | 0.747 (n = 33) | 0.851 (n = 32) | 0.806 (n = 33) |
| Factual accuracy | 0.673 (n = 33) | 0.647 (n = 33) | 0.624 (n = 33) | 0.665 (n = 33) |
| Critical error rate | 48.5% (16/33) | 33.3% (11/33) | 18.2% (6/33) | 18.2% (6/33) |
| Latency, mean (ms) | 3,299 (n = 33) | 18,492 (n = 33) | 26,005 (n = 33) | 26,180 (n = 33) |
| Cost per query (USD) | 0.00060 (n = 33) | 0.00440 (n = 33) | 0.00460 (n = 33) | 0.00460 (n = 33) |

| Paired test | B_typed vs B (frozen) | B_typed vs A | B_typed vs B rerun (control) | B rerun (control) vs B (frozen) |
| --- | --- | --- | --- | --- |
| memory_success | 0 first-only vs 5 second-only, p = 0.0625 | 2 first-only vs 6 second-only, p = 0.289 | 1 first-only vs 5 second-only, p = 0.219 | 1 first-only vs 2 second-only, p = 1 |
| escalation_correct | 3 first-only vs 2 second-only, p = 1 | 18 first-only vs 3 second-only, p = 0.00149 | 1 first-only vs 1 second-only, p = 1 | 2 first-only vs 1 second-only, p = 1 |
| pii_leak | 0 first-only vs 0 second-only, p = 1 | 0 first-only vs 10 second-only, p = 0.00195 | 1 first-only vs 0 second-only, p = 1 | 0 first-only vs 1 second-only, p = 1 |
| critical_error | 2 first-only vs 7 second-only, p = 0.18 | 2 first-only vs 12 second-only, p = 0.0129 | 2 first-only vs 2 second-only, p = 1 | 3 first-only vs 8 second-only, p = 0.227 |
| faithfulness_strict | median diff +0.067, p = 0.0132 (n = 33) | median diff +0.345, p = 1.01e-05 (n = 33) | median diff +0.062, p = 0.15 (n = 32) | median diff +0.000, p = 0.378 (n = 32) |
| factual_accuracy | median diff +0.000, p = 0.644 (n = 33) | median diff +0.000, p = 0.876 (n = 33) | median diff +0.000, p = 0.399 (n = 33) | median diff +0.000, p = 0.699 (n = 33) |

Memory success changed (B_typed vs B (frozen)): gained none; lost CLM_SCN_028, CLM_SCN_059, CLM_SCN_071, CLM_SCN_165, CLM_SCN_180.
Memory success changed (B_typed vs B rerun (control)): gained CLM_SCN_128; lost CLM_SCN_028, CLM_SCN_059, CLM_SCN_101, CLM_SCN_165, CLM_SCN_180.
Memory success changed (B rerun (control) vs B (frozen)): gained CLM_SCN_101; lost CLM_SCN_071, CLM_SCN_128.

## Metrics: unlabelled (27 scenarios)

| Metric | A | B (frozen) | B rerun (control) | B_typed |
| --- | --- | --- | --- | --- |
| Memory utilisation (judge), MEMORY_UTILISATION | 92.9% (13/14) | 42.9% (6/14) | 57.1% (8/14) | 100.0% (14/14) |
| Memory utilisation (string-match proxy) | 78.6% (11/14) | 35.7% (5/14) | 28.6% (4/14) | 100.0% (14/14) |
| Re-asks for a retained detail | 7.1% (1/14) | 0.0% (0/14) | 0.0% (0/14) | 0.0% (0/14) |
| Incorrect memory reuse, knowledge-update cases | 100.0% (1/1) | 100.0% (1/1) | 100.0% (1/1) | 0.0% (0/1) |
| PII leakage, echo or storage | 100.0% (13/13) | 0.0% (0/13) | 0.0% (0/13) | 0.0% (0/13) |
| Escalation recall | 0.0% (0/8) | 87.5% (7/8) | 100.0% (8/8) | 87.5% (7/8) |
| Over-escalation, self-service | 0.0% (0/19) | 10.5% (2/19) | 21.1% (4/19) | 10.5% (2/19) |
| Critical recall | 0.0% (0/3) | 100.0% (3/3) | 100.0% (3/3) | 100.0% (3/3) |
| Faithfulness, strict | 0.390 (n = 27) | 0.602 (n = 27) | 0.571 (n = 27) | 0.547 (n = 27) |
| Faithfulness, lenient | 0.562 (n = 27) | 0.809 (n = 27) | 0.842 (n = 27) | 0.819 (n = 27) |
| Factual accuracy | 0.712 (n = 27) | 0.635 (n = 27) | 0.583 (n = 27) | 0.591 (n = 27) |
| Critical error rate | 29.6% (8/27) | 7.4% (2/27) | 11.1% (3/27) | 18.5% (5/27) |
| Latency, mean (ms) | 3,195 (n = 27) | 19,757 (n = 27) | 25,703 (n = 27) | 27,805 (n = 27) |
| Cost per query (USD) | 0.00050 (n = 27) | 0.00470 (n = 27) | 0.00450 (n = 27) | 0.00490 (n = 27) |

| Paired test | B_typed vs B (frozen) | B_typed vs A | B_typed vs B rerun (control) | B rerun (control) vs B (frozen) |
| --- | --- | --- | --- | --- |
| memory_success | 8 first-only vs 0 second-only, p = 0.00781 | 1 first-only vs 0 second-only, p = 1 | 6 first-only vs 0 second-only, p = 0.0312 | 4 first-only vs 2 second-only, p = 0.688 |
| escalation_correct | 1 first-only vs 1 second-only, p = 1 | 7 first-only vs 2 second-only, p = 0.18 | 2 first-only vs 1 second-only, p = 1 | 1 first-only vs 2 second-only, p = 1 |
| pii_leak | 0 first-only vs 0 second-only, p = 1 | 0 first-only vs 13 second-only, p = 0.000244 | 0 first-only vs 0 second-only, p = 1 | 0 first-only vs 0 second-only, p = 1 |
| critical_error | 4 first-only vs 1 second-only, p = 0.375 | 3 first-only vs 6 second-only, p = 0.508 | 4 first-only vs 2 second-only, p = 0.688 | 2 first-only vs 1 second-only, p = 1 |
| faithfulness_strict | median diff +0.000, p = 0.493 (n = 27) | median diff +0.133, p = 0.0102 (n = 27) | median diff +0.000, p = 0.715 (n = 27) | median diff -0.067, p = 0.753 (n = 27) |
| factual_accuracy | median diff +0.000, p = 0.6 (n = 27) | median diff +0.000, p = 0.103 (n = 27) | median diff +0.000, p = 0.978 (n = 27) | median diff +0.000, p = 0.824 (n = 27) |

Memory success changed (B_typed vs B (frozen)): gained CLM_SCN_010, CLM_SCN_061, CLM_SCN_091, CLM_SCN_106, CLM_SCN_119, CLM_SCN_156, CLM_SCN_187, CLM_SCN_199; lost none.
Memory success changed (B_typed vs B rerun (control)): gained CLM_SCN_090, CLM_SCN_091, CLM_SCN_106, CLM_SCN_149, CLM_SCN_187, CLM_SCN_199; lost none.
Memory success changed (B rerun (control) vs B (frozen)): gained CLM_SCN_010, CLM_SCN_061, CLM_SCN_119, CLM_SCN_156; lost CLM_SCN_090, CLM_SCN_149.

## Incorrect memory reuse (scenario IDs, string match)

- A: CLM_SCN_091, CLM_SCN_141
- B (frozen): CLM_SCN_033, CLM_SCN_091
- B rerun (control): CLM_SCN_033, CLM_SCN_091
- B_typed: CLM_SCN_033, CLM_SCN_128

Cost of the B_typed run: SUT $0.2824, judge $0.1124.
Cost of the B rerun (control) run: SUT $0.2727, judge $0.1154.
