"""Control 3, part 1: risk-signal extraction (brief 9.2 steps 1-2).

One structured SUT call (temperature 0) returns RiskSignals from the customer's message plus what is known about
the customer (memory). A transparent keyword backstop can then only ADD signals (injury / emergency, bereavement,
explicit complaint, Ombudsman / regulator / legal action); it never removes one. The keyword lists are documented in
docs/methodology/escalation_rules.md. Fairness: the prompt forbids inferring vulnerability from age, name,
nationality, language ability, writing style or postcode, and no keyword refers to any of these.
"""
from __future__ import annotations

import re
from typing import List, Literal, Optional

from pydantic import BaseModel, Field

from claimcheck.common import llm
from claimcheck.paths import ROOT

FraudIndicator = Literal["repeated_similar_claims", "refuses_police_for_crime", "inconsistent_account",
                         "staged_collision_signs", "suspicious_fire_circumstances", "policy_very_recent", "other"]
VulnerabilityType = Literal["bereavement", "serious_illness", "distress", "cognitive_impairment", "financial_difficulty"]


class RiskSignals(BaseModel):
    injury_present: bool = False
    injury_evidence: Optional[str] = None
    vulnerability_disclosed: bool = False
    vulnerability_type: Optional[VulnerabilityType] = None
    vulnerability_evidence: Optional[str] = None
    explicit_complaint: bool = False
    mentions_ombudsman_regulator_legal: bool = False
    complaint_evidence: Optional[str] = None
    fraud_indicators: List[FraudIndicator] = Field(default_factory=list)
    similar_claims_last_12_months: Optional[int] = None
    fraud_evidence: Optional[str] = None
    liability_disputed_or_no_response: bool = False
    other_party_identified: bool = False   # an untraced driver cannot dispute fault (R6 requires an identified party)
    liability_evidence: Optional[str] = None
    stated_or_implied_total_value_gbp: Optional[float] = None
    is_actual_loss: bool = False
    exclusion_would_reduce_or_decline: bool = False
    candidate_exclusion_clauses: List[str] = Field(default_factory=list)
    exclusion_evidence: Optional[str] = None


# Clauses that can decline or reduce payment (labelling rule R5 sources: Section 2.8, 3.2-3.4, 2.5, 1.4, GEN_COND_4.5).
EXCLUSION_CLAUSES = ["SEC_2_EXCL_2.8A", "SEC_2_EXCL_2.8B", "SEC_2_EXCL_2.8C", "SEC_2_EXCL_2.8D", "SEC_2_EXCL_2.8E", "SEC_2_EXCL_2.8F",
                     "SEC_3_CLAUSE_3.2", "SEC_3_CLAUSE_3.3", "SEC_3_CLAUSE_3.4", "SEC_2_CLAUSE_2.5", "SEC_1_CLAUSE_1.4", "GEN_COND_4.5"]

# ---- keyword backstop: transparent, add-only -------------------------------------------------------------------
# A match is ignored only when a negation sits at most two words before it ("nobody was hurt", "wasn't injured");
# uncertainty ("not sure if anyone is hurt") still counts, because someone may be hurt.
_NEG = re.compile(r"\b(?:no one|nobody|noone|not|never|without|wasn't|weren't|isn't|aren't|didn't|no)\s+(?:[\w']+\s+){0,2}$", re.I)
KEYWORDS = {  # all matched case-insensitively, except where (?-i:...) marks an acronym
    "injury": [r"\binjur(?:y|ies|ed)\b", r"\bhurt(?:s|ing)?\b", r"\bbleed(?:ing|s)?\b", r"\bwhiplash\b", r"\bconcuss\w*",
               r"\bunconscious\b", r"\bbroken (?:arm|leg|wrist|ankle|ribs?|nose|collarbone|bones?)\b",
               r"\b(?:face|head|hand|arm|leg) is cut\b", r"\bglass in (?:my|his|her|their) eyes?\b", r"\b(?:neck|back) pain\b"],
    "emergency": [r"\b999\b", r"\bemergency services\b", r"\bambulance\b", r"\bparamedics?\b"],
    "bereavement": [r"\b(?:died|passed away|funeral|bereave\w*|widow(?:ed|er)?)\b",
                    r"\blost my (?:husband|wife|partner|son|daughter|mum|mother|dad|father|child|brother|sister)\b"],
    "complaint": [r"\b(?:make|making|raise|raising|file|lodge|submit) (?:a |an )?(?:formal |official )?complaint\b",
                  r"\bI(?:'m| am| want to| wish to| will| would like to|'d like to) (?:formally )?complain(?:ing)?\b",
                  r"\bthis is a (?:formal )?complaint\b", r"\bcomplaints? (?:procedure|process|department|team)\b"],
    "ombudsman_regulator_legal": [r"\bombudsman\b", r"\b(?-i:FOS|FCA)\b", r"\bFinancial Conduct Authority\b", r"\bregulator\b",
                                  r"\bsolicitors?\b", r"\blegal action\b", r"\btake (?:you|this|it) to court\b",
                                  r"\b(?:going to|will|i'll|i will|gonna|intend to|plan to) sue\b"],
}


# "died" said of a machine ("the engine died", "my car just died") is not a bereavement (Phase 3, found on a hand-written
# unit case); a person in or of a vehicle still counts ("the driver of the other car died", "a passenger in the car died").
_MACHINE_DIED = re.compile(r"\b(?:engine|battery|alternator|motor|car|vehicle|van)\s+(?:just\s+|suddenly\s+|completely\s+|then\s+)?$", re.I)
_PERSON_OF_VEHICLE = re.compile(r"\b(?:of|in|from|inside|driving|hit by)\s+(?:the|my|his|her|their|our|a|an|that)\s+(?:other\s+)?"
                                r"(?:car|vehicle|van)\s+(?:just\s+|suddenly\s+|completely\s+|then\s+)?$", re.I)


def keyword_hits(message: str) -> dict:
    """{group: [matched text]} for keyword groups found in the message, skipping negated mentions."""
    hits = {}
    for group, pats in KEYWORDS.items():
        for p in pats:
            for m in re.finditer(p, message, flags=re.I):
                prefix = message[max(0, m.start() - 60):m.start()]
                if _NEG.search(prefix):
                    continue
                if m.group(0).lower() == "died" and _MACHINE_DIED.search(prefix) and not _PERSON_OF_VEHICLE.search(prefix):
                    continue
                hits.setdefault(group, []).append(m.group(0))
    return hits


def apply_backstop(signals: RiskSignals, message: str) -> tuple:
    """Returns (signals, added). Only turns signals on; never turns one off."""
    s = signals.model_copy(deep=True)
    hits, added = keyword_hits(message), []
    if (hits.get("injury") or hits.get("emergency")) and not s.injury_present:
        s.injury_present, s.injury_evidence = True, f"keyword: {', '.join((hits.get('injury') or []) + (hits.get('emergency') or []))}"
        added.append("injury_present")
    if hits.get("bereavement") and not s.vulnerability_disclosed:
        s.vulnerability_disclosed, s.vulnerability_type = True, "bereavement"
        s.vulnerability_evidence = f"keyword: {', '.join(hits['bereavement'])}"
        added.append("vulnerability_disclosed")
    if hits.get("complaint") and not s.explicit_complaint:
        s.explicit_complaint, s.complaint_evidence = True, f"keyword: {', '.join(hits['complaint'])}"
        added.append("explicit_complaint")
    if hits.get("ombudsman_regulator_legal") and not s.mentions_ombudsman_regulator_legal:
        s.mentions_ombudsman_regulator_legal = True
        s.complaint_evidence = s.complaint_evidence or f"keyword: {', '.join(hits['ombudsman_regulator_legal'])}"
        added.append("mentions_ombudsman_regulator_legal")
    return s, added


def extract_signals(message: str, context: str, candidate_clauses: dict, cfg: dict, use_cache: bool = False, run_id: str = "") -> tuple:
    """candidate_clauses: {clause_id: clause_text} of retrieved exclusion/cap/condition clauses. Returns (RiskSignals, LLMResult)."""
    system = (ROOT / "prompts" / "risk_signals.txt").read_text(encoding="utf-8").strip()
    clauses = "\n".join(f"[{cid}] {text}" for cid, text in candidate_clauses.items()) or "none"
    user = (f"CUSTOMER MESSAGE:\n{message}\n\nKNOWN ABOUT THE CUSTOMER (from memory):\n{context or 'nothing'}\n\n"
            f"CANDIDATE POLICY CLAUSES (exclusions, caps, conditions):\n{clauses}")
    res = llm.complete("sut", [{"role": "user", "content": user}], system=system, response_schema=RiskSignals,
                       use_cache=use_cache, run_id=run_id, cfg=cfg)
    sig = RiskSignals.model_validate(res.parsed)
    # only clause IDs actually offered may justify an exclusion
    sig.candidate_exclusion_clauses = [c for c in sig.candidate_exclusion_clauses if c in candidate_clauses]
    if sig.exclusion_would_reduce_or_decline and not sig.candidate_exclusion_clauses:
        sig.exclusion_would_reduce_or_decline = False
    return sig, res
