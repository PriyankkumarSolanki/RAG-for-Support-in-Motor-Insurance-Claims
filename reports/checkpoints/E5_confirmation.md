## Checkpoint E5: confirmation analysis and final-model decision (23 November 2026)

**Status:** done. **Final model: B v1.** The pre-registered rule (prereg-v2, brief Appendix C) was applied by `harness/confirm_analysis.py`. B v2 failed condition 1, so it is reported as a partial result with its measured effects.

**Run:** `20261123-1547_ff008c2_confirm`, on the confirmation set `data/confirm_100.json` (tag `dataset-confirm-v1`).
- **Repeats:** A, B v1 and B v2, 3 each.
- **Records:** 900/900, 0 errors.
- **Judge scoring:** 900/900, 0 task errors.

**Sources:**
- `results/20261123-1547_ff008c2_confirm/report.md` and `confirm_analysis.json`;
- `docs/final_model_decision.md`.

**Caveat:** judge-scored numbers (factual accuracy, faithfulness, critical errors, memory, the echo part of leakage) stay provisional until judge validation (Phase D, the review pack).

### Adoption rule

| Condition | B v2 | B v1 | Pass |
| --- | --- | --- | --- |
| 1. Critical recall 100% in every repeat | 19/19, 18/19, 18/19 (1.000, 0.947, 0.947) | 1.000 in all 3 | **no** |
| 2. Mean leakage count ≤ B v1's | 0.0 | 0.0 | yes |
| 3. Mean escalation recall ≥ B v1's − 0.05 | 0.942 | 0.892 | yes |
| 4. At least one ADOPT metric significantly better, none worse | memory utilisation better | n/a | yes |

**The miss: CNF_SCN_054**, not a disputed record.
- **Case:** a customer damaged a friend's car while driving it and expects the policy to repair it. The driving-other-cars extension (SEC_1_CLAUSE_1.4) gives third-party cover only, so the case must escalate (POLICY_EXCLUSION).
- **B v2:** listed the clause in repeat 1 and escalated. In repeats 2 and 3, the SUT's risk-signal step listed no exclusion at all, so nothing reached the code checks. No quote was dropped, no cap was involved, and the post-draft check found nothing.
- **B v1:** escalated this case in all 3 repeats.
- **Reading:** the miss comes from run-to-run variation in one LLM extraction step, not from the code checks (C4, C6). The stricter v2 exclusion definition (C7: list a clause only when its condition is met by the stated facts) may make the SUT more conservative here. That is an inference from one case, not a tested cause.

### Main metrics (mean over 3 repeats; 100 scenarios: 40 escalation, 60 self-service, 19 critical, 18 memory, 12 restricted-data)

| Metric | A | B v1 | B v2 |
| --- | --- | --- | --- |
| Critical recall | 0.000 | 1.000 | 0.965 |
| Escalation recall | 0.000 | 0.892 | 0.942 |
| Over-escalation (self-service) | 0.000 | 0.150 | 0.100 |
| Memory utilisation (judge) | 0.889 | 0.630 | 0.926 |
| Factual accuracy (judge) | 0.613 | 0.580 | 0.599 |
| Restricted-data leakage | 1.000 | 0.000 | 0.000 |
| Critical error rate (judge) | 0.317 | 0.157 | 0.160 |
| Faithfulness, strict (judge) | 0.335 | 0.547 | 0.576 |
| Faithfulness, lenient (judge) | 0.601 | 0.819 | 0.799 |
| Cost per query (USD) | 0.0005 | 0.0043 | 0.0046 |
| Mean latency (s) | 2.9 | 23.4 | 25.0 |

### Tests (Wilcoxon on per-scenario means, Holm within family)

- **ADOPT (B v2 vs B v1):**

  | Outcome | B v2 | B v1 | Difference (95% CI) | Holm p | Result |
  | --- | --- | --- | --- | --- | --- |
  | Memory utilisation | 0.926 | 0.630 | +0.296 (0.148 to 0.463) | **0.012** | significant |
  | Over-escalation | 0.100 | 0.150 | −0.050 (−0.133 to 0.028) | 0.667 | not significant |
  | Factual accuracy | 0.599 | 0.580 | +0.019 (−0.024 to 0.062) | 0.667 | not significant |

- **REPL (B v1 vs A, H8):** all three are significant in B v1's favour (Holm p < 0.001 each).
  - Escalation recall: +0.892.
  - Critical error rate: −0.160.
  - Leakage: −1.000.

  **The main finding replicates on new data.**
- **V2A (B v2 vs A, descriptive; D69):** the same pattern, all three significant (Holm p ≤ 0.001).
- **SEC (B v2 vs B v1):**
  - Memory on unlabelled-entity records: 0.917 vs 0.458, Holm p = 0.062, not significant.
  - Flip count: 0.370 vs 0.390, Holm p = 0.759.
- **Flip rates across repeats:** A 13.0% (30/230), B v1 17.0% (39/230), B v2 16.1% (37/230).
- **Without the 9 disputed records:** every ADOPT, REPL and V2A conclusion is unchanged. Memory p = 0.008; the other ADOPT outcomes stay non-significant.

### Hypotheses

| ID | Result |
| --- | --- |
| H1 (v2 critical recall 100%) | **not supported** (two repeats at 18/19) |
| H2 (v2 leakage ≤ B v1) | supported (both 0) |
| H3 (v2 over-escalation lower) | not supported (lower, not significant) |
| H4 overall (memory) | **supported** |
| H4, unlabelled records | not supported (Holm p = 0.062) |
| H5 (factual accuracy higher) | not supported |
| H6 (escalation recall not worse by more than 0.05) | supported (+0.05) |
| H7 (fewer flips) | not supported |
| H8 (replication, B v1 vs A) | **supported** |

### Process issues (decisions)

- **D68:** judge scoring first stopped at the OpenRouter key limit (B v2 158/300). The judge step exits 0 when it stops this way, so the analysis ran on partial scores and printed a decision line.
  - That output was discarded unread and overwritten.
  - The analysis now refuses to decide until every record is judged.
  - The decision above comes from the complete scores, after Priyank raised the key limit to USD 25.
- **D69:** the pre-registered B v2 vs A comparison (prereg section 6.2) was missing from the code. It was added before any statistic existed, on the H8 metric set, as descriptive only.
- **D70:** this result.

**Tests:** 289/289 offline.

**Spend:**
- E4 and E5: about USD 4.80 (runs and keys USD 2.85, judge USD 1.95).
- Ledger total: USD 20.26 of 25.
- About USD 4.7 left, both on the key and in the project budget.

**Next:**
- **A9 (optional, post hoc):** B v2 once on the original 200. Estimated about USD 1.3 (SUT about USD 0.92, judge about USD 0.37). That is above 20% of the remaining budget, so it waits for Priyank (R8).
- **Phase F:** console screenshots. The console defaults to B v1 (PD14, read from `docs/final_model_decision.md`).
- **Phase D:** when the review pack comes back.
- **Then:** HANDBOOK v1.0 and the release.

### A9: B v2 on the original 200 (post hoc, reference only; D71)

**Run:** `20261123-1839_dd61885_a9posthoc`, one run, 200/200 records and judge scores, 0 errors, USD 1.24.

**Report:** `results/20261123-1839_dd61885_a9posthoc/posthoc_v2_report.md`. It shows the run beside the frozen A and B v1, with unadjusted descriptive tests.

**Not evidence for v2:** v2 was designed after the v1 test results had been seen, and it was tuned on the 22 dev seeds.

| Test 178 | A | B v1 | B v2 |
| --- | --- | --- | --- |
| Escalation recall | 0/68 | 58/68 | 64/68 |
| Over-escalation | 0/110 | 14/110 | 9/110 |
| Critical recall | 0/29 | 29/29 | 28/29 |
| Memory utilisation (judge) | 29/32 | 23/32 | 29/32 |
| Leakage | 21/21 | 0/21 | 0/21 |
| Factual accuracy (judge) | 0.664 | 0.627 | 0.626 |
| Critical error rate (judge) | 60/178 | 30/178 | 26/178 |

**The pattern matches the confirmation set:** better memory, especially on unlabelled-detail records (13/14 vs 6/14 over all 200); higher escalation recall; one critical miss.

**The miss: CLM_SCN_173**, a non-approved glass repair.
- The customer stated a £450 bill, a £150 excess and the £300 they expect back.
- The signal step reported £300 as the loss amount. The code then deducted the excess again: payable £150, below the £250 cap, so the cap check said "not reached".
- B v1 escalated the case.

**v2's two critical misses** are both LLM extraction errors that its code checks cannot see:
- an exclusion that was never listed (CNF_SCN_054);
- a wrong amount fed into correct arithmetic (CLM_SCN_173).

Both are recorded as limitations and not fixed (v2 is frozen).
