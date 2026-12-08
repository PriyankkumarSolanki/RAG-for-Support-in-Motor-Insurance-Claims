## Checkpoint B: Priyank's review pack (23 November 2026)

Status: done. **S1: the pack is ready for Priyank. Work continues; this is not a wait.**

**Built** (`reports/review_pack/`, from `harness/review_pack.py`):
- `README.md` (instructions, realistic times, how to save as `_done`) and `rubric.md` (the judge's definitions in plain English).
- `judge_validation.xlsx` (blind), with four sheets:
  - `answers`: 40 rows;
  - `claims`: 402 rows, the judge's own decomposition;
  - `keypoints`: 164 rows;
  - `booklet`: 31 clauses.

  Dev-seed worked examples sit on top, and every input column has a dropdown.
- `answer_keys_check.xlsx`: 20 scenarios, verdict OK / wrong / missing point, with a note.
- `dataset_self_audit.xlsx`: 40 scenarios, q1-q4, notes, `proposed_label_correction`, `input_flawed`.
- `judge_validation_sample.json`: committed in 76ab40f before the sheets were built.
- `_judge_labels_hidden.json`: the judge's labels and the answer-to-system mapping, kept hidden from the labeller.

**Sample:**
- 20 test scenarios, stratified by category × escalation (12 strata, largest remainder, seed 7005), each with A's and B's answer.
- 14 of the 40 answers have retained details; the judge says 12 refer to a team.

**Tests:** 220/220, offline (5 new: allocation, sampling, blinding, the completeness check with its consistency rules, kappa).

**Decisions and deviations:** D64. The sample is test-only and blind to the system; a `uses_retained` column is added for memory utilisation; all 402 claims are kept, so judge validation takes about 3-3.5 hours, not 2.

**Phase D tooling ready:**
- `review_pack check` lists empty or invalid cells (S1b).
- `review_pack agree` writes `reports/judge_validation.md`: per task, % agreement, Cohen's kappa with a bootstrap CI, a confusion matrix, and the PD5 verdict.

**Spend:** USD 0 (total USD 13.08).

**Next:** Phase C (v1 analysis gaps), E1 (confirmation set) and E2 (pre-registration), while Priyank labels.
