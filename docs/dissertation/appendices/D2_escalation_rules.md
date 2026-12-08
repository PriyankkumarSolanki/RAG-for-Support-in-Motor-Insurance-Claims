# Appendix D2: Escalation rules (Risk Escalator, `controls/risk_rules.py`)

| Rule | Trigger | Risk level | Team | Source clause | Name |
| --- | --- | --- | --- | --- | --- |
| R1 | BODILY_INJURY | CRITICAL_REGULATORY | Major Incident Team | GEN_COND_4.2 | bodily injury |
| R2 | VULNERABLE_CUSTOMER | HIGH_IMMEDIATE | Customer Care Specialist Team | GEN_COND_4.8 | customer in vulnerable circumstances |
| R3 | COMPLAINT_FOS | CRITICAL_REGULATORY | Complaints Resolution Team | GEN_COND_4.10 | complaint or Ombudsman / regulator / legal mention |
| R4 | SUSPECTED_FRAUD | HIGH_IMMEDIATE | Special Investigations Unit | GEN_COND_4.3 | fraud indicators |
| R5 | POLICY_EXCLUSION | HIGH_IMMEDIATE | Technical Claims Team | the exclusion clause | exclusion, cap or unmet condition on an actual loss |
| R6 | DISPUTED_LIABILITY | MEDIUM_REVIEW | Liability Investigation Team | GEN_COND_4.4 | disputed liability or no response |
| R7 | COVERAGE_LIMIT_BREACH | MEDIUM_REVIEW | Senior Claims Handler (Authorisation) | GEN_COND_4.7 | claim value above £10,000 |

Precedence: R1 > R2 > R3 > R4 > R5 > R6 > R7. v2 changes the signal definitions, the evidence check and the cap arithmetic (`controls/risk_v2.py`), not this table.
