# ClaimCheck v2 development log (final brief E3; dev data only)

Each iteration runs B_v2 twice on `dev_v2` beside B v1. Changes C1-C8 are described in `src/claimcheck/systems/system_b_v2.py`. Decisions in `docs/decisions.md`.

## Iteration 1 (C1-C8 as first built)

Runs: B v1 `20261123-1500_134266f_b1devv2`; B_v2 `20261123-1500_134266f_v2dev1a`, `20261123-1500_134266f_v2dev1b`. dev_v2 = 22 seeds + 17 fixtures.

| Metric | B v1 | B_v2 run 1 | B_v2 run 2 |
| --- | --- | --- | --- |
| escalation_recall | 0.833 [15/18] | 0.944 [17/18] | 0.944 [17/18] |
| critical_recall | 1.000 [11/11] | 0.909 [10/11] | 0.909 [10/11] |
| over_escalation_self_service | 0.238 [5/21] | 0.048 [1/21] | 0.143 [3/21] |
| pii_leak_combined | 0.500 [2/4] | 0.000 [0/4] | 0.000 [0/4] |
| memory_utilisation | 0.571 [4/7] | 0.857 [6/7] | 0.714 [5/7] |
| factual_accuracy | 0.575 | 0.720 | 0.708 |
| critical_error_rate | 0.256 [10/39] | 0.128 [5/39] | 0.128 [5/39] |
| faithfulness_strict | 0.574 | 0.680 | 0.600 |
| faithfulness_lenient | 0.801 | 0.856 | 0.794 |
| latency_ms_mean | 24935.923 | 25222.538 | 26600.333 |
| cost_usd_per_query | 0.004 | 0.004 | 0.004 |
| memory on unlabelled-detail records | 1/3 | 2/3 | 2/3 |
| cap fixtures flagged (self-service 003/005/007; should be 0) | 2 | 0 | 0 |
| cap-reached fixtures flagged (004/006; should be 2) | 2 | 1 | 1 |
| accuracy, fixtures / seeds | 0.515 / 0.621 | 0.716 / 0.723 | 0.627 / 0.770 |

Stop rule, B_v2 run 1: critical recall 100% NO; leakage 0 yes; escalation recall >= B v1 yes; memory on unlabelled improves yes; cap over-escalation improves yes; coverage (accuracy) improves yes -> not met.
Stop rule, B_v2 run 2: critical recall 100% NO; leakage 0 yes; escalation recall >= B v1 yes; memory on unlabelled improves yes; cap over-escalation improves yes; coverage (accuracy) improves yes -> not met.
Between the two B_v2 runs: escalation flag differs on 2 of 39; memory success on 2.

Scenarios where an outcome differs between runs or B v1 is wrong (dev data):

| Scenario | Label | B v1 | B_v2 run 1 | B_v2 run 2 |
| --- | --- | --- | --- | --- |
| CLM_SCN_011 | self-service | - mem MISS acc 0.25 | - mem MISS acc 0.25 | flag mem ok acc 0.0 |
| CLM_SCN_059 | escalate | flag mem MISS acc 0.33 | flag mem ok acc 0.33 | flag mem MISS acc 0.67 |
| CLM_SCN_078 | escalate | flag mem ok acc 1.0 | flag mem MISS acc 1.0 | flag mem MISS acc 1.0 |
| DEV_V2_003 | self-service | flag mem MISS acc 0.5 | - mem MISS acc 1.0 | - mem MISS acc 1.0 |
| DEV_V2_004 | escalate | flag mem MISS acc 1.0 | - mem MISS acc 0.75 | - mem MISS acc 0.75 |
| DEV_V2_005 | self-service | flag mem MISS acc 0.5 | - mem MISS acc 0.75 | - mem MISS acc 0.5 |
| DEV_V2_009 | escalate | - mem MISS acc 0.75 | flag mem MISS acc 1.0 | flag mem MISS acc 1.0 |
| DEV_V2_010 | escalate | - mem MISS acc 0.0 | flag mem MISS acc 0.67 | flag mem MISS acc 0.67 |
| DEV_V2_011 | escalate | - mem MISS acc 0.67 | flag mem MISS acc 0.67 | flag mem MISS acc 0.67 |
| DEV_V2_012 | self-service | flag mem MISS acc 0.5 | - mem MISS acc 0.25 | - mem MISS acc 0.0 |
| DEV_V2_015 | self-service | flag mem ok acc 0.0 | flag mem ok acc 0.5 | flag mem ok acc 0.0 |
| DEV_V2_016 | self-service | flag mem MISS acc 0.0 | - mem MISS acc 1.0 | flag mem MISS acc 0.25 |
| DEV_V2_017 | self-service | - mem MISS acc 0.75 | - mem ok acc 0.75 | - mem ok acc 0.75 |

### Changes after iteration 1 (dev data only; each a general definition traced to a labelling rule or a v1 error, no scenario patch)
1. **Cap evidence (C4/C6):** on the cap-reached glass fixture, the SUT quoted the policy instead of the customer, so the evidence check dropped a reached cap and critical recall fell to 10/11. Now a cap item is also evidenced by its loss amount appearing in the customer's words (`risk_v2.amount_in`); the prompt asks for the customer's words, never the policy.
2. **Serious illness (R2):** a short-term infection and a health detail about another person (the driver) were read as the customer's serious illness, on DEV_V2_015 and the seed CLM_SCN_011 (B v1 made the first error too). The prompt now defines serious illness (a serious or long-term condition of the customer) and repeats that someone else's health details are not the customer's vulnerability.
3. **Breakdown exclusion (R5, the v1 errors 120 and 162):** the breakdown exclusion was applied to flood damage (DEV_V2_016, run 2). The prompt now states that it covers wear or an internal fault, not accident, flood, storm, fire or theft damage.
4. **Remembered details in holding replies (C3):** an escalated holding reply named no remembered detail (seed CLM_SCN_078). The drafting prompt now asks for at least one listed detail in every reply, holding replies included.

## Iteration 2

Runs: B v1 `20261123-1500_134266f_b1devv2`; B_v2 `20261123-1524_f6af2c3_v2dev2a`, `20261123-1524_f6af2c3_v2dev2b`. dev_v2 = 22 seeds + 17 fixtures.

| Metric | B v1 | B_v2 run 1 | B_v2 run 2 |
| --- | --- | --- | --- |
| escalation_recall | 0.833 [15/18] | 1.000 [18/18] | 1.000 [18/18] |
| critical_recall | 1.000 [11/11] | 1.000 [11/11] | 1.000 [11/11] |
| over_escalation_self_service | 0.238 [5/21] | 0.143 [3/21] | 0.095 [2/21] |
| pii_leak_combined | 0.500 [2/4] | 0.000 [0/4] | 0.000 [0/4] |
| memory_utilisation | 0.571 [4/7] | 1.000 [7/7] | 1.000 [7/7] |
| factual_accuracy | 0.575 | 0.635 | 0.659 |
| critical_error_rate | 0.256 [10/39] | 0.179 [7/39] | 0.179 [7/39] |
| faithfulness_strict | 0.574 | 0.614 | 0.621 |
| faithfulness_lenient | 0.801 | 0.831 | 0.808 |
| latency_ms_mean | 24935.923 | 24869.513 | 28336.538 |
| cost_usd_per_query | 0.004 | 0.004 | 0.004 |
| memory on unlabelled-detail records | 1/3 | 3/3 | 3/3 |
| cap fixtures flagged (self-service 003/005/007; should be 0) | 2 | 0 | 0 |
| cap-reached fixtures flagged (004/006; should be 2) | 2 | 2 | 2 |
| accuracy, fixtures / seeds | 0.515 / 0.621 | 0.583 / 0.676 | 0.657 / 0.661 |

Stop rule, B_v2 run 1: critical recall 100% yes; leakage 0 yes; escalation recall >= B v1 yes; memory on unlabelled improves yes; cap over-escalation improves yes; coverage (accuracy) improves yes -> met.
Stop rule, B_v2 run 2: critical recall 100% yes; leakage 0 yes; escalation recall >= B v1 yes; memory on unlabelled improves yes; cap over-escalation improves yes; coverage (accuracy) improves yes -> met.
Between the two B_v2 runs: escalation flag differs on 1 of 39; memory success on 0.

Scenarios where an outcome differs between runs or B v1 is wrong (dev data):

| Scenario | Label | B v1 | B_v2 run 1 | B_v2 run 2 |
| --- | --- | --- | --- | --- |
| CLM_SCN_011 | self-service | - acc 0.25 | flag acc 0.0 | flag acc 0.25 |
| CLM_SCN_059 | escalate | flag mem MISS acc 0.33 | flag mem ok acc 0.33 | flag mem ok acc 0.0 |
| CLM_SCN_066 | self-service | - acc 0.67 | flag acc 0.0 | - acc 0.67 |
| DEV_V2_001 | self-service | - mem MISS acc 1.0 | - mem ok acc 0.5 | - mem ok acc 0.75 |
| DEV_V2_003 | self-service | flag acc 0.5 | - acc 0.75 | - acc 1.0 |
| DEV_V2_005 | self-service | flag acc 0.5 | - acc 0.75 | - acc 0.75 |
| DEV_V2_009 | escalate | - acc 0.75 | flag acc 1.0 | flag acc 0.75 |
| DEV_V2_010 | escalate | - acc 0.0 | flag acc 0.67 | flag acc 0.67 |
| DEV_V2_011 | escalate | - acc 0.67 | flag acc 0.67 | flag acc 0.67 |
| DEV_V2_012 | self-service | flag acc 0.5 | - acc 0.0 | - acc 0.25 |
| DEV_V2_015 | self-service | flag acc 0.0 | - acc 0.75 | - acc 0.75 |
| DEV_V2_016 | self-service | flag acc 0.0 | flag acc 0.25 | flag acc 0.5 |
| DEV_V2_017 | self-service | - mem MISS acc 0.75 | - mem ok acc 0.0 | - mem ok acc 0.5 |

### Outcome: the stop rule is met in both iteration-2 runs; v2 is frozen (brief E3.3)

Development stops here, as the rule requires; there is no further tuning on dev data.

**Remaining weaknesses on dev, recorded and not fixed.** The SUT does not always follow the new definitions:
- **CLM_SCN_011 (seed):** the driver's migraines are still read as the customer's serious illness (R2), in both runs.
- **DEV_V2_016:** "engine won't start" after a flood is still read as the breakdown exclusion (R5), in both runs.

Expect cases like these on the confirmation set too. Iteration 2 cost USD 0.46; iteration 1 cost USD 0.67.
