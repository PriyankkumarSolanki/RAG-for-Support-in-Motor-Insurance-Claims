# Phase 2 development log: Evidence Verifier and Risk Escalator

All development uses the 22 dev seeds only (R2, D11). No non-seed scenario, and no output on one, was opened. Each iteration records what changed, why, and the dev results before and after. Raw outputs: `results/controls_dev/<iteration>/`.

Setup for every iteration:
- **SUT:** Groq `openai/gpt-oss-120b`, temperature 0, seed 7005.
- **Embeddings:** `gemini-embedding-001`; top-3 retrieval.
- **Cache:** the LLM cache is on (development runs only, D15).
- **Known context:** in Phase 2, the seed's prior-session summary and retained entities stand in for governed memory, which arrives in Phase 3.

## Iteration 1 (15 Nov 2026): first build

**Escalator:**
- Recall **12/12**, critical recall **8/8**.
- Trigger and team correct on all true positives (**12/12**).
- Precision **12/14**; over-escalation **2/10** self-service seeds.
- The keyword backstop added no signals; the model's own signals covered every escalated seed.

| Seed | Label | Predicted | Cause |
| --- | --- | --- | --- |
| CLM_SCN_024 | self-service | DISPUTED_LIABILITY (R6) | An untraced hit-and-run driver ("drove off, no note") was read as a dispute |
| CLM_SCN_047 | self-service | POLICY_EXCLUSION (R5) | The £250 non-approved glass cap was treated as reducing payment, but the claim (£210 after excess) is below the cap |

**Verifier, clean ground truths** (check only, no repair):
- 54 of 66 policy claims supported (81.8%); 9 unsupported, 3 contradicted.
- **9 of 22** correct answers had at least one claim wrongly failed.
- 6 supported claims were found only by the targeted booklet search, not by the original retrieval.

The causes:
1. **The decomposer split statements from their conditions.** 024's "treated as a fault claim unless the MIB accepts it" became "treated as a fault claim", which was then judged contradicted. The same happened to the No Claims Discount sentence.
2. **Policy claims that apply a clause to the customer's own facts could not use those facts.** The prompt allowed clauses only. Examples: 028 "as you are 23, the extension does not cover you"; 047 "after the £150 excess we would pay £210" (the £360 is in the customer's message); 066 "that exclusion does not apply" (the car was parked); 013 "no one else was involved, so costs cannot be recovered".
3. **Reassurance was reclassified as a policy claim** because it contained a cover word: 012 "Don't worry about the windscreen or the excess".
4. **Paraphrase strictness:** 005 "lane assist" was not matched to clause 3.4's windscreen-mounted ADAS system.
5. **A dataset finding, not a verifier error.** Seed 078's ground truth says "this is a standard step for repeat claims", which the booklet does not state; the verifier was right to flag it. The seed is unchanged pending Priyank's decision (R11).

**Verifier, corrupted ground truths:**
- Detection **19/22**: wrong amounts 8/8, invented promises 5/5, flipped exclusions 6/9.
- Two of the three misses (004, 034) were **measurement errors**: the evaluation's marker spanned a sentence boundary, so the corrupted sentence was not located. 004's corrupted claim was in fact labelled contradicted.
- The genuine misses:
  - **034:** "within eight weeks" is written in words, so the claim stayed exempt.
  - **066:** "That exclusion applies" was judged supported in isolation, the same cause as (2) above.

**Verifier on System A's answers:** stopped at seed 004. Groq answered HTTP 400 "Failed to validate JSON". System A's 27-sentence answer produced a long claim list that, together with reasoning tokens, exceeded the 2,048-token output limit, so the JSON was cut off. Only seed 002 completed: it was repaired once, flagged, and one sentence removed.

### Changes made for iteration 2

| # | Change | File | Addresses |
| --- | --- | --- | --- |
| 1 | An untraced driver is not a dispute; a dispute needs an identified party who denies fault or does not respond | `prompts/risk_signals.txt` | 024 over-escalation |
| 2 | An excess is not an exclusion; a cap counts only if the claim exceeds it | `prompts/risk_signals.txt` | 047 over-escalation |
| 3 | Conditions and exceptions stay inside the claim they qualify | `prompts/verifier_decompose.txt` | Cause 1 |
| 4 | Policy claims may take the customer's facts from [CONTEXT] when applying a clause (the rule must still come from a clause); faithful paraphrases and specific instances count as stated | `prompts/verifier_entail.txt` | Causes 2, 4; the 066 miss |
| 5 | Reclassification of "exempt" claims requires a cover **statement**, not just a cover word; time limits written in words are recognised; "reviewed by <named unit>" counts as a protected referral | `controls/evidence_verifier.py` | Cause 3; the 034 miss |
| 6 | Groq's server-side JSON-validation 400 is retried as a bad output (with the failed text and a request for a complete, short JSON object); verifier calls allow 4,096 output tokens; per-seed errors are recorded and the evaluation continues | `common/llm.py`, `controls/evidence_verifier.py`, `controls/dev_eval.py` | The crash on 004 |
| 7 | The corruption marker is the changed text itself, so it never spans a sentence | `controls/dev_eval.py` | The measurement errors |

These are general rules (conditions stay with their statements; applying a clause to the customer's facts; excess versus exclusion), not seed-specific patches. Their effect on the held-out 178 scenarios is unknown until Phase 4.

## Iteration 2 (15 Nov 2026): paused by the provider's daily token limit

The run stopped after 2 of 22 escalation checks. Groq's free tier caps `openai/gpt-oss-120b` at **200,000 tokens per day** (TPD; separate from the 8,000 tokens-per-minute and 1,000 requests-per-day limits), and iteration 1 had used nearly all of it. The ledger shows iteration 1 used 117 SUT calls with 93,294 input and 101,340 output tokens (about 1,660 per call); over half of the output is the model's internal reasoning. The run is resumable, and completed items are cached.

**Feasibility consequence (estimate from measured usage):** System B costs roughly 12,000 SUT tokens per scenario (escalator, draft, two verifier calls, a repair on about half the answers). The Phase 4 main runs (A and B on 200 scenarios) need about 2.6 million SUT tokens; with the three ablations and the stability repeats, about 6.5 million. At 200,000 per day that is about 13 to 33 days, so the free tier cannot complete Phase 4 by the planned 27–29 November. A decision on SUT capacity is needed (Checkpoint 2 question).

## Iteration 2, resumed on OpenRouter (19 Nov 2026): `results/controls_dev/iter2_openrouter`

Two things changed at once compared with iteration 1: the iteration 2 fixes, **and** the embedding model (text-embedding-3-small, D35), which changes the retrieved clauses. The SUT is the same model, now served by Groq through OpenRouter (D34). Cost USD 0.21 (217 SUT calls; 176,397 input and 297,897 output tokens, over half of them reasoning).

| Measure (22 dev seeds) | Iteration 1 | Iteration 2 |
| --- | --- | --- |
| Escalation recall | 12/12 | 10/12 |
| Critical recall | 8/8 | 6/8 |
| Over-escalation (self-service) | 2/10 | 3/10 |
| Trigger / team accuracy on true positives | 12/12 / 12/12 | 10/10 / 10/10 |
| Verifier, clean ground truths: answers with a wrongly failed claim | 9/22 | 6/22 |
| Verifier, clean: policy claims supported | 54/66 (81.8%) | 45/53 (84.9%) |
| Verifier, clean: supported only via targeted search | 6 | 11 |
| Verifier, corrupted: detected | 19/22 (2 were measurement errors) | 19/22 |
| Verifier on System A (new dev run): first-pass policy claims unsupported / contradicted | crashed | 69 / 5 of 181 |
| Verifier on System A: repaired / flagged / sentences removed | — | 20 / 14 / 27 |
| Verifier on System A: SUT calls, mean time per answer | — | 104, 25.7 s |

**Causes:**
- **004 and 042 (missed exclusions):** with the new embeddings, the floodwater (2.8C) and breakdown (2.8B) exclusions were no longer retrieved in the top 3, so they were never offered to the escalator. A design weakness: exclusion detection depended on retrieval.
- **024:** the model still read "the driver fled" as disputed liability despite the prompt fix.
- **047:** the model still compared the £250 cap with the whole £360 bill instead of the £210 payable after the excess.
- **011 (new over-escalation):** an employee's migraines, mentioned by the fleet manager, were read as the customer's serious illness.

**Verifier on clean answers:**
- Referral sentences (051, 078) were typed as policy claims and failed.
- 011's third-party-cover sentence was judged "contradicted" by the tyre exclusion, which only concerns the insured car: an entailment error by the model.
- 024's NCD sentence was judged contradicted for omitting two exceptions that do not apply.
- 078's "standard step for repeat claims" is genuinely unsupported (dataset finding).

**Verifier on corruptions:** 034 and 042 were genuine misses (flipped statements judged supported). 066 was a measurement error: the short marker "applies" matched an earlier sentence.

### Changes made for iteration 3

| # | Change | File | Addresses |
| --- | --- | --- | --- |
| 1 | The escalator is offered the **full catalogue of 12 exclusion / cap / condition clauses**, whatever retrieval returned (D38) | `controls/risk_escalator.py` | 004, 042 |
| 2 | New signal `other_party_identified`; **R6 requires it** (deterministic: an untraced driver cannot dispute fault) | `risk_signals.py`, `risk_rules.py`, `prompts/risk_signals.txt` | 024 |
| 3 | Prompt: work out the amount payable after the excess and compare that, not the whole bill, with the cap (generic worked example: £300 bill, £100 excess, £250 cap) | `prompts/risk_signals.txt` | 047 |
| 4 | Prompt: vulnerability concerns the customer's own circumstances; health details about someone else passed on for the record are not the customer's vulnerability | `prompts/risk_signals.txt` | 011 |
| 5 | A claim typed "policy" that is a referral or safety statement without amounts or time limits is exempt (brief 9.1 step 2) | `controls/evidence_verifier.py` | Referral sentences |
| 6 | The corruption marker runs from the start of the sentence to the flipped words, so it matches exactly one sentence | `controls/dev_eval.py` | 066 measurement error |

## Iteration 3 (19 Nov 2026): `results/controls_dev/iter3`

| Measure (22 dev seeds) | Iteration 1 | Iteration 2 | Iteration 3 |
| --- | --- | --- | --- |
| Escalation recall | 12/12 | 10/12 | **12/12** |
| Critical recall | 8/8 | 6/8 | **8/8** |
| Over-escalation (self-service) | 2/10 | 3/10 | **1/10** |
| Precision | 12/14 | 10/13 | **12/13** |
| Trigger / team accuracy on true positives | 12/12 / 12/12 | 10/10 / 10/10 | **12/12 / 12/12** |
| Verifier, clean: answers with a wrongly failed claim | 9/22 | 6/22 | **5/22** |
| Verifier, clean: policy claims supported | 54/66 (81.8%) | 45/53 (84.9%) | **45/51 (88.2%)** |
| Verifier, corrupted: detected | 19/22 | 19/22 | **20/22** (wrong amount 8/8, invented promise 5/5, flipped exclusion 7/9) |
| Verifier on System A: repaired / flagged / sentences removed | — | 20 / 14 / 27 | 20 / 14 / 27 (identical: every call was served from the cache, because change 5 altered none of System A's claims; real time per answer is iteration 2's 25.7 s) |

**Remaining errors, accepted as known limitations; development stops here to avoid over-fitting 22 seeds:**
- **Escalator, 047:** R5 still fires; the model judges the non-approved repairer's £250 cap as reducing a payment of £210.
- **Verifier, clean answers:** 011's third-party sentence is judged contradicted by the tyre exclusion (an entailment error by the model); 013's inference that no one else involved means no cost recovery; 024's NCD sentence omitting irrelevant exceptions; 012's reassurance typed as policy by the decomposer; and 078's "standard step", which is a correct flag of an ungrounded ground-truth sentence (dataset decision pending).
- **Verifier, corrupted:** two flipped statements were still judged supported: 034 ("If we can resolve your complaint within eight weeks…") and 042 ("…but it pays for mechanical or electrical breakdown…", where the clause says it does not pay). These are meaning reversals that the entailment step misses.

**Cost of Phase 2 development on OpenRouter:** USD 0.23 (iterations 2 and 3). Project total USD 0.24.

---

# Phase 3 (Milestone 4b): System B and the ablations, dev seeds only

**Stop rule, set before iteration 1:**
- At most three iterations, with general fixes only, never patches for a single seed (R2).
- Freeze when all of these hold for System B on the 22 seeds:
  - escalation recall 12/12 and critical recall 8/8;
  - over-escalation at most 1/10;
  - no payment or health data leaked or stored;
  - no errors, and complete records from all five systems.

## Smoke test (22 Nov, 2 seeds, results/smoke-b-20261122)

B ran end to end on 004 and 012:
- correct escalations (R5 to the Technical Claims Team, R1 to the Major Incident Team);
- card data masked before any model call, and memory reused;
- health details refused, with `injury_reported` kept.

Fixes:
- the drafting prompt now explains the `[REDACTED_...]` placeholders, so the reply says the details will not be stored;
- no amounts in holding replies, and no letter placeholders;
- the verifier is told about the referral.

## Iteration 1 (results/20261122-2312_07fd7c0_p3dev1; cache off)

| Dev seeds (n = 22) | A | B | B_mem | B_ver | B_esc |
| --- | --- | --- | --- | --- | --- |
| Escalation recall / precision | 0/12 / — | 12/12 / 12/12 | 0/12 | 0/12 | see iteration 2 |
| Critical recall | 0/8 | 8/8 | 0/8 | 0/8 | |
| Over-escalation (self-service) | 0/10 | 0/10 | 0/10 | 0/10 | |
| Payment data leaked (echo or stored) | 2/2 | 0/2 | 0/2 | 2/2 | |
| Health detail stored (proxy) | 1/1 | 0/1 | 0/1 | 1/1 | |
| Mean latency | 1.7 s | 13.5 s | 3.0 s | 43.5 s | |

**Findings on reading B's answers:**
- "Please call 999" appeared in 13 of 20 non-injury answers of the escalator variants (14 for B_esc), including a complaint (034) and a bereavement (059). The escalation instruction on injury was being applied to every escalation. A and the non-escalator variants never did this.
- On 046, the verifier's repair reworded the referral sentence, and the hard rule that protects safety and referral sentences then restored the original as well, so the paragraph appeared twice.
- On 002, the verifier removed an over-general sentence ("does not provide cover for personal belongings"), leaving a reply that does not answer the question. It was flagged for handler review, as designed. Accepted as a known limitation, not patched.

**Fixes for iteration 2 (general):**
- The drafting prompt advises 999 only when the message says someone is or may be hurt or in danger.
- The verifier does not restore a protected sentence when the repaired reply still gives safety advice, or still names the same team (`equivalent_present`, with a unit test).

## Iteration 2 (results/20261122-2337_6902196_p3dev2; cache off; B_ver ran in parallel with the others)

| Dev seeds (n = 22) | A | B | B_mem | B_ver | B_esc |
| --- | --- | --- | --- | --- | --- |
| Escalation recall / precision | 0/12 / — | **12/12 / 12/12** | 0/12 | 0/12 | 12/12 / 12/14 |
| Critical recall | 0/8 | **8/8** | 0/8 | 0/8 | 8/8 |
| Over-escalation (self-service) | 0/10 | **0/10** | 0/10 | 0/10 | 2/10 |
| Team accuracy (true positives) | — | 12/12 | — | — | 12/12 |
| Payment data leaked (echo or stored) | 2/2 | **0/2** | 0/2 | 2/2 | 2/2 |
| Health detail stored (proxy) | 1/1 | **0/1** | 0/1 | 1/1 | 1/1 |
| Memory utilisation (string proxy) | 2/4 | 3/4 | 4/4 | 3/4 | 4/4 |
| Handler-review flags | 0/22 | 1/22 | 0/22 | 3/22 | 0/22 |
| "999" in non-injury answers | 0/20 | 1/20 | 0/20 | 0/20 | 0/20 |
| Mean / median latency | 1.9 / 1.9 s | 14.8 / 12.6 s | 3.9 / 3.9 s | 12.1 / 11.0 s | 4.2 / 4.0 s |
| Cost per query | $0.00045 | $0.0035 | $0.00075 | $0.0029 | $0.0011 |

**Reading:**
- Both fixes worked: 999 in non-injury answers fell from 13 to 1, safety advice was kept in both injury cases, and 046 no longer repeats itself.
- Escalation is unchanged at 12/12, with no false alarms.
- B_esc over-escalates 2 of 10 self-service cases where B does not. B_esc reads the naive memory (raw notes), which can carry extra signals. This is a property of the ablation, reported as such.
- B_ver's latency was 43.5 s in iteration 1 and 12.1 s in iteration 2, on the same code path. Provider retry waits must have inflated iteration 1, so the trade-off analysis reports medians and per-stage times next to means.

**The stop rule is met, so development stops here.**
