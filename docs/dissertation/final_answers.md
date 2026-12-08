# Final answers: RQ1-RQ3 and the trade-off (facts only; Priyank writes the prose, R13)

**Sources:** every number comes from `fact_sheet.md`, the result reports it cites, or the named report file.

**Labels:**
- **primary:** A vs B v1 on `dataset-v1.0`, frozen main run `20261122-2349_e5e1ea7_p4main`, all 200 unless "test 178" is stated;
- **replication:** confirmation set, run `20261123-1547_ff008c2_confirm`, mean of 3 repeats;
- **final-model decision:** the pre-registered rule;
- **post hoc:** B_typed, its control, and A9.

**Judge-scored numbers** are marked (judge). They are judge-scored, not human-validated: the review pack was not completed (D72). Secondary evidence: cross-model agreement on the 40 review-pack answers (`reports/judge_crossmodel.md`). For example, key-point kappa against Haiku is 0.70 for Mistral Large 3 (a family used nowhere else) and 0.89 for Qwen 3.8 27B (the generator model). The A vs B direction is the same under all three judges. Deterministic numbers are final.

**Main question:** do governed memory, evidence verification and risk-based escalation make a RAG motor-claims assistant more reliable than basic RAG?

- **Answer:** yes on safety-critical reliability, at a cost.
  - B v1 refers the cases that need a human, stores no restricted data, makes fewer critical errors and states fewer unsupported policy facts than basic RAG (A). Each of these replicates on a fresh confirmation set.
  - It does not cover more of what a complete answer needs (factual accuracy is not higher).
  - Its memory use was worse than A's on the original data, because of a defect with unlabelled details.
  - It is about 7 times slower and 8 times dearer per answer.
- **Final model:** B v1, by the pre-registered rule (`docs/final_model_decision.md`, D70). The candidate B v2 improved memory significantly but missed a critical case in 2 of 3 repeats.

## RQ1: Does evidence verification improve faithfulness?

**Answer:**
- **Faithfulness:** B v1 is more faithful to the policy.
- **Critical errors:** about half as many answers contradict the answer key.
- **Factual accuracy:** not higher. The controls make answers safer, not more complete.

**Supporting numbers:**

| Measure (primary, all 200) | A | B v1 | Test |
| --- | --- | --- | --- |
| Faithfulness, strict (judge) | 0.358 | 0.556 | difference 0.198 (0.152 to 0.244), Wilcoxon, Holm p < 0.001 |
| Faithfulness, lenient (judge) | 0.610 | 0.825 | |
| Contradiction rate (judge) | 0.037 | 0.013 | |
| Critical error rate (judge) | 69/200 | 35/200 | difference -0.170 (-0.245 to -0.095), McNemar, Holm p < 0.001 |
| Factual accuracy (judge) | 0.658 | 0.626 | difference -0.032 (-0.084 to 0.018), p = 0.322 |

- **Test 178:**
  - strict faithfulness 0.345 vs 0.550;
  - critical errors 60/178 vs 30/178;
  - factual accuracy 0.664 vs 0.627.
- **Replication:** critical error rate 0.317 (A) vs 0.157 (B v1), Holm p < 0.001. Faithfulness, strict: 0.335 vs 0.547 (descriptive; not in the REPL family).
- **Ablation:** the verifier alone (B_ver) raises strict faithfulness by 0.169 (0.128 to 0.210) and lowers factual accuracy by 0.100 (-0.136 to -0.065). The escalator alone (B_esc) raises strict faithfulness by 0.211 (0.167 to 0.253) with no accuracy change (0.008, -0.034 to 0.050).
- **Why accuracy did not rise** (`reports/completeness_v1.md`), of B v1's 260 omitted key points:
  - 196 were never drafted;
  - 51 were removed by the verifier;
  - 13 were drafted wrongly and removed.

**Strength of evidence:**
- **Strong** for faithfulness and critical errors: large effects, consistent on test 178, and the critical-error effect replicates.
- **Moderate** for "accuracy not higher": a wide CI around a small difference.

**Limits:**
- An LLM judge scores all of these. It is not human-validated (D72); only the cross-model agreement supports it, and contradiction flags and absolute faithfulness levels depend on the judge.
- The answer keys were written by the judge model from the reference answers.
- One system-under-test model.
- A short booklet (31 clauses).

## RQ2: Does governed memory protect restricted data without losing useful memory?

**Answer:**
- **Leakage:** governed memory removes restricted-data leakage. B v1 stores none and echoes it once in 24 cases.
- **Memory use:** in v1 it costs useful memory on records whose retained details carry no label. That defect was found after the freeze (D60) and is fixed in B v2 (C1).

**Supporting numbers:**

| Measure (primary, all 200) | A | B v1 |
| --- | --- | --- |
| Restricted-data leakage, echo or storage (judge for echo) | 24/24 | 1/24 |
| Restricted data stored (deterministic) | 24/24 | 0/24 |
| Memory utilisation (judge) | 33/36 | 27/36 |
| Incorrect reuse of an outdated value (string match) | 2/12 | 2/12 |

- **Paired test:** PII leak, McNemar, difference -0.958 (-1.000 to -0.875), Holm p < 0.001.
- **Memory difference** B v1 minus A: -0.167 (-0.333 to 0.001).
- **Replication:** leakage 1.000 (A) vs 0.000 (B v1) in every repeat, Holm p < 0.001.
- **Memory defect** (post hoc, D61-D62), memory utilisation on records with an unlabelled detail:

  | A | B v1 | B v1 rerun | B_typed |
  | --- | --- | --- | --- |
  | 13/14 | 6/14 | 8/14 | 14/14 |

- **Final-model decision family, memory utilisation:** B v2 0.926 vs B v1 0.630, difference 0.296 (0.148 to 0.463), Holm p = 0.012. B v2 leakage 0.000.
- **A9 (post hoc):** on records with an unlabelled detail, B v2 13/14 vs B v1 6/14.

**Strength of evidence:**
- **Strong** for leakage: the storage part is deterministic, and it replicates.
- **Moderate** for the memory defect and its fix:
  - the defect has a clear mechanism;
  - the post-hoc variant and the confirmation set agree;
  - but the populations are small (14 to 36 records), and run-to-run variance is large (the unchanged B flips 9 of 36 memory outcomes between runs, `reports/variance_v1.md`).

**Limits:**
- Restricted-data and memory populations are small and synthetic.
- The echo and memory measures are judge-scored.
- The outdated-value measure is a string match, checked by hand.

## RQ3: Does risk-based escalation route the right cases to humans?

**Answer:**
- **Routing:** yes. B v1 refers most cases that need a human and every critical case, to the right team almost always.
- **Over-referral:** it also refers about one self-service case in eight.
- **Baseline:** A, with no escalation mechanism, refers none.

**Supporting numbers:**

| Measure (primary, all 200; deterministic) | A | B v1 |
| --- | --- | --- |
| Escalation recall | 0/80 | 70/80 |
| Critical recall | 0/37 | 37/37 |
| Over-escalation, self-service | 0/120 | 15/120 |
| Escalation precision | n/a | 70/85 |
| Right team, among correct referrals | n/a | 68/70 |

- **Paired test:** correct escalation decision, McNemar, difference 0.275 (0.195 to 0.355), Holm p < 0.001.
- **Errors** (`reports/escalation_errors_v1.md`):
  - 10 misses: disputed liability 4, fraud 6;
  - 15 over-escalations, 8 of them from the glass-repairer cap rule.
- **Replication:** escalation recall 0.892 (B v1) vs 0.000 (A), Holm p < 0.001. B v1 critical recall 1.000 in every repeat; over-escalation 0.150.
- **B v2** (final-model decision): escalation recall 0.942 and over-escalation 0.100 (not significantly different). Critical recall 1.000, 0.947 and 0.947, so condition 1 failed.
  - The confirmation-set miss came from an omitted exclusion (CNF_SCN_054).
  - The A9 miss came from a wrong amount fed to the cap check (CLM_SCN_173).

**Strength of evidence:**
- **Strong:** deterministic metrics, large effects, and replicated on new data.

**Limits:**
- The same person wrote the labelling rules and the escalation rules, so agreement partly reflects shared definitions.
- A has no routing flag, so its routing recall of zero is by design. D9 also scores escalation by referral wording in the answer text. On that measure A refers 43/80 escalation cases (0.5375, 95% CI 0.425-0.637) and B v1 refers 72/80 (0.900). So A's text often tells the customer that a team will help, but nothing routes the case. The hypothesis "basic RAG text-detected recall near zero" is not met.
- Labels were self-audited, with no independent expert.

## Trade-off: what do the controls cost?

**Answer:**
- **Time and cost:** about 7 times the latency and 8 times the API cost per answer.
- **Handler workload:** more than half of all answers go to a handler.
- **Main cost:** the verifier.

**Supporting numbers:**

| Measure (primary, all 200) | A | B v1 |
| --- | --- | --- |
| Mean latency (ms) | 2,560 | 17,193 |
| Cost per 1,000 answers (USD) | 0.50 | 4.10 |
| Handler review load | 0/200 | 115/200 |

- **Latency difference:** 14,634 ms (13,785 to 15,525), Wilcoxon, p < 0.001.
- **Replication, latency:** 2.9 s (A), 23.4 s (B v1), 25.0 s (B v2).
- **Replication, cost per query:** USD 0.0005 (A), 0.0043 (B v1), 0.0046 (B v2).
- **Ablation, added mean latency over A:**

  | B_ver (verifier) | B_esc (escalator) | B_mem (memory) |
  | --- | --- | --- |
  | 11,826 ms | 1,292 ms | 912 ms |

**Strength of evidence:**
- **Strong** for the direction.
- **Moderate** for the exact size: one host, measured with an ablation running in parallel (D58).

**Limits:**
- Prices and latency depend on the provider, the host and the day.
- The handler load counts every escalation or review flag, not the handler time each takes.
