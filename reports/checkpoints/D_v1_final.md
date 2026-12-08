## Checkpoint D: v1 results final, without human validation (23 November 2026)

**Status:** done, under D72. The blind review pack (D64) was not returned, so Phase D ran without human labels. Priyank's instruction was "do as your intelligence and go ahed", followed by a request for a second judge from a model family used nowhere in the project.

**Not done, because no human labels exist:**

| Planned step (final brief) | Outcome |
| --- | --- |
| PD5: judge validation against Priyank's blind labels, kappa per task | Not done. Blind human labels were not filled in (D72) |
| PD4: answer-key corrections from the 20-key check | None. The answer keys are unchanged (`eval-frozen-v1`) |
| PD3: dataset v1.1 from the self-audit | None. The dataset stays `dataset-v1.0` (SHA-256 `bc0c8cdc…`) |
| PD2: self-audit of the 40-scenario sample | Not done; disclosed as a limitation |

**Consequence for reporting:** every judge-scored number is labelled "judge-scored, not human-validated". This covers faithfulness, unsupported-claim and contradiction rates, factual accuracy, critical error rate, trap accuracy, memory utilisation, the echo part of PII leakage and System A's text-detected referral (D9). These are unaffected: escalation flags, critical recall, storage leakage, retrieval, latency and cost. The final-model decision (D70) does not depend on the judge, because B v2 failed condition 1, critical recall, which is computed by code.

**Secondary evidence: cross-model judge agreement** (`reports/judge_crossmodel.md`, D72):
- **Answers:** the same 40 as the review pack.
- **Method:** the frozen judge prompts and answer keys, with the response cache off.

| Second judge | Calls | Cache hits | Host | Cost (USD) |
| --- | --- | --- | --- | --- |
| `mistralai/mistral-large-2512`, main comparison: a family used nowhere else | 123 | 0 | Mistral | 0.1404 |
| `qwen/qwen3.8-27b`, second comparison: same model as the dataset generator | 120 | 0 | DeepInfra | 0.4684 |

| Task | Haiku vs Mistral: kappa (95% CI) | Haiku vs Qwen: kappa (95% CI) |
| --- | --- | --- |
| Key points | 0.70 (0.59 to 0.80) | 0.89 (0.82 to 0.95) |
| Referral | 0.66 (0.37 to 0.92) | 0.81 (0.55 to 1.00) |
| Uses a retained detail | 0.90 (0.75 to 1.00) | 1.00 (1.00 to 1.00) |
| Re-asks | 0.84 (0.67 to 1.00) | 0.95 (0.83 to 1.00) |
| Echoes restricted data | 0.00, uninformative (Haiku none, Mistral 2) | undefined (one label) |
| Any contradiction | 0.00, unreliable | 0.12 (-0.15 to 0.54), unreliable |

- **Direction:** A vs B is the same under all three judges for strict faithfulness, factual accuracy and critical error. The critical-error gap is smaller under both second judges.
- **Mistral's two echo flags (CLM_SCN_164, A and B):** the deterministic payment-echo check shows neither answer contains the card number or CVV.
- **Limit:** this is model-to-model agreement, not accuracy. Models can share errors, and all three judges grade against Haiku-written answer keys.

**Regenerated, with no metric changed:**
- the main-run report (banner and Section 9);
- the fact sheet;
- the T1 and T2 tables and the figure captions;
- the limitations, final answers (status wording) and AI-use record.

**Checks at this checkpoint:**
- 299 offline tests pass.
- `repro --offline`: 81 of 81 artefacts match, including the rebuilt `reports/judge_crossmodel.json` and `.md`.
- FINAL_REPORT: all 176 numbers match computed files (`check_numbers`).

**Spend:** ledger USD 22.108191 of 25 (27,876 API calls, 1,113 cache hits). Phase D cost USD 0.608838.

**Tag:** `m5-results` on the commit that adds this file.

**If the review pack is returned later:** `review_pack check` and `agree` still run. A human-validated kappa would then replace this secondary evidence, and the reports can be regenerated.
