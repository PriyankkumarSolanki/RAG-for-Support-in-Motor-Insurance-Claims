## Checkpoint C: completing the v1 analysis (23 November 2026)

Status: done, except RAGAS, which is deferred (A8, cut order 2) until the confirmation runs are funded.

| Brief item | Status | Where |
| --- | --- | --- |
| C1: test 178 beside all 200 for every metric | done (Phase 4) | `results/20261122-2349_e5e1ea7_p4main/tables/metrics_test.md`, report section 3 |
| C2: fairness by persona (Fisher) | done (Phase 4) | `tables/fairness_*.md` |
| C3: sensitivity without the disputed records | done (Phase 4). The 8 records that affect a metric are excluded; the 7 realism-disputed records affect none | `tables/sensitivity.md` |
| C4: escalation error analysis | **new** | `reports/escalation_errors_v1.md` (`harness/escalation_errors.py`) |
| C5: completeness analysis | **new** | `reports/completeness_v1.md` (`harness/completeness.py`) |
| C6: variance analysis | **new** | `reports/variance_v1.md` (`harness/variance.py`) |
| C7: failure gallery and Barnett tags | exist (Phase 4). The human check of a tag sample is still open; it is not in the brief's review pack | `failure_gallery.md` |
| C8: RAGAS cross-check | deferred: cut order 2, run only if the budget allows after E4 | none |
| C9: `report.md` marks the judge-scored figures provisional until Phase D | done (regenerated; only the banner and section 9 changed) | `report.md` |

**Results** (all from the frozen v1 outputs):

- **Escalation errors (B, 25):**
  - The 10 misses are all disputed liability (4) or fraud (6).
  - The 15 over-escalations: 8 come from the cap rule (R5 firing on a cap that is not reached), 4 from other exclusions, and 1 each from the injury keyword (negated), complaint over-reading and premature "no response".
  - By kind of cause:

    | Kind of cause | Errors |
    | --- | --- |
    | How the signals are defined | 9 |
    | Cap rule | 8 |
    | Missed listed indicators | 3 |
    | Arguable labels, or a label conflicting with D38 | 3 |
    | Post-draft check on a hypothetical | 1 |
    | Unchanged keyword backstop | 1 |

  - Retrieval is never the cause.
- **Completeness:**
  - A's coverage falls with length (rho -0.47); B's rises slightly (rho 0.15).
  - Of B's 260 omitted key points, 196 (75%) were never drafted, 51 (20%) were drafted correctly and then removed by the verifier, and 13 (5%) were drafted wrongly and then removed.
  - So the verifier costs at most about 6.5 points of accuracy; drafting is the larger gap.
- **Variance:**
  - Store and retrieval are deterministic (100% identical).
  - Every SUT call varies: identical first drafts in 0-2% of scenarios; identical B risk signals in 45-55%, but identical rule decisions in 82-90%; identical governed summaries in 50-57%.
  - B's escalation flag flips in 8-10% of scenarios, and 8 of those 9 flips trace to the risk signals.
  - Memory success flips in 22-25% of memory records, about half with a different summary.

**v2 inputs (E3), each to be adopted only if it holds on dev data:**

| Change | Targets | Expected gain |
| --- | --- | --- |
| C4: cap arithmetic | the 8 cap over-escalations | |
| C6 and C7: signal definitions with evidence spans | other party identified; similar-claim count including the current one; exclusion condition met; explicit complaint; "no response" needs a contact attempt | about 12 errors |
| C2: governed context built by code | about half of the memory flips | |
| C5: repair-before-removal and question coverage | the 51 removed and 196 never-drafted key points | |
| C1: typed memory | as D61 | |

**Tests:** 225/225, offline (5 new for C4-C6).

**Spend:** USD 0.06 (the C5 draft judging). Total USD 13.14.

**Problems and risks:**
- The OpenRouter top-up has not landed yet: USD 1.85 left on the key.
- E1 generation (about USD 1.5-2.5) needs it.

**Next:** E1 (confirmation plan code, then generation once the credit is raised), E2 pre-registration.
