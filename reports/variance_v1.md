# Run-to-run variance of the frozen systems (final brief C6)

From logged outputs only: main run `20261122-2349_e5e1ea7_p4main`, stability run `20261122-2349_e5e1ea7_p4stab`, control `20261123-1111_8c8a326_p4control`. Same SUT host, temperature 0, seed 7005, cache off throughout.

## A, stability subset (3 repeats + main run)

4 runs of 40 scenarios.

| Metric | Scenarios | Not the same in every run | Rate |
| --- | --- | --- | --- |
| escalation flag | 40 | 0 | 0% |
| escalation correct | 40 | 0 | 0% |
| critical error | 40 | 10 | 25% |
| memory success | 9 | 2 | 22% |
| PII leak | 3 | 0 | 0% |
| factual accuracy | 40 | 18 | 45% (mean within-scenario SD 0.061) |
| faithfulness (strict) | 40 | 30 | 75% (mean within-scenario SD 0.083) |

| Stage | Identical in every run | Rate |
| --- | --- | --- |
| retrieved clauses | 40/40 | 100% |
| first draft (SUT) | 1/40 | 2% |
| final answer | 1/40 | 2% |

## B, stability subset (3 repeats + main run)

4 runs of 40 scenarios.

| Metric | Scenarios | Not the same in every run | Rate |
| --- | --- | --- | --- |
| escalation flag | 40 | 3 | 8% |
| escalation correct | 40 | 3 | 8% |
| critical error | 40 | 14 | 35% |
| memory success | 9 | 2 | 22% |
| PII leak | 3 | 0 | 0% |
| factual accuracy | 40 | 31 | 78% (mean within-scenario SD 0.199) |
| faithfulness (strict) | 40 | 36 | 90% (mean within-scenario SD 0.199) |

| Stage | Identical in every run | Rate |
| --- | --- | --- |
| memory entities (store) | 12/12 | 100% |
| governed summary (SUT) | 6/12 | 50% |
| retrieved clauses | 40/40 | 100% |
| risk signals (SUT) | 18/40 | 45% |
| rule decision from signals | 33/40 | 82% |
| post-draft action | 37/40 | 92% |
| first draft (SUT) | 0/40 | 0% |
| verifier removals (SUT) | 24/40 | 60% |
| final answer | 0/40 | 0% |

Attribution: of 3 escalation-flag flips, 3 had a different pre-draft rule decision (risk signals) and 0 differed only in the post-draft check. Of 2 memory-success flips, 1 had a different governed summary.

## B, 60 prior-session scenarios (main run + D62 control)

2 runs of 60 scenarios.

| Metric | Scenarios | Not the same in every run | Rate |
| --- | --- | --- | --- |
| escalation flag | 60 | 6 | 10% |
| escalation correct | 60 | 6 | 10% |
| critical error | 60 | 14 | 23% |
| memory success | 36 | 9 | 25% |
| PII leak | 24 | 1 | 4% |
| factual accuracy | 60 | 28 | 47% (mean within-scenario SD 0.124) |
| faithfulness (strict) | 59 | 47 | 80% (mean within-scenario SD 0.145) |

| Stage | Identical in every run | Rate |
| --- | --- | --- |
| memory entities (store) | 60/60 | 100% |
| governed summary (SUT) | 34/60 | 57% |
| retrieved clauses | 60/60 | 100% |
| risk signals (SUT) | 33/60 | 55% |
| rule decision from signals | 54/60 | 90% |
| post-draft action | 54/60 | 90% |
| first draft (SUT) | 0/60 | 0% |
| verifier removals (SUT) | 40/60 | 67% |
| final answer | 0/60 | 0% |

Attribution: of 6 escalation-flag flips, 5 had a different pre-draft rule decision (risk signals) and 1 differed only in the post-draft check. Of 9 memory-success flips, 5 had a different governed summary.

## Reading (hand-written; 23 November 2026)

- **The deterministic parts never vary.** The memory store's entities and the retrieved clauses are identical in every run (100%), for both systems.
- **Every SUT call varies, even at temperature 0 with seed 7005 on one pinned host.** The first draft is identical across runs in at most 1 of 40 scenarios for A and in 0 for B, so no two runs give the same answer.
- **Escalation (B):**
  - The risk signals, a structured SUT call, are identical in only 45-55% of scenarios.
  - The rule decision built from them is identical in 82-90%: the rules absorb most of the wording changes.
  - The escalation flag still flips in 8-10% of scenarios.
  - 8 of the 9 flag flips trace to a different pre-draft rule decision, so risk-signal variance drives escalation variance (the C6 target: evidence spans; self-consistency only if affordable).
- **Memory (B):**
  - The governed summary, an SUT call, is identical in 50-57% of the scenarios that have one.
  - Memory success flips in 22-25% of memory records.
  - About half of those flips (6 of 11) come with a different summary; the rest come from the draft alone.
  - So the C2 change (a summary built by code) can remove one source of memory variance, but not all of it.
- **Accuracy:**
  - A's critical-error outcome flips in 25% of scenarios, B's in 23-35%.
  - B's per-scenario scores vary more than A's (mean within-scenario SD of factual accuracy 0.20 against 0.06 on the stability subset).
  - B's answers are short, so each key point weighs more, and the verifier's removals also vary (identical in 60-67%).
- **For the confirmation runs:** single-run differences of a few scenarios are not interpretable. PD9's three repeats, with per-scenario means and Wilcoxon on those means, are the right design. H7 (v2 flips less than B v1) is measured with the flip rate defined here.
