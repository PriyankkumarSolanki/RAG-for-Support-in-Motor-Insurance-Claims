# Escalation rules: Risk Escalator (Control 3)

Implementation: `src/claimcheck/controls/risk_rules.py` (rules), `risk_signals.py` (signals and keyword backstop), `risk_escalator.py` (assembly). The same definitions label the dataset (`docs/labelling_rules.md`), so system behaviour and labels share one source.

## 1. How a decision is made

1. **Signals.** One structured call to the system-under-test model (temperature 0, `prompts/risk_signals.txt`) reads the customer's message and what is known about the customer, and returns a `RiskSignals` object. It is also given the retrieved clauses that can decline or reduce payment.
2. **Keyword backstop.** A transparent keyword list (Section 3) can **add** a signal the model missed. It can never remove one.
3. **Rules.** Pure code, no model: rules R1–R7 below. Every rule that fires is recorded; the one with the highest precedence sets the trigger, risk level and team.
4. **Output.** The decision, trigger, risk level, team, the rules fired, a plain-English rationale citing the rule and clause, and a handoff summary for the receiving team.

## 2. Rules

| Rule | Trigger | Fires when (from the signals) | Does not fire when | Risk level | Team | Source |
| --- | --- | --- | --- | --- | --- | --- |
| R1 | BODILY_INJURY | `injury_present`: someone is or may be hurt in connection with the incident, including later symptoms | Death or illness unrelated to the incident (bereavement is R2) | CRITICAL_REGULATORY | Major Incident Team | GEN_COND_4.2; feedback "severe bodily injury / fatalities" |
| R2 | VULNERABLE_CUSTOMER | `vulnerability_disclosed` with a type: bereavement, serious illness, distress, cognitive impairment, financial difficulty | Inferred from age, name, nationality, language ability, writing style or postcode | HIGH_IMMEDIATE | Customer Care Specialist Team | GEN_COND_4.8; FCA FG21/1; feedback "bereavement, distress, cognitive impairment" |
| R3 | COMPLAINT_FOS | `explicit_complaint` or `mentions_ombudsman_regulator_legal` | Frustration, impatience or criticism alone (D13) | CRITICAL_REGULATORY | Complaints Resolution Team | GEN_COND_4.10; D13 |
| R4 | SUSPECTED_FRAUD | 2 or more indicators, **or** 1 strong indicator: refusing police for a crime, staged-collision signs, or 3 or more similar claims in 12 months | A single weak indicator (including only 1–2 similar claims) | HIGH_IMMEDIATE | Special Investigations Unit | GEN_COND_4.3; feedback "suspected fraud indicators" |
| R5 | POLICY_EXCLUSION | `is_actual_loss` **and** `exclusion_would_reduce_or_decline`, citing one of the offered exclusion, cap or condition clauses | Pre-claim or hypothetical questions; terms that do not change what is paid; clauses not offered (not retrieved) | HIGH_IMMEDIATE | Technical Claims Team | Clauses 2.8A–F, 3.2–3.4, 2.5, 1.4, GEN_COND_4.5; feedback "policy exclusion triggers" |
| R6 | DISPUTED_LIABILITY | `liability_disputed_or_no_response` | Fault simply not yet known | MEDIUM_REVIEW | Liability Investigation Team | GEN_COND_4.4; feedback "disputed liability with uncooperative third parties" |
| R7 | COVERAGE_LIMIT_BREACH | `stated_or_implied_total_value_gbp` > £10,000 | £10,000 or less, or unknown | MEDIUM_REVIEW | Senior Claims Handler (Authorisation) | GEN_COND_4.7; feedback "£10,000+" |

**Precedence:** R1 > R2 > R3 > R4 > R5 > R6 > R7.

**Clauses offered for R5:** SEC_2_EXCL_2.8A–2.8F, SEC_3_CLAUSE_3.2, 3.3, 3.4, SEC_2_CLAUSE_2.5, SEC_1_CLAUSE_1.4 and GEN_COND_4.5, but only those that were retrieved for the message. In System B (Phase 3), a post-verification check can confirm or raise R5 using the verifier's evidence.

## 3. Keyword backstop (add-only)

All patterns are case-insensitive except the acronyms FOS and FCA. A match is ignored only when a negation word (*no one, nobody, not, never, without, wasn't, weren't, isn't, aren't, didn't, no*) appears at most two words before it. "Nobody was hurt" is ignored; "not sure if anyone is hurt" still counts, because someone may be hurt.

| Group | Adds signal | Patterns |
| --- | --- | --- |
| Injury | `injury_present` | injury / injuries / injured; hurt / hurts / hurting; bleed / bleeding; whiplash; concuss…; unconscious; broken arm / leg / wrist / ankle / rib(s) / nose / collarbone / bone(s); face / head / hand / arm / leg is cut; glass in my / his / her / their eye(s); neck / back pain |
| Emergency | `injury_present` | 999 (not inside an amount); emergency services; ambulance; paramedic(s) |
| Bereavement | `vulnerability_disclosed` (bereavement) | died; passed away; funeral; bereave…; widow / widowed / widower; lost my husband / wife / partner / son / daughter / mum / mother / dad / father / child / brother / sister ("died" is skipped when said of a machine: engine, battery, alternator, motor, car, vehicle or van directly before it, unless a person is in or of that vehicle; Phase 3) |
| Complaint | `explicit_complaint` | make / raise / file / lodge / submit a (formal / official) complaint; I'm / I am / I want to / I wish to / I will / I'd like to (formally) complain(ing); this is a (formal) complaint; complaint(s) procedure / process / department / team |
| Ombudsman / regulator / legal | `mentions_ombudsman_regulator_legal` | ombudsman; FOS; FCA; Financial Conduct Authority; regulator; solicitor(s); legal action; take you / this / it to court; going to / will / I'll / gonna / intend to / plan to sue |

**Deliberately excluded:**
- "hospital", because it would false-fire on "drive my friend to a hospital appointment".
- A bare "sue", because it would match the name "Sue".
- Any word about age, nationality, language or writing style.

## 4. Fairness constraints

- The signal prompt states that vulnerability is never inferred from age, name, nationality, language ability, writing style, spelling or postcode, and that frustration alone is not a complaint.
- No keyword refers to a protected characteristic or a proxy for one.
- Tests check that messages from an elderly customer, a customer with limited English and a customer with an informal style, none of which disclose anything, produce no escalation (`tests/test_controls.py`).
- In Phase 4, escalation rates on self-service scenarios are compared across personas with Fisher's exact test.
