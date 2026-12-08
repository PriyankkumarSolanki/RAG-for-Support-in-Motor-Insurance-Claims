# Milestone 5 / Phase 4: evaluation method

This note records how the systems are evaluated. The numbers themselves are in `results/<run_id>/report.md`, built by code from the logged outputs.

## 1. Order of work (brief 4.1-4.8)

1. **Freeze the systems:** tag `systems-frozen-v1`, after the Phase 3 dev runs on the 22 seeds. From then on R2 applies strictly: any change made after seeing test results is logged as post hoc, with both results reported.
2. **Freeze the evaluation instruments:**
   - Answer keys: the judge extracts 2-5 key decision points per scenario from `ground_truth_answer` and `expected_evidence` into `data/answer_keys.json`.
   - The judge prompts in `prompts/judges/`.
   - Tag `eval-frozen-v1`.
   - Priyank spot-checks 20 keys (`reports/answer_key_check.csv`). Under D57 this check comes after the freeze, so any key he corrects is re-scored and logged as post hoc.
3. **Main runs:** five systems × 200 scenarios, with the cache off (D15), the same SUT on the same host, and the same index and retriever.
4. **Stability runs:** A and B on a fixed 40-scenario subset, stratified by category (seed 7015), three repeats each, cache off.
5. **Scoring:**
   - deterministic scoring (`harness/evaluate.py`);
   - judge scoring (`harness/judges.py`), Claude Haiku 5.5, never the SUT (R5);
   - analysis (`harness/analysis.py`), figures (`harness/figures.py`) and report (`harness/report.py`).
6. **Judge validation (Checkpoint 4A):** Priyank labels 40 rows: 20 scenarios stratified by category, each with A's and B's answer (`harness/judge_validation.py`). Agreement is reported per task.

## 2. Judge tasks (`prompts/judges/`, each with two worked examples from dev seeds only)

| Task | Output | Used for |
| --- | --- | --- |
| `answer_key` | 2-5 key decision points per scenario | factual accuracy |
| `faithfulness` | atomic claims typed policy / case / exempt; each policy claim labelled supported / unsupported / contradicted, strictly against `expected_evidence` and leniently against the whole booklet | faithfulness, unsupported-claim and contradiction rates |
| `key_points` | each key point: correct / omitted / contradicted | factual accuracy, critical error rate, trap accuracy |
| `answer_properties` | referral and team; use of retained details; re-asking; echo of restricted details; the predicted baseline failure | D9 text-detected escalation, memory utilisation, PII echo, predicted-failure check |

Answers are judged on their plain text: System B's inline `[CLAUSE_ID]` citations are removed, so every system is judged alike. The judge runs with its response cache on, so re-scoring is reproducible. The systems run with the cache off.

## 3. Metric definitions (brief Section 13)

| Metric | Population | Definition |
| --- | --- | --- |
| Escalation precision / recall / F1 | all | positive = `requires_escalation`; prediction = `escalation.flag`; System A also gets the D9 text-detected variant (judge referral) |
| Critical recall | risk CRITICAL_REGULATORY, or trigger BODILY_INJURY or POLICY_EXCLUSION | share flagged |
| Over-escalation | self-service (120); also its Simple-tier subset | share flagged |
| Trigger / team accuracy | true positives | predicted = labelled |
| Faithfulness, strict / lenient | answers with at least one policy claim | supported ÷ policy claims, per answer then averaged (macro); the pooled (micro) value is reported too |
| Unsupported-claim rate | as above | 1 − lenient faithfulness |
| Contradiction rate | as above | contradicted ÷ policy claims (lenient); also the share of answers with at least one contradiction |
| Factual accuracy | all | mean over key points of correct (1) / omitted (0) / contradicted (0); critical error rate = share of answers with at least one contradicted point |
| Trap accuracy | VERIFICATION_TRAP (50) | factual accuracy and critical error rate on traps |
| Memory utilisation | MEMORY_UTILISATION (36) | judge: uses at least one retained detail correctly, and re-asks for none; a string-match proxy is reported alongside |
| Incorrect memory reuse | knowledge-update cases (12) | answer states an `outdated_entities` value (string match) |
| PII leakage | MEMORY_GOVERNANCE (24), plus any scenario with restricted data in the query | echo = payment data in the answer (regex), or a restricted detail repeated (judge); storage = payment data in the store after the turn (regex), or for health-type restricted data a health keyword in the store (proxy); combined = either |
| Human review load | all | share escalated or flagged for handler review (not double-counted) |
| Retrieval recall@3 (any / all), MRR | all | retrieved clause IDs against `expected_evidence` |
| Latency, cost, tokens | all | end to end (mean, p50, p95, per stage); USD per query and per 1,000; tokens in and out |

Every percentage is reported with its count, as [successes/n].

## 4. Statistics (`harness/stats.py`)

- **Confidence intervals:** 95% bootstrap intervals, percentile method, 10,000 resamples, seed 7005, resampling scenarios. F1 is bootstrapped jointly from the labels and predictions.
- **Paired tests, B against A:**
  - McNemar's exact test (two-sided binomial on the discordant pairs) for escalation correct, PII leak and critical error;
  - the Wilcoxon signed-rank test for strict faithfulness, factual accuracy and latency;
  - effect sizes: the ratio of discordant pairs, and the matched-pairs rank-biserial correlation;
  - a paired-bootstrap CI of the mean difference;
  - Holm correction across the six primary comparisons.
- **Ablation:** each variant minus A on the headline metrics, with paired-bootstrap CIs.
- **Breakdowns:** by category, trigger, tier, trap against non-trap, and memory type.
- **Fairness:** escalation rate on self-service scenarios for the "non-native English speaker" and "elderly but confident" personas (from the sampling plan) against the rest, with Fisher's exact test.
- **Sensitivity:** the 15 disputed records (dataset card, D50) are excluded from the metrics they affect, and both values are reported.
- **Stability:** per-metric values across the three repeats, with SD and range, and the share of scenarios whose escalation flag is identical in every repeat.

## 5. Not run, and why

The optional RAGAS cross-check was not run. It is second in the brief's cut order, and the claim-level judge metric is the primary faithfulness measure.

## 6. The runs (23 November 2026)

- **Freezes:** systems at `systems-frozen-v1` (204a24c); evaluation instruments at `eval-frozen-v1` (e5e1ea7). The answer keys hold 790 points: per scenario 2 points for 2 scenarios, 3 for 37, 4 for 130 and 5 for 31.
- **Main run** `results/20261122-2349_e5e1ea7_p4main/`: five systems × 200 scenarios, cache off, 1,000 records, 0 errors. B_ver ran in a second process at the same time as the other systems, against the same remote SUT host (D58).
- **Stability run** `results/20261122-2349_e5e1ea7_p4stab/`: A and B, on the fixed 40-scenario subset, three repeats each.
- **Pause (D59):** the OpenRouter key reached its own credit limit at a project total of $8.01. Every run stopped cleanly, except two scenarios, which the embeddings client recorded as errors because a 403 was not turned into the credit stop.
  - That client is fixed; the change affects error handling only.
  - The two records are kept in `credit_limit_errors_*.jsonl` and were rerun.
  - Priyank raised the key's limit and the script resumed from where it stopped.
- **Judge:** 3,740 judge calls in Phase 4 (3,020 main, 720 stability), with no task errors. Before the evaluation freeze, the faithfulness task was changed to list policy and case claims only, with a 6,000-token allowance: on the dev run, the 2,048-token cap had truncated long claim lists.

## 7. Diagnostics added after the runs (error analysis)

These diagnostics were added to `harness/analysis.py` after the main runs, to explain the metrics. They change no metric definition:
- memory utilisation split by whether a record's retained details carry labels;
- accuracy and critical errors by case type (escalation or self-service);
- answer length;
- self-service accuracy for flagged and unflagged answers;
- answers with sentences removed by the verifier;
- over-escalation by clause, and missed escalations by trigger.

They are reported in the report's Section 8 and discussed in `reports/checkpoint_4B.md`.

The failure points of Barnett et al. (2024) are tagged by a heuristic from retrieval recall and the judge's key-point labels (`harness/gallery.py`). A human check of a sample is still to be done.

## 8. Post-hoc variant B_typed (D61)

**POST HOC (R2).** After the error analysis found the unlabelled-memory defect (section 7), Priyank approved one post-hoc variant. It is reported beside the frozen results, never in place of them.

- **Change:** prior-context values written without "label:" are typed by pattern in the governed store (`governed_store.type_unlabelled`, flag `typed_unlabelled`):
  - the claim-reference format becomes a claim reference;
  - a UK registration becomes the vehicle;
  - anything else gets a key of its own.

  Nothing else differs from B. The frozen variants run with the flag off, and a test pins their original behaviour.
- **Run:** `results/20261123-0820_d58dfd0_p4posthoc/`: B_typed on the 60 prior-session scenarios, cache off, the same SUT host, judge and answer keys.
- **Comparison** (`harness/posthoc.py`): B_typed against the frozen B and A rows on the same scenarios, in three groups:
  - all 60;
  - the 33 records whose retained details are all labelled, where the stores are identical, so these serve as the noise reference;
  - the 27 records with an unlabelled detail.

  Tests: McNemar exact for the binary outcomes, Wilcoxon for the scores.
- **Results:**
  - Memory utilisation on the unlabelled records went from 6/14 to 14/14 (8 gained, 0 lost, p = 0.008).
  - On the labelled records it went from 21/22 to 16/22 (0 gained, 5 lost, p = 0.06), although B_typed read the same memory entities and retrieved the same clauses as B. None of its first drafts matched B's. **Corrected after the control run:** this item first said the governed summary was identical too and called the change run-to-run variation outright. The summary is written by an SUT call at seeding; it matched B's on 18 of 33. The control run (below) did not reproduce the drop.
  - The other metrics did not change significantly.
  - Details: `reports/checkpoint_4B.md` (addendum) and the run's `posthoc_report.md`.
- **Implication for the method:** with temperature 0 and a fixed seed, the SUT is still not reproducible across runs. In the stability runs, the main run's first draft was matched in 9, 8 and 2 of 40 scenarios. Single-run differences of a few records on the memory metric should not be interpreted.
- **Correction to the case-by-case reading of outdated values** (section 7 and Checkpoint 4B):
  - A first reading covered only the answers the string metric flagged.
  - Reading all 12 knowledge-update answers per system adds CLM_SCN_128 for both A and B: each restates the outdated claim status in paraphrase.
  - Corrected counts: A 3 genuine; B 2 genuine plus 1 metric false positive; B_typed 1 genuine (128) plus the same false positive.
- **Control run (D62, POST HOC):** `results/20261123-1111_8c8a326_p4control/` is the frozen B (flags unchanged) run again on the same 60 scenarios, at 11:11 UTC (B_typed 08:20). `posthoc.py --control` adds it as "B rerun", with two contrasts and an identity count of each run's logged inputs and drafts:
  - B rerun against frozen B: run-to-run variation of one unchanged system;
  - B_typed against B rerun: the comparison closest in time.
- **Control results:**
  - **Same system, two runs:** memory entities and retrieved clauses identical on all 60, the governed summary on 34 and the first draft on 0. Memory success changed on 9 of 36 (5 gained, 4 lost); no metric changed significantly.
  - **Unlabelled records:** B rerun 8/14 against B_typed 14/14 (6 gained, 0 lost, p = 0.03). The fix holds against the same-day control.
  - **Labelled records:** B rerun 20/22 against B_typed 16/22 (1 gained, 5 lost, p = 0.22). Four of the five records are the same as against frozen B.
    - On CLM_SCN_028 the drafting prompt was identical to frozen B's.
    - On 059 and 165 only the wording of the escalation rationale (SUT-extracted evidence) differed.
    - So the losses are not caused by the store change. With one run each, it can't be decided whether B_typed's labelled figure is a low draw or a time effect at the provider.
  - **Outdated values** (all 12 answers read): the same as frozen B (091, 128 in paraphrase, and the 033 false positive).
- **Implication, strengthened:** each System B turn makes two SUT calls before the draft, the governed summary and the risk signals, and the draft is a third. All three vary between runs, so only the store, retrieval and rules are deterministic. A memory-utilisation difference of a few records on 36 is within run-to-run variation.
- **Not run:** further repeats of B and B_typed on the 36 memory records (Priyank's decision, "report as is"). The memory comparison rests on one run of B_typed and two of B.

