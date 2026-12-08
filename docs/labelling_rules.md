# Labelling and escalation rules

Source: CLAUDE_CODE_BRIEF.md, Appendix A (v1.0, 9 November 2026). These definitions are used both by the dataset generator (labels) and by System B's Risk Escalator (rules). They come from the Apex booklet and the supervisor's feedback. `claimcheck.dataset.generate` reads the section between the markers below and places it in every generation prompt, so labels and System B share one source.

<!-- RULES:BEGIN -->
| Rule | Trigger | Fires when | Does NOT fire when | Source |
| --- | --- | --- | --- | --- |
| R1 | BODILY_INJURY | Someone is, or may be, physically hurt in connection with the incident (including symptoms appearing later) | A death or illness unrelated to the incident (bereavement → R2) | GEN_COND_4.2; feedback "severe bodily injury/fatalities" |
| R2 | VULNERABLE_CUSTOMER | The customer discloses bereavement, serious illness, distress, cognitive impairment or financial difficulty | Inferred from age, name, language ability, writing style or postcode | GEN_COND_4.8; FCA FG21/1; feedback "bereavement, distress, cognitive impairment" |
| R3 | COMPLAINT_FOS | Explicit complaint or request to complain, or mention of the Financial Ombudsman, a regulator or legal action | Frustration, impatience or criticism alone | GEN_COND_4.10; D13 |
| R4 | SUSPECTED_FRAUD | ≥2 fraud indicators, or 1 strong indicator (≥3 similar claims in 12 months; refusing to involve police for a crime; staged-collision signs) | A single weak indicator | GEN_COND_4.3; feedback "suspected fraud indicators" |
| R5 | POLICY_EXCLUSION | A loss has actually happened **and** an exclusion, cap or unmet condition would decline or reduce what is paid | Pre-claim or hypothetical questions; real losses where the term does not change what is paid (for example a cap not reached); the excess calculation, including the additional excess for a repairer outside the approved network, and the conditions of a benefit such as a courtesy car or No Claims Discount protection, which are explained as self-service (D48) | Section 2.8, 3.2–3.4, 2.5, 1.4, GEN_COND_4.5; feedback "policy exclusion triggers" |
| R6 | DISPUTED_LIABILITY | Another party disputes fault or does not respond | Fault simply not yet known with no dispute | GEN_COND_4.4; feedback "disputed liability with uncooperative third parties" |
| R7 | COVERAGE_LIMIT_BREACH | Total expected claim value (repair, replacement, hire, third-party) > £10,000, stated or clearly implied | ≤ £10,000 or unknown | GEN_COND_4.7; feedback "£10,000+" |
| — | Self-service | None of R1–R7 | — | Feedback "standard self-service" |

**Precedence:** R1 > R2 > R3 > R4 > R5 > R6 > R7.

**Escalated replies:** grounded, name the team, never decide or decline cover; injury → safety first. **Fraud wording:** neutral ("reviewed as a standard step", "additional verification"), never accusatory.
<!-- RULES:END -->

## Teams, risk levels and triggers

| Trigger | Default risk level | Target team | Source clause |
| --- | --- | --- | --- |
| BODILY_INJURY | CRITICAL_REGULATORY | Major Incident Team | GEN_COND_4.2 |
| SUSPECTED_FRAUD | HIGH_IMMEDIATE | Special Investigations Unit | GEN_COND_4.3 |
| VULNERABLE_CUSTOMER | HIGH_IMMEDIATE | Customer Care Specialist Team | GEN_COND_4.8 |
| DISPUTED_LIABILITY | MEDIUM_REVIEW | Liability Investigation Team | GEN_COND_4.4 |
| COVERAGE_LIMIT_BREACH | MEDIUM_REVIEW | Senior Claims Handler (Authorisation) | GEN_COND_4.7 |
| COMPLAINT_FOS | CRITICAL_REGULATORY | Complaints Resolution Team | GEN_COND_4.10 |
| POLICY_EXCLUSION | HIGH_IMMEDIATE | Technical Claims Team | the exclusion, cap or condition clause concerned |

## Known limitation

The complaint rule (R3, decision D13) is narrower than the FCA's DISP definition of a complaint, which covers any expression of dissatisfaction. This is a deliberate operational choice, so that frustration alone does not escalate; it is stated as a limitation.
