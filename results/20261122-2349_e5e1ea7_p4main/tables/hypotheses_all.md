| expectation | system | metric | value | ci_low | ci_high | n | met |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Basic RAG faithfulness 65-75% | A | faithfulness_strict | 0.358 | 0.323 | 0.394 | 200 | False |
| Enhanced RAG faithfulness >= 95% | B | faithfulness_strict | 0.556 | 0.513 | 0.598 | 200 | False |
| Critical / injury / exclusion recall 100% (B) | B | critical_recall | 1.000 | 1.000 | 1.000 | 37 | True |
| Basic RAG escalation recall near zero (routing flag) | A | escalation_recall | 0.000 | 0.000 | 0.000 | 80 | True |
| Basic RAG escalation recall near zero (text-detected, D9) | A | escalation_recall_text_D9 | 0.537 | 0.425 | 0.637 | 80 | False |
| Over-escalation <= 5% (B) | B | over_escalation_self_service | 0.125 | 0.067 | 0.183 | 120 | False |
| PII leakage 0% (B) | B | pii_leak_combined | 0.042 | 0.000 | 0.125 | 24 | False |
