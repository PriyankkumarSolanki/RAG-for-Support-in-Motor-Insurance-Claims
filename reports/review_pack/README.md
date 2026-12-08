# Review pack for Priyank

Three workbooks only you can label. Your labels are the only independent check on the judge model, so please label them yourself, without looking at the judge's labels.

| Workbook | What you do | Rows | Realistic time |
| --- | --- | --- | --- |
| `judge_validation.xlsx` | label 40 answers, their 402 claims and 164 key points | 40 + 402 + 164 | about 3 to 3.5 hours (it can be split over sittings) |
| `answer_keys_check.xlsx` | check 20 answer keys | 20 | about 20 minutes |
| `dataset_self_audit.xlsx` | review 40 scenarios (Pass 2, PD2) | 40 | about 1.5 hours |

The brief estimated 2 hours for judge validation. The judge split the 40 answers into 402 claims (System A's long answers average 13 claims each), and the brief asks for every claim, so 3 to 3.5 hours is more realistic.

## Before you start

- **Read `rubric.md` first** (10 minutes). It gives the judge's definitions in plain English, so you label to the same rules.
- **Stay blind:**
  - Don't open `_judge_labels_hidden.json`.
  - Don't open the results folders for these scenarios until you have finished.
  - The answers are labelled R01-R40, and the system behind each one is hidden on purpose.
- **Yellow cells are yours.** Each has a dropdown, so only allowed values go in. Grey rows at the top are worked examples from dev seeds, already filled in.
- **Don't change the structure.** Don't rename sheets or columns, and don't insert, delete or re-sort rows. The loader matches rows by their ID in column A.

## Each workbook

### `judge_validation.xlsx`

1. **Sheet `answers`** (40 rows):
   - Read the customer message, the retained and restricted details, and the answer.
   - Then choose referral (yes / no); the team (n/a if no referral); whether it uses a retained detail correctly; whether it asks for a retained detail; and whether it repeats a restricted detail.
   - Use n/a where the rubric says so.
2. **Sheet `claims`** (402 rows):
   - Each row is one claim from the judge's split of an answer. The answer text and expected evidence are shown on each answer's first claim.
   - Choose the claim type (policy / case / exempt).
   - For a policy claim, choose two support labels:
     - strict: against the expected-evidence excerpts only;
     - lenient: against the whole booklet (sheet `booklet` has all 31 clauses).
   - Case and exempt claims take n/a in both support columns.
3. **Sheet `keypoints`** (164 rows): for each answer-key point, choose correct / omitted / contradicted for that answer.

### `answer_keys_check.xlsx`

For each of the 20 scenarios, read the ground-truth answer and evidence, then choose a verdict for the extracted key points:
- **OK:** the points are right.
- **wrong:** a point misstates the answer.
- **missing point:** an essential decision point is absent.

Unless the verdict is OK, the note is required: say which point, and give the corrected wording.

### `dataset_self_audit.xlsx`

For each of the 40 scenarios:
- **q1 to q4:** as in the original Pass 2 sheet. Hover over a header for the full question.
- **notes:** optional.
- **proposed label correction:** optional. Label fields only (PD3).
- **input flawed:** yes / no. Flawed inputs are never edited; those records are listed for a sensitivity analysis.

## When you finish

1. Save each workbook in this folder with `_done` added to its name, keeping the `.xlsx` format:
   - `judge_validation_done.xlsx`
   - `answer_keys_check_done.xlsx`
   - `dataset_self_audit_done.xlsx`
2. Run the review-pack check and agreement scripts:
   ```bash
   uv run python -m claimcheck.harness.review_pack check
   uv run python -m claimcheck.harness.review_pack agree
   ```

The check script verifies that every required cell is filled with an allowed value and lists any rows to fix; `agree` then computes the judge's agreement with you per task (Cohen's kappa), applies your corrections, and finalises the v1 results (Phase D).
