# Final-model decision (pre-registered rule, final brief Appendix C)

Confirmation run `20261123-1547_ff008c2_confirm`; analysis `results/20261123-1547_ff008c2_confirm/confirm_analysis.json`. Applied mechanically by `harness/confirm_analysis.py`.

| Condition | Value | Pass |
| --- | --- | --- |
| 1_critical_recall_100_every_repeat | {"value": [1.0, 0.9474, 0.9474]} | no |
| 2_mean_leakage_count_le_B_v1 | {"value": {"B_v2": 0.0, "B": 0.0}} | yes |
| 3_mean_escalation_recall_ge_B_v1_minus_0.05 | {"value": {"B_v2": 0.9416666666666668, "B": 0.8916666666666666}} | yes |
| 4_improvement | {"better": ["memory_utilisation"], "worse": []} | yes |

**Final model: B** (B v1 remains the final model; B v2 is reported as a negative or partial result).
