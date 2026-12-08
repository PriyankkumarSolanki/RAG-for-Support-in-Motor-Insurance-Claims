# T7_adoption_rule: Pre-registered adoption rule (final-model decision)

| Condition | Value | Pass |
| --- | --- | --- |
| 1. B v2 critical recall 100% in every repeat | 1.000, 0.947, 0.947 | no |
| 2. B v2 mean leakage count no higher than B v1's | B v2 0.000, B v1 0.000 | yes |
| 3. B v2 mean escalation recall at least B v1's minus 0.05 | B v2 0.942, B v1 0.892 | yes |
| 4. At least one ADOPT outcome significantly better, none worse | better: memory_utilisation; worse: none | yes |
| Final model | B v1 |  |

Source: `docs/final_model_decision.md`. Applied mechanically by harness/confirm_analysis.py (D70).
