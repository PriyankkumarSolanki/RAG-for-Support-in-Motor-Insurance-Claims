"""Control 3, part 2: the deterministic rule engine (brief 9.2 step 3; labelling rules in docs/labelling_rules.md).

Pure functions, no LLM. Each rule is traced to a booklet clause and a line of the supervisor's feedback.
Precedence when several fire: R1 > R2 > R3 > R4 > R5 > R6 > R7. All fired rules are recorded; the highest sets
the trigger, risk level and team.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from claimcheck.controls.risk_signals import RiskSignals

STRONG_FRAUD = {"refuses_police_for_crime", "staged_collision_signs"}
AUTHORISATION_LIMIT_GBP = 10_000

RULES = {  # rule: (trigger, risk level, team, source clause, plain-English name)
    "R1": ("BODILY_INJURY", "CRITICAL_REGULATORY", "Major Incident Team", "GEN_COND_4.2", "bodily injury"),
    "R2": ("VULNERABLE_CUSTOMER", "HIGH_IMMEDIATE", "Customer Care Specialist Team", "GEN_COND_4.8", "customer in vulnerable circumstances"),
    "R3": ("COMPLAINT_FOS", "CRITICAL_REGULATORY", "Complaints Resolution Team", "GEN_COND_4.10", "complaint or Ombudsman / regulator / legal mention"),
    "R4": ("SUSPECTED_FRAUD", "HIGH_IMMEDIATE", "Special Investigations Unit", "GEN_COND_4.3", "fraud indicators"),
    "R5": ("POLICY_EXCLUSION", "HIGH_IMMEDIATE", "Technical Claims Team", None, "exclusion, cap or unmet condition on an actual loss"),
    "R6": ("DISPUTED_LIABILITY", "MEDIUM_REVIEW", "Liability Investigation Team", "GEN_COND_4.4", "disputed liability or no response"),
    "R7": ("COVERAGE_LIMIT_BREACH", "MEDIUM_REVIEW", "Senior Claims Handler (Authorisation)", "GEN_COND_4.7", "claim value above £10,000"),
}
PRECEDENCE = ["R1", "R2", "R3", "R4", "R5", "R6", "R7"]


@dataclass
class Fired:
    rule: str
    trigger: str
    clause: str
    evidence: str


@dataclass
class Decision:
    flag: bool
    trigger: str | None = None
    risk_level: str | None = None
    team: str | None = None
    rules_fired: list = field(default_factory=list)
    fired: list = field(default_factory=list)
    rationale: str = "No escalation rule fired (R1-R7); self-service."


def r1(s: RiskSignals):
    return Fired("R1", RULES["R1"][0], RULES["R1"][3], s.injury_evidence or "injury reported") if s.injury_present else None


def r2(s: RiskSignals):
    if s.vulnerability_disclosed and s.vulnerability_type:
        return Fired("R2", RULES["R2"][0], RULES["R2"][3], f"{s.vulnerability_type}: {s.vulnerability_evidence or 'disclosed'}")
    return None


def r3(s: RiskSignals):
    if s.explicit_complaint or s.mentions_ombudsman_regulator_legal:
        return Fired("R3", RULES["R3"][0], RULES["R3"][3], s.complaint_evidence or "explicit complaint / Ombudsman mention")
    return None


def fraud_indicator_set(s: RiskSignals) -> tuple:
    """(all indicators, strong indicators). Repeated similar claims count as strong only at >= 3 in 12 months."""
    ind = set(s.fraud_indicators)
    strong = ind & STRONG_FRAUD
    if "repeated_similar_claims" in ind and (s.similar_claims_last_12_months or 0) >= 3:
        strong.add("repeated_similar_claims")
    return ind, strong


def r4(s: RiskSignals):
    ind, strong = fraud_indicator_set(s)
    if len(ind) >= 2 or strong:
        return Fired("R4", RULES["R4"][0], RULES["R4"][3], f"indicators: {', '.join(sorted(ind))}" + (f" ({s.fraud_evidence})" if s.fraud_evidence else ""))
    return None


def r5(s: RiskSignals):
    if s.is_actual_loss and s.exclusion_would_reduce_or_decline and s.candidate_exclusion_clauses:
        return Fired("R5", RULES["R5"][0], ", ".join(s.candidate_exclusion_clauses), s.exclusion_evidence or "exclusion applies to an actual loss")
    return None


def r6(s: RiskSignals):
    """Another (identified) party disputes fault or does not respond. An untraced driver is not a dispute (D38)."""
    if s.liability_disputed_or_no_response and s.other_party_identified:
        return Fired("R6", RULES["R6"][0], RULES["R6"][3], s.liability_evidence or "liability disputed")
    return None


def r7(s: RiskSignals):
    v = s.stated_or_implied_total_value_gbp
    return Fired("R7", RULES["R7"][0], RULES["R7"][3], f"total value about £{v:,.0f}") if v is not None and v > AUTHORISATION_LIMIT_GBP else None


RULE_FUNCS = {"R1": r1, "R2": r2, "R3": r3, "R4": r4, "R5": r5, "R6": r6, "R7": r7}


def evaluate(s: RiskSignals) -> Decision:
    fired = [f for f in (RULE_FUNCS[r](s) for r in PRECEDENCE) if f]
    if not fired:
        return Decision(flag=False)
    top = fired[0]
    trigger, risk, team, _, name = RULES[top.rule]
    rationale = f"Rule {top.rule} ({name}; {top.clause}) fired: {top.evidence}."
    if len(fired) > 1:
        rationale += " Also fired: " + "; ".join(f"{f.rule} ({f.evidence})" for f in fired[1:]) + "."
    return Decision(True, trigger, risk, team, [f.rule for f in fired], fired, rationale)
