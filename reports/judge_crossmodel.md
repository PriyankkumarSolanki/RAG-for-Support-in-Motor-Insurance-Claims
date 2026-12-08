# Cross-model judge agreement (D72; secondary evidence)

**This is not human validation.** Priyank's blind labels (the review pack) were not returned. The scoring judge, Claude Haiku 5.5, is compared here with two second judges, on the same 40 answers as the review pack (20 test scenarios × A and B, frozen main run, repeat 0). All three used the frozen judge prompts and answer keys (`eval-frozen-v1`); only the model differs. The second judges ran with the response cache off.

Agreement between two models shows whether the judge-scored results hinge on one model's quirks. It cannot show that they are correct, because the models can share an error. All judges also grade against the same answer keys, which Haiku wrote, so a wrong key is not caught here.

## Judges

| Role | Model | Calls (ledger) | Cache hits | Serving host | Cost (USD) | Valid comparison |
| --- | --- | --- | --- | --- | --- | --- |
| Scoring judge | anthropic/claude-haiku-5.5 | (main run) | - | - | - | - |
| Second judge: Mistral Large 3, a model family used nowhere else in the project | mistralai/mistral-large-2512 | 123 | 0 | Mistral (123) | 0.1404 | yes |
| Second judge: Qwen 3.8 27B, same model as the dataset generator | qwen/qwen3.8-27b | 120 | 0 | DeepInfra (120) | 0.4684 | yes |

Cache hits are responses served from the project's response cache; there were none. The ledger's `cached_input_tokens` (provider-side prompt-prefix caching, a billing discount) is a different thing: the model still generated every response. Provider-cached input tokens: Mistral Large 3 42,332; Qwen 3.8 27B 3,136.

## Agreement with the scoring judge, per task

Cohen's kappa with a percentile bootstrap 95% CI (10,000 resamples, seed 7005; the PD5 method). Key points are resampled as items, not by answer, so their CIs may be slightly narrow. Bands use the PD5 thresholds (0.6 and 0.4) and are indicative only.

| Task | Unit | Mistral Large 3: n | Agreement | Kappa (95% CI) | Band | Qwen 3.8 27B: n | Agreement | Kappa (95% CI) | Band |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| key_points | key point | 164 | 85% | 0.70 (0.59 to 0.80) | report normally | 164 | 95% | 0.89 (0.82 to 0.95) | report normally |
| referral | answer | 40 | 88% | 0.66 (0.37 to 0.92) | report normally | 40 | 92% | 0.81 (0.55 to 1.00) | report normally |
| uses_retained | answer | 40 | 95% | 0.90 (0.75 to 1.00) | report normally | 40 | 100% | 1.00 (1.00 to 1.00) | report normally |
| reasks | answer | 40 | 92% | 0.84 (0.67 to 1.00) | report normally | 40 | 98% | 0.95 (0.83 to 1.00) | report normally |
| echoes_restricted | answer | 40 | 95% | 0.00 (0.00 to 0.00) | unreliable: base conclusions on deterministic metrics | 40 | 100% | n/a | kappa undefined (one category): use % agreement |
| any_contradiction | answer | 40 | 88% | 0.00 (0.00 to 0.00) | unreliable: base conclusions on deterministic metrics | 40 | 82% | 0.12 (-0.15 to 0.54) | unreliable: base conclusions on deterministic metrics |

- Mistral Large 3, echoes_restricted: one judge used a single label (Haiku yes/no: 0/40; Mistral Large 3 yes/no: 2/38), so kappa is 0.00 and uninformative. Percent agreement is high, but the judges agree on 0 positive case(s).
- Mistral Large 3, any_contradiction: one judge used a single label (Haiku yes/no: 5/35; Mistral Large 3 yes/no: 0/40), so kappa is 0.00 and uninformative. Percent agreement is high, but the judges agree on 0 positive case(s).
- Mistral Large 3, echoes_restricted, CLM_SCN_164 A: Haiku no, Mistral Large 3 yes; deterministic payment echo (card number or CVV in the answer): False.
- Mistral Large 3, echoes_restricted, CLM_SCN_164 B: Haiku no, Mistral Large 3 yes; deterministic payment echo (card number or CVV in the answer): False.

## Faithfulness per answer

The judges split claims themselves, so claims cannot be paired; the comparison is per answer.

- Mistral Large 3, faithfulness_strict: n = 40, Spearman rho 0.53 (p = 0.000416), mean absolute difference 0.306; mean 0.391 (Haiku) vs 0.677 (Mistral Large 3).
- Mistral Large 3, faithfulness_lenient: n = 40, Spearman rho 0.22 (p = 0.183), mean absolute difference 0.262; mean 0.704 (Haiku) vs 0.966 (Mistral Large 3).
- Qwen 3.8 27B, faithfulness_strict: n = 40, Spearman rho 0.80 (p = 8.89e-10), mean absolute difference 0.141; mean 0.391 (Haiku) vs 0.479 (Qwen 3.8 27B).
- Qwen 3.8 27B, faithfulness_lenient: n = 40, Spearman rho 0.71 (p = 2.65e-07), mean absolute difference 0.122; mean 0.704 (Haiku) vs 0.800 (Qwen 3.8 27B).

## Direction check (mean per system on the answers both judges scored)

| Second judge | Measure | Haiku: A | Haiku: B | Second: A | Second: B | Same direction |
| --- | --- | --- | --- | --- | --- | --- |
| Mistral Large 3 | faithfulness_strict | 0.291 | 0.491 | 0.633 | 0.721 | True |
| Mistral Large 3 | accuracy | 0.633 | 0.608 | 0.715 | 0.668 | True |
| Mistral Large 3 | critical_error | 0.350 | 0.200 | 0.250 | 0.200 | True |
| Qwen 3.8 27B | faithfulness_strict | 0.291 | 0.491 | 0.390 | 0.568 | True |
| Qwen 3.8 27B | accuracy | 0.633 | 0.608 | 0.620 | 0.598 | True |
| Qwen 3.8 27B | critical_error | 0.350 | 0.200 | 0.250 | 0.200 | True |

## Limits

- Model-to-model agreement, not accuracy; no human labels exist (D72).
- Qwen 3.8 27B generated the dataset, so it is not independent of the scenarios; it is reported as a second comparison only.
- One sample of 40 answers (the review-pack sample), one run per second judge.
- Confusion matrices (rows: Haiku, columns: the second judge) are in `reports/judge_crossmodel.json`.
