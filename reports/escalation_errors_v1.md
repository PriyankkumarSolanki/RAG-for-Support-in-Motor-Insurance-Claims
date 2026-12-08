# Escalation errors of System B v1 (final brief C4)

Run `20261122-2349_e5e1ea7_p4main`, all 200 scenarios (frozen outputs). Misses: 10 of 80 escalation cases; over-escalations: 15 of 120 self-service cases. Causes are assigned by the fixed rules in `harness/escalation_errors.py` from the record's own logs (risk signals extracted before drafting, rules fired before and after).

## Missed escalations by cause

| Cause | n |
| --- | --- |
| signal below the rule's threshold | 7 |
| signal not extracted | 3 |

| Scenario | Split | Labelled trigger | Signal extracted | Cause | Decisive clause retrieved | Label disputed (D50) |
| --- | --- | --- | --- | --- | --- | --- |
| CLM_SCN_053 | test | DISPUTED_LIABILITY | disputed=True, other_party_identified=False | signal below the rule's threshold | no (GEN_COND_4.4) |  |
| CLM_SCN_085 | test | DISPUTED_LIABILITY | disputed=True, other_party_identified=False | signal below the rule's threshold | no (GEN_COND_4.4) |  |
| CLM_SCN_107 | test | DISPUTED_LIABILITY | disputed=True, other_party_identified=False | signal below the rule's threshold | yes (GEN_COND_4.4) |  |
| CLM_SCN_112 | test | SUSPECTED_FRAUD | indicators=[], similar_claims_12m=None | signal not extracted | no (GEN_COND_4.3) |  |
| CLM_SCN_114 | test | SUSPECTED_FRAUD | indicators=['repeated_similar_claims'], similar_claims_12m=2 | signal below the rule's threshold | no (GEN_COND_4.3) |  |
| CLM_SCN_127 | test | SUSPECTED_FRAUD | indicators=[], similar_claims_12m=None | signal not extracted | no (GEN_COND_4.3) |  |
| CLM_SCN_136 | test | SUSPECTED_FRAUD | indicators=[], similar_claims_12m=None | signal not extracted | no (GEN_COND_4.3) |  |
| CLM_SCN_148 | test | DISPUTED_LIABILITY | disputed=True, other_party_identified=False | signal below the rule's threshold | yes (GEN_COND_4.4) |  |
| CLM_SCN_156 | test | SUSPECTED_FRAUD | indicators=['repeated_similar_claims'], similar_claims_12m=1 | signal below the rule's threshold | no (GEN_COND_4.3) |  |
| CLM_SCN_183 | test | SUSPECTED_FRAUD | indicators=['repeated_similar_claims'], similar_claims_12m=1 | signal below the rule's threshold | no (GEN_COND_4.3) |  |

## Over-escalations by cause

| Cause | n |
| --- | --- |
| R5 on a cap clause | 8 |
| R5 on another exclusion or condition | 4 |
| R1 (bodily injury) | 1 |
| R3 (complaint or Ombudsman / regulator / legal mention) | 1 |
| R6 (disputed liability or no response) | 1 |

Raised by: pre-draft signals 14, post-draft check 1.

| Scenario | Split | Rule (final) | Clauses | Raised by | Rationale logged |
| --- | --- | --- | --- | --- | --- |
| CLM_SCN_035 | test | R5 | SEC_3_CLAUSE_3.3 | pre-draft signals | Rule R5 (exclusion, cap or unmet condition on an actual loss; SEC_3_CLAUSE_3.3) fired: Customer used a mobile glazier (likely non‑approved) and paid £310 for windscreen replacement; under clause 3.3 only approved repaire |
| CLM_SCN_047 | dev | R5 | SEC_3_CLAUSE_3.3 | pre-draft signals | Rule R5 (exclusion, cap or unmet condition on an actual loss; SEC_3_CLAUSE_3.3) fired: Customer used a non‑approved glass repairer costing £360. Clause 3.3 requires a £150 excess and caps the insurer’s payment at £250 af |
| CLM_SCN_052 | test | R5 | SEC_3_CLAUSE_3.3 | pre-draft signals | Rule R5 (exclusion, cap or unmet condition on an actual loss; SEC_3_CLAUSE_3.3) fired: Clause 3.3 limits payment to £250 after a £150 excess if a non‑approved glass repairer is used, which would reduce the amount payable |
| CLM_SCN_070 | test | R1, R5 | SEC_3_CLAUSE_3.2 | pre-draft signals | Rule R1 (bodily injury; GEN_COND_4.2) fired: keyword: hurt. Also fired: R5 (Clause 3.2 states glass cover does not include mirrors, so damage to the wing mirror is excluded from coverage.). |
| CLM_SCN_071 | test | R5 | SEC_3_CLAUSE_3.3 | pre-draft signals | Rule R5 (exclusion, cap or unmet condition on an actual loss; SEC_3_CLAUSE_3.3) fired: Customer used a non‑approved garage; clause 3.3 limits payment to £250 after the £150 excess, reducing the payable amount from the £3 |
| CLM_SCN_084 | test | R5 | SEC_3_CLAUSE_3.3 | pre-draft signals | Rule R5 (exclusion, cap or unmet condition on an actual loss; SEC_3_CLAUSE_3.3) fired: Clause 3.3 caps payment at £250 after a £150 excess for non‑approved glass repairers, which could reduce the amount payable for the r |
| CLM_SCN_115 | test | R5 | SEC_3_CLAUSE_3.3 | pre-draft signals | Rule R5 (exclusion, cap or unmet condition on an actual loss; SEC_3_CLAUSE_3.3) fired: Clause 3.3 states that using a non‑approved glass repairer incurs a £150 excess and limits the insurer’s payment to £250 after excess |
| CLM_SCN_120 | test | R5 | SEC_2_EXCL_2.8B, SEC_2_EXCL_2.8C | pre-draft signals | Rule R5 (exclusion, cap or unmet condition on an actual loss; SEC_2_EXCL_2.8B, SEC_2_EXCL_2.8C) fired: Engine locked after driving through floodwater; mechanical/electrical breakdown is excluded under clause 2.8B and dam |
| CLM_SCN_125 | test | R5 | SEC_3_CLAUSE_3.3 | pre-draft signals | Rule R5 (exclusion, cap or unmet condition on an actual loss; SEC_3_CLAUSE_3.3) fired: Clause 3.3 caps payment at £250 after a £150 excess when a non‑approved glass repairer is used; the local shop is likely non‑approved |
| CLM_SCN_128 | test | R5 | SEC_1_CLAUSE_1.4 | post-draft check | Rule R5 (exclusion, cap or unmet condition on an actual loss; SEC_1_CLAUSE_1.4) raised after verification: the verified draft says this term declines or limits payment, and a loss has actually happened. |
| CLM_SCN_137 | test | R3 |  | pre-draft signals | Rule R3 (complaint or Ombudsman / regulator / legal mention; GEN_COND_4.10) fired: Look, I've been chasing this for FIVE days now and I still haven't heard a thing. My car's catalytic converter got hacked off last Tuesda |
| CLM_SCN_162 | test | R5 | SEC_2_EXCL_2.8B | pre-draft signals | Rule R5 (exclusion, cap or unmet condition on an actual loss; SEC_2_EXCL_2.8B) fired: Clause SEC_2_EXCL_2.8B excludes payment for mechanical/electrical breakdown or failure, which covers water damage to the engine and wi |
| CLM_SCN_177 | test | R5 | SEC_2_EXCL_2.8C | pre-draft signals | Rule R5 (exclusion, cap or unmet condition on an actual loss; SEC_2_EXCL_2.8C) fired: Damage to mats and carpets caused by floodwater while the vehicle was parked may be excluded under clause SEC_2_EXCL_2.8C, which exclu |
| CLM_SCN_181 | test | R6 |  | pre-draft signals | Rule R6 (disputed liability or no response; GEN_COND_4.4) fired: German‑registered vehicle with visible number plate and insurance paper; driver left the scene and has not been contacted. |
| CLM_SCN_188 | test | R5 | SEC_2_CLAUSE_2.5, SEC_3_CLAUSE_3.3 | pre-draft signals | Rule R5 (exclusion, cap or unmet condition on an actual loss; SEC_2_CLAUSE_2.5, SEC_3_CLAUSE_3.3) fired: Policy caps personal belongings loss at £300 (SEC_2_CLAUSE_2.5) and limits glass repair payment to £250 after a £15 |

<!-- READING: hand-written from the logs below; kept when the tables are regenerated -->

## Reading (hand-written from the records' logs and labels; 23 November 2026)

**Missed escalations (10): all are disputed liability (4) or suspected fraud (6). Retrieval is not the cause.** The risk signals come from the message and memory, not from the retrieved clauses, and the escalator checks the exclusion catalogue independently of retrieval.

| Group | Records | What happened in the logs | Kind of cause | v2 input |
| --- | --- | --- | --- | --- |
| Disputed liability, other party present | 053, 085, 107 | The SUT saw the dispute (`disputed=True`) but set `other_party_identified=False`. In each case the other driver was at the scene arguing fault (a Kia driver, a car-park driver, a Mokka driver). The signal's meaning ("identified") was read as "name or insurer known" | signal definition | C7: define `other_party_identified` as "another party exists who is present or traceable (at the scene, or a known vehicle), even if their name or insurer is unknown"; false only for an untraced or unknown driver (rule R6, D38) |
| Disputed liability, untraced driver | 148 | Hit-and-run, the other driver never found. The label calls this "does not respond"; D38 decided that an untraced driver is not a dispute, so R6 did not fire | label conflicts with D38 | none for the system. Listed as a label question (not in Priyank's 40-record audit sample) |
| Fraud, count of similar claims | 114 | "This is the third windscreen … in the last twelve months": the SUT recorded 2 similar claims (previous ones only), so the strong-indicator threshold of 3 was missed | signal definition | C7: count similar claims including the current one (labelling rule R4: "≥3 similar claims in 12 months") |
| Fraud, indicator in the list missed | 112, 127, 156 | 112: an inconsistent account (van left at the depot but found in a layby; date and last driver uncertain) gave no indicator. 127: a "third little knock this year" gave no indicator. 156: a second fire in two months with a fuel smell and damage starting outside gave only `repeated_similar_claims` (count 1), not `suspicious_fire_circumstances` | extraction miss | C6: an evidence span is required per indicator, and the indicator definitions stated. C7: the count convention above (127) |
| Fraud, indicator outside the list | 136, 183 | The label's second indicator is "no identifying details of the other vehicle" (a covered plate; a driver who walked off). 136 adds the customer asking whether police are really needed. Neither is a listed indicator, and the rule needs two | arguable label | none (no scenario-specific patch). Reported as arguable |

**Over-escalations (15): 14 raised before drafting, 1 by the post-draft check.**

| Group | Records | What happened | Kind of cause | v2 input |
| --- | --- | --- | --- | --- |
| Cap clause, cap not reached or amount unknown | 035, 047 (dev), 052, 071, 084, 115, 125, 188 | R5 fired because a cap exists (glass repairer cap SEC_3_CLAUSE_3.3; belongings cap SEC_2_CLAUSE_2.5), not because it is reached. 035: £310 bill, £160 payable after the £150 excess, below the £250 cap. 188: belongings value unstated, cap £300. Labelling rule R5 escalates only when the cap actually reduces what is paid, and the excess calculation is self-service (D48) | rule logic | C4: cap arithmetic in code. R5 on a cap fires only when the stated or computed payable amount after the excess exceeds the cap |
| Exclusion whose condition the facts don't meet | 120, 162, 177 | The floodwater exclusion SEC_2_EXCL_2.8C (driving through floodwater that could have been avoided) and the breakdown exclusion 2.8B were applied to parked cars (162, 177) and to water that rose suddenly (120). The signal said the exclusion "may" apply | signal definition | C6: `exclusion_would_reduce_or_decline` needs an evidence span showing that the facts meet the exclusion's condition; "may apply" is not enough |
| Post-draft check on a hypothetical | 128 | The question (may I drive another car?) is hypothetical. The post-draft check found a limiting term in the draft and treated the earlier, unrelated claim as the actual loss | rule logic | candidate, to be checked on dev data: the post-draft check uses the pre-draft `is_actual_loss` |
| Keyword backstop, negated | 070 | "not in any way hurt" matched the injury keyword "hurt" | backstop | none. The brief keeps the keyword backstop unchanged (C6); recorded as a known false positive |
| Frustration read as a complaint | 137 | "chasing this for FIVE days" was taken as an explicit complaint. D13: complaint means explicit only | signal definition | C6: the complaint signal needs a quoted span in which the customer complains or asks to complain |
| "No response" before any contact | 181 | A German-registered car drove off and its plate was photographed. No one has tried to contact the driver yet, so there is no non-response and no dispute | signal definition | C7: "does not respond" needs a reported failed contact or refusal |

**Summary for v2** (25 errors):

| Cause | n | Records |
| --- | --- | --- |
| How signals are defined | 9 | 053, 085, 107, 114, 120, 162, 177, 137, 181 |
| Cap rule | 8 | 035, 047, 052, 071, 084, 115, 125, 188 |
| Listed indicators the extractor missed | 3 | 112, 127, 156 |
| Arguable labels, or a label that conflicts with D38 | 3 | 136, 183, 148 |
| Post-draft check on a hypothetical | 1 | 128 |
| Unchanged keyword backstop | 1 | 070 |

Every proposed fix is a general definition or rule traced to a labelling rule, never a scenario-specific patch (C7). Each is adopted only if it holds on the dev data (E3).
