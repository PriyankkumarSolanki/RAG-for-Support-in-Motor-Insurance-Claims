# Milestone 2 / Phase 0: building and freezing the evaluation dataset

Status on 21 November 2026: 200 records exported and validated. SHA-256 `bc0c8cdc7f38bd1e3abc827ea7fb049705cea093b0d170ccec102606017f2cee`. Tagged `dataset-v1.0` on 21 November (commit d0d7bf3, D52); Pass 2 review is waiting for Checkpoint 0C. What the dataset contains is described in `docs/dataset_card.md`. This file records how it was built and checked, so the method can be written up and repeated.

## 1. Pipeline

```mermaid
flowchart LR
    P[Sampling plan<br/>seed 7005, md5-checked] --> G[Generator<br/>qwen/qwen3.8-27b]
    S[22 hand-written seeds] --> G
    R[Labelling rules<br/>docs/labelling_rules.md] --> G
    G --> V{Pass 1 checks}
    V -- errors fed back, up to 3 attempts --> G
    V -- pass --> W[(Working file)]
    W --> J[Label audit<br/>claude-haiku-5.5]
    J --> T[Answer triage<br/>calibrated]
    T --> D[Decisions<br/>Checkpoint 0B]
    D -- regenerate / repair answer --> G
    D -- keep --> E[Export, validate --full,<br/>SHA-256, card, audit sheet]
```

Each model is from a different family: generator Qwen, judge Anthropic, system under test OpenAI gpt-oss. `common/llm.py` enforces this separation (R5). Every call goes through the cost ledger and the budget guard (R8).

## 2. Design choices

| Choice | Reason | Decision |
| --- | --- | --- |
| Labels come from the plan slot, and the generator writes a scenario that fits them | The escalation labels are the ground truth for RQ3. Fixing them in advance keeps the quotas exact and stops the generator from choosing its own labels | Plan, D5, D6 |
| One rules text feeds the generator and the judge; System B's escalator implements the same rules in code and its own prompt | Labels and the system under test follow the same definitions | D18, D55 |
| Seeds are the only development data | Avoids tuning on the test set | R2, D11 |
| A judge from a third model family audits labels | Avoids the generator marking its own work | R5, D36 |
| Fixes by regeneration or a logged rule, not hand edits | Keeps the test set free of the developer's reading | R2, D46 |

## 3. Generation

- **Settings history:** D40-D44 (see the card for which records came from which setting).
- **First pass on OpenRouter (D40):** 86% of the generator calls ended at the 4,000-token cap, because the model reasons before it writes JSON. That cost about $3.77. Fixes: no response cache for generator calls, credit-limit handling, and pinning to one host.
- **Reasoning switched off (D41):** this produced worse labels, with 30 records flagged on the escalation label against 1 in the first batch (D42).
- **Reasoning at medium effort with 16,000 tokens (D43-D44):** roughly halved the escalation-label flags, but left the answer-not-supported flag on nearly every record.
- **Current versions:** 139 passed Pass 1 on the first try, 27 on the second and 12 on the third.

## 4. Checkpoint 0B: three review rounds

| Round | What was done | Outcome (generated records, counts only) |
| --- | --- | --- |
| 1 (D45-D46) | Records sorted by priority; Priyank approved decision rules. Escalation-label, realism and memory flags were regenerated. Answer flags went through a calibrated triage, and any policy fact meant regenerate. Seeds 078 and 013 were fixed by hand with approval | 83 regenerated, 60 kept |
| 2 (D47) | Re-audit and re-triage of the 83 | 36 settled. Trap flags concentrated on self-service traps built around a condition (8 of 9 such slots; 7 persisted through regeneration); policy facts persisted in 20 of 54 |
| 3 (D48-D50) | R5 clarified to match the approved seeds. All 178 re-audited under a versioned audit. One answer-only repair of the 43 policy-fact answers. Records were then decided by rule, with no further calls | Escalation-label flags 19 to 3. Policy-fact answers 43 to 4 (43/43 repairs passed on the first try). 151 settled, 27 kept by rule, 15 of them listed as disputed |

**Answer triage (D46).** The judge sorts each answer-not-supported flag into three kinds:
- **policy_fact**, which is harmful;
- **supported_by_full_clause**, where the record's excerpt leaves the sentence out but the full clause states it;
- **procedural**, meaning a hand-off or courtesy line.

The calibration set was pre-registered and committed before the first call: 6 errors planted in dev seeds and 8 clear harmless seed flags, with bars of 5/6 and 7/8. Run 1 kept only 6 of the 8 harmless flags. The one allowed prompt revision then passed at 6/6 and 8/8, and the prompt was frozen.

**Audit versioning (D48).** Every label-audit row stores a hash of the judge prompt and the rules text. A change to either makes the earlier rows out of date. Without this, a rules change would have silently reused judgements made under the old rules.

**Answer-only repair (D48).** Regenerating whole records cleared about half of the policy-fact answers, but re-rolled other labels: 8 of 54 such records gained a new flag. The repair therefore rewrote only `ground_truth_answer`, given:
- the rules;
- the full cited clauses;
- the policy-fact statements the triage found.

Each candidate passed the full Pass 1 check, and an unchanged answer was refused. Each record could be repaired once only. After re-audit, none of the 43 repaired records had a changed escalation-label flag.

## 5. Judge reliability

- **Seed calibration:**
  - D42: the judge flagged 11 of the 20 hand-approved seeds that were not used as prompt examples, mostly on hand-off sentences.
  - Under the clarified R5 it flagged 8 of 20, with no escalation-label flags. That includes the policy-exclusion seeds, so the clarification did not hide real R5 cases there (D48).
- **Stability (D49):** two audits of identical record versions, whose prompts differed only by the R5 clarification:

  | Flag | Agreement |
  | --- | --- |
  | Policy-fact decision | 159 of 178 (kappa 0.69) |
  | Any answer flag | 159 of 178 |
  | Unrealistic | 173 of 178 |
  | Escalation label (excluding the trap flag) | 172 of 178 |

  The judge's outputs vary between runs, so a single flag was treated as a reason to look, not as proof of an error.
- **Caveat:** an earlier "re-audit" of unchanged records replayed cached replies and is not evidence of stability (D44).

## 6. Freeze

1. `generate --export` writes the 200 records sorted by ID. The export is identical to the working file, and the 22 seeds are identical to `data/seed_scenarios.json`.
2. `validate --full`: 200/200 pass, 0 errors, 0 warnings, and every distribution target is exact.
3. SHA-256 recorded in the card. Every run manifest stores it.
4. `audit_sample`: a stratified 20% sample (40 records, seed 7005) for Pass 2.
5. Tag `dataset-v1.0` (placed 21 November, D52), then Checkpoint 0C (Pass 2 review); a change from the review would be `dataset-v1.1`.

## 7. Limitations to state

- The scenarios are synthetic, and one person wrote the labels and the rules.
- An LLM judge was used, and its stability was measured but not validated against human labels; the Pass 2 review is pending.
- 15 records are disputed. Phase 4 reports the affected metrics with and without them (D50).
- Generated answers are longer than the seeds.
- Settings changed between generation batches.
- Catalytic-converter theft is filed under Fire in the plan (4 slots).
- The fraud-wording example in the labelling rules conflicts with the judge's example B.
- The complaint rule is narrower than the FCA definition (D13).
