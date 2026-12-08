# Appendix E2: Confirmation dataset card (extracted from `docs/dataset_card.md`, section 8)


A fresh 100-scenario set, generated and frozen **before ClaimCheck v2 was frozen**, to test v2 cleanly and replicate B v1 against A on new data (R17, R18). No individual record was opened before `systems-frozen-v2`; every quality step below printed counts only.

| Item | Value |
| --- | --- |
| SHA-256 | `a42be1b1f6aba73d37f0283f2f314960cf131a341191bbf774362b2738945e0a` |
| Plan | `data/confirm_plan.csv`: `build_plan --size 100 --seed 8005`, scaled from the 200-slot design by largest remainder with controlled rounding (D65); IDs `CNF_SCN_001`-`CNF_SCN_100` |
| Counts (exact, `validate --full --plan`) | Collisions 35, Theft 18, Glass 15, Weather 12, Fire 10, Uninsured/Foreign 10; 40 escalation / 60 self-service; triggers injury 8, fraud 6, vulnerable 5, disputed liability 5, over £10,000 5, complaint 4, policy exclusion 7; memory 30 (18 utilisation, 6 of them knowledge-update, + 12 governance); traps 25 (7 escalated exclusions + 18 self-service) |
| Generator | `qwen/qwen3.8-27b` on DeepInfra fp8, reasoning effort medium, 16,000 tokens: the setting of v1's reasoning-on majority (135 of 178), with the same prompt, labelling rules and seed examples |
| Pass 1 | 100/100 valid, 0 errors, 0 warnings |
| Quality pipeline (`dataset/confirm_pipeline.py`, frozen judge prompts) | 11 slots regenerated (16 regenerations; at most 2 per slot) for escalation-label, unrealistic or memory flags or near-duplicates; 44 policy-fact answers repaired once (answer only) |
| Near-duplicates | 0 against the 200 v1 queries or within the set (Jaccard >= 0.6) |
| Diversity (counts) | 14 personas, 35 sub-types, 17 trap themes; the most common query opening covers 3% of records, the most common answer opening 15% |
| Disputed (kept, reported with and without) | 9 records: unrealistic 3 (CNF_SCN_027, CNF_SCN_049, CNF_SCN_092); memory 1 (CNF_SCN_065); policy-fact answer after one repair 5 (CNF_SCN_048, CNF_SCN_081, CNF_SCN_089, CNF_SCN_093, CNF_SCN_099); escalation label 0; near-duplicate 0 |
| Cost | USD 1.17 (generation, audits, triage, regeneration, repair) |

Limits: the same generator family and process as v1's test set, so this tests generalisation to new scenarios from the same distribution, not to real claims. The disputed records follow the v1 rule (D50): kept, listed, and excluded in a sensitivity analysis.

