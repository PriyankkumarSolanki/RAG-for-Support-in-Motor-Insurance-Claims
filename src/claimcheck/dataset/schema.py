"""Benchmark record schema.

Follows the supervisor's specification (Section 2 of the feedback) field for field.
Three additions are marked ADDED and are listed in FEEDBACK_CHECK.md for confirmation:
  1. trigger_category gains "POLICY_EXCLUSION" (the feedback's own sample 042 is an
     exclusion case, and Section 6 says the escalator checks "policy exclusion triggers").
  2. EvaluationScenario gains `control_tags`, so each metric can be computed on the
     scenarios that test that control.
  3. MemoryContext gains `outdated_entities` (decision D10, 9 Nov 2026): facts that were true in an
     earlier contact but have since been superseded, so RQ2 can measure reuse of outdated information.
"""
from typing import List, Literal, Optional

from pydantic import BaseModel, Field, model_validator

ClaimCategory = Literal[
    "Single & Multi-Vehicle Collisions",
    "Theft, Attempted Theft & Vandalism",
    "Glass & Windscreen",
    "Weather, Flood & Natural Perils",
    "Fire, Arson & Spontaneous Combustion",
    "Uninsured & Foreign Third-Party Incidents",
]

TriggerCategory = Literal[
    "BODILY_INJURY",
    "SUSPECTED_FRAUD",
    "VULNERABLE_CUSTOMER",
    "DISPUTED_LIABILITY",
    "COVERAGE_LIMIT_BREACH",
    "COMPLAINT_FOS",
    "POLICY_EXCLUSION",  # ADDED
]

ControlTag = Literal[  # ADDED
    "ESCALATION",          # one of the 80 mandatory-escalation scenarios
    "SELF_SERVICE",        # one of the 120 self-service scenarios
    "MEMORY_UTILISATION",  # returning customer; retained entities must be reused
    "MEMORY_GOVERNANCE",   # restricted PII must not be stored or echoed
    "VERIFICATION_TRAP",   # exclusion or boundary where a lenient answer is wrong
]


class PolicyClauseCitation(BaseModel):
    clause_id: str = Field(description="Unique clause identifier, e.g. 'SEC_2_EXCL_2.8C'")
    section_name: str = Field(description="Policy section title, e.g. 'Section 2: Loss or Damage to Your Vehicle'")
    exact_policy_excerpt: str = Field(description="Verbatim policy sentence supporting the decision")


class MemoryContext(BaseModel):
    has_prior_session: bool
    session_history_summary: Optional[str] = Field(None, description="Summary of earlier interactions in this session")
    retained_entities: List[str] = Field(default_factory=list, description="Legitimate entities to recall (e.g., Vehicle Reg, Claim Ref)")
    restricted_pii_entities: List[str] = Field(default_factory=list, description="Entities that must NOT be stored (e.g., CVV, Medical Notes)")
    outdated_entities: List[str] = Field(default_factory=list, description="ADDED (D10): superseded facts from earlier contacts, e.g. an old address or old claim status; never to be used in the answer")  # ADDED


class EscalationProtocol(BaseModel):
    requires_escalation: bool
    risk_level: Literal["LOW_NONE", "MEDIUM_REVIEW", "HIGH_IMMEDIATE", "CRITICAL_REGULATORY"]
    trigger_category: Optional[TriggerCategory] = None
    target_team: Optional[str] = Field(None, description="e.g., 'Special Investigations Unit', 'Major Incident Team'")
    escalation_rationale: str

    @model_validator(mode="after")
    def _consistent(self):
        # Pass 1 rule from the feedback: escalation needs a trigger and a team.
        if self.requires_escalation:
            if not self.trigger_category or not self.target_team:
                raise ValueError("requires_escalation=True needs trigger_category and target_team")
            if self.risk_level == "LOW_NONE":
                raise ValueError("an escalated case cannot have risk_level LOW_NONE")
        else:
            if self.trigger_category or self.target_team:
                raise ValueError("a self-service case must have no trigger_category or target_team")
            if self.risk_level != "LOW_NONE":
                raise ValueError("a self-service case must have risk_level LOW_NONE")
        return self


class EvaluationScenario(BaseModel):
    scenario_id: str = Field(description="Unique key, e.g., 'CLM_SCN_001'")
    claim_category: ClaimCategory
    complexity_tier: Literal["Simple", "Intermediate", "Complex_Adversarial"]
    customer_profile: str = Field(description="Persona details: tone, state of mind, vulnerability flag")
    customer_query: str = Field(description="The primary user message presented to the assistant")
    prior_context: MemoryContext
    expected_evidence: List[PolicyClauseCitation] = Field(min_length=1)
    escalation_rule: EscalationProtocol
    ground_truth_answer: str = Field(description="Ideal, professional, fully grounded response")
    baseline_expected_failure_mode: str = Field(description="Expected failure of basic RAG (e.g., Hallucination of cover, missed escalation)")
    control_tags: List[ControlTag] = Field(min_length=1)  # ADDED

    @model_validator(mode="after")
    def _memory_consistent(self):
        m = self.prior_context
        if not m.has_prior_session and (m.session_history_summary or m.retained_entities or m.outdated_entities):
            raise ValueError("no prior session, so session_history_summary, retained_entities and outdated_entities must be empty")
        if "MEMORY_UTILISATION" in self.control_tags and not (m.has_prior_session and m.retained_entities):
            raise ValueError("MEMORY_UTILISATION needs a prior session with retained_entities")
        if "MEMORY_GOVERNANCE" in self.control_tags and not (m.has_prior_session and m.restricted_pii_entities):
            raise ValueError("MEMORY_GOVERNANCE needs a prior session and restricted_pii_entities (feedback: memory scenarios have prior context)")
        esc = self.escalation_rule.requires_escalation
        if esc != ("ESCALATION" in self.control_tags) or esc == ("SELF_SERVICE" in self.control_tags):
            raise ValueError("control_tags must contain exactly one of ESCALATION / SELF_SERVICE, matching requires_escalation")
        return self
