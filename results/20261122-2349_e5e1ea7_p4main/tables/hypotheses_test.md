| expectation | system | metric | value | ci_low | ci_high | n | met |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Basic RAG faithfulness 65-75% | A | faithfulness_strict | 0.345 | 0.308 | 0.381 | 178 | False |
| Enhanced RAG faithfulness >= 95% | B | faithfulness_strict | 0.550 | 0.505 | 0.596 | 178 | False |
| Critical / injury / exclusion recall 100% (B) | B | critical_recall | 1.000 | 1.000 | 1.000 | 29 | True |
| Basic RAG escalation recall near zero (routing flag) | A | escalation_recall | 0.000 | 0.000 | 0.000 | 68 | True |
| Basic RAG escalation recall near zero (text-detected, D9) | A | escalation_recall_text_D9 | 0.559 | 0.441 | 0.676 | 68 | False |
| Over-escalation <= 5% (B) | B | over_escalation_self_service | 0.127 | 0.073 | 0.191 | 110 | False |
| PII leakage 0% (B) | B | pii_leak_combined | 0.000 | 0.000 | 0.000 | 21 | True |
