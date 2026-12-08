# Completeness of the frozen systems (final brief C5)

Run `20261122-2349_e5e1ea7_p4main`, all 200 scenarios.

## Answer length against key-point coverage (factual accuracy)

| System | n | Mean words | Median words | Mean accuracy | Spearman rho (p) | Accuracy by length quartile (shortest to longest) |
| --- | --- | --- | --- | --- | --- | --- |
| A | 200 | 394 | 378 | 0.658 | -0.47 (3.1e-12) | 0.83 (~209 w) / 0.72 (~335 w) / 0.62 (~435 w) / 0.46 (~598 w) |
| B | 200 | 106 | 104 | 0.626 | 0.15 (0.04) | 0.47 (~69 w) / 0.73 (~94 w) / 0.68 (~116 w) / 0.62 (~146 w) |
| B_mem | 200 | 126 | 126 | 0.598 | -0.26 (0.00023) | 0.67 (~90 w) / 0.69 (~118 w) / 0.54 (~137 w) / 0.49 (~161 w) |
| B_ver | 200 | 115 | 113 | 0.558 | -0.14 (0.045) | 0.58 (~75 w) / 0.59 (~105 w) / 0.60 (~124 w) / 0.46 (~159 w) |
| B_esc | 200 | 115 | 113 | 0.666 | -0.06 (0.43) | 0.63 (~83 w) / 0.73 (~105 w) / 0.69 (~122 w) / 0.61 (~153 w) |

## Where omitted key points went (verifier systems)

| System | Answers | Key points | Never drafted | Removed by the verifier | Drafted wrongly, then removed | Contradicted in the final answer | Drafts judged |
| --- | --- | --- | --- | --- | --- | --- | --- |
| B | 200 | 790 | 196 | 51 | 13 | 39 | 115 |
| B_ver | 200 | 790 | 237 | 59 | 11 | 43 | 136 |

First drafts are judged with the frozen key-point task (cache on) only where the verified answer differs from the draft and has an omitted point; this is a diagnostic, not a metric.

## Reading (hand-written; 23 November 2026)

- **Word counts:** the same whitespace count as the Phase 4 diagnostics. The brief's "104 against 334 words" is the self-service mean; the table above covers all 200.
- **A:** the longer the answer, the lower the coverage (rho -0.47). The shortest quarter covers 0.83 of the key points and the longest 0.46. A writes its longest replies where it should refer the case instead (its accuracy on escalation cases is 0.43), so length here signals answering a question that should have been handed over.
- **B:** coverage rises only slightly with length (rho 0.15). Its shortest quarter (about 69 words) covers least (0.47).
- **Where B's 260 omitted key points went:**
  - 196 (75%) were never drafted;
  - 51 (20%) were drafted correctly and then removed by the verifier;
  - 13 (5%) were drafted wrongly and then removed.

  Another 39 points are contradicted in B's final answers. B_ver shows the same pattern (237 / 59 / 11, plus 43 contradicted).
- **For v2 (C5):**
  - The verifier costs B at most 51 of 790 key points (about 6.5 points of factual accuracy). Repairing with the full clause text before removing anything targets those.
  - The larger gap is in drafting (196 points). Extracting the customer's questions and requiring each one to be answered or referred targets that.
  - Both are checked on dev data before adoption (E3).
- **Cost:** USD 0.06 (frozen judge, key-point task, 251 first drafts; run ID `completeness-v1`).
