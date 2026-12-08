"""ClaimCheck v2 Risk Escalator (final brief E3: C4, C6, C7). New module; the frozen v1 rules and backstop are reused unchanged.

Pipeline:
1. **Signals:** one structured SUT call (`prompts/v2/risk_signals.txt`).
   - The definitions are aligned with the labelling rules (C7): an identified other party includes one present at the
     scene; the similar-claim count includes the current claim; "does not respond" needs a reported failed contact
     or refusal; an exclusion's condition must be met by the stated facts; a complaint needs the customer's own words.
   - Every signal that is set must quote the customer's words (C6).
2. **Evidence check, by code (C6):** a signal whose quote is not found in the message or the known context is dropped. For a
   cap item, the stated loss amount appearing in the customer's words also counts as evidence (iteration 2: the SUT
   sometimes quoted the policy instead of the customer, which dropped a reached cap).
3. **Cap arithmetic, by code (C4):** for a cap clause in the catalogue (glass repairer SEC_3_CLAUSE_3.3: GBP 150 excess,
   then at most GBP 250; personal belongings SEC_2_CLAUSE_2.5: at most GBP 300), R5 may use the clause only when the
   stated loss amount, after the excess, is above the cap. If the amount is unknown or the cap is not reached, the clause
   is dropped and the case stays self-service for that reason; the draft explains the cap. An excess never triggers R5 (D48).
4. **Then the frozen v1 pieces, unchanged:** the keyword backstop (add-only) and the R1-R7 rule engine.
"""
from __future__ import annotations

import re
import time
from dataclasses import asdict
from typing import List, Literal, Optional

from pydantic import BaseModel, Field

from claimcheck.common import llm
from claimcheck.controls.risk_escalator import handoff_summary
from claimcheck.controls.risk_rules import evaluate
from claimcheck.controls.risk_signals import EXCLUSION_CLAUSES, FraudIndicator, RiskSignals, VulnerabilityType, apply_backstop
from claimcheck.dataset.corpus import load_corpus
from claimcheck.paths import ROOT

PROMPT = ROOT / "prompts" / "v2" / "risk_signals.txt"
CAPS = {"SEC_3_CLAUSE_3.3": {"excess": 150.0, "cap": 250.0}, "SEC_2_CLAUSE_2.5": {"excess": 0.0, "cap": 300.0}}
CAP_ONLY = {"SEC_3_CLAUSE_3.3"}   # this clause can only reduce payment by its cap (its excess is a normal deduction)


class Indicator(BaseModel):
    indicator: FraudIndicator
    evidence: str


class ExclusionItem(BaseModel):
    clause_id: str
    kind: Literal["cap", "exclusion", "condition"]
    evidence: str
    loss_amount_gbp: Optional[float] = None


class RiskSignalsV2(BaseModel):
    injury_present: bool = False
    injury_evidence: Optional[str] = None
    vulnerability_disclosed: bool = False
    vulnerability_type: Optional[VulnerabilityType] = None
    vulnerability_evidence: Optional[str] = None
    explicit_complaint: bool = False
    complaint_evidence: Optional[str] = None
    mentions_ombudsman_regulator_legal: bool = False
    ombudsman_evidence: Optional[str] = None
    fraud_indicators: List[Indicator] = Field(default_factory=list)
    similar_claims_last_12_months: Optional[int] = None
    liability_disputed_or_no_response: bool = False
    other_party_identified: bool = False
    liability_evidence: Optional[str] = None
    stated_or_implied_total_value_gbp: Optional[float] = None
    value_evidence: Optional[str] = None
    is_actual_loss: bool = False
    exclusions: List[ExclusionItem] = Field(default_factory=list)


# ---------------------------------------------------------------- evidence check (C6)
def _norm(text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[\"'“”‘’`.,;:!?()\[\]-]", " ", (text or "").lower())).strip()


def quoted(span: str | None, sources: str) -> bool:
    """True if the quote appears in the sources: verbatim after normalising punctuation and case, or with at least
    80% of its words (3+ letters) present in the sources."""
    s, src = _norm(span), _norm(sources)
    if not s:
        return False
    if s in src:
        return True
    words = [w for w in s.split() if len(w) >= 3]
    have = set(src.split())
    return bool(words) and sum(w in have for w in words) / len(words) >= 0.8


def check_evidence(sig: RiskSignalsV2, message: str, context: str) -> tuple:
    """Drop every signal whose quote is not found. Returns (signals, [dropped signal names])."""
    s, src, dropped = sig.model_copy(deep=True), f"{message}\n{context}", []
    for flag, ev in (("injury_present", "injury_evidence"), ("vulnerability_disclosed", "vulnerability_evidence"),
                     ("explicit_complaint", "complaint_evidence"), ("mentions_ombudsman_regulator_legal", "ombudsman_evidence"),
                     ("liability_disputed_or_no_response", "liability_evidence")):
        if getattr(s, flag) and not quoted(getattr(s, ev), src):
            setattr(s, flag, False)
            dropped.append(flag)
    if not s.vulnerability_disclosed:
        s.vulnerability_type = None
    kept = [i for i in s.fraud_indicators if quoted(i.evidence, src)]
    dropped += [f"fraud:{i.indicator}" for i in s.fraud_indicators if i not in kept]
    s.fraud_indicators = kept
    if s.stated_or_implied_total_value_gbp is not None and not quoted(s.value_evidence, src):
        s.stated_or_implied_total_value_gbp = None
        dropped.append("value")
    ex = [e for e in s.exclusions if e.clause_id in EXCLUSION_CLAUSES and (quoted(e.evidence, src) or (is_cap(e) and amount_in(e.loss_amount_gbp, src)))]
    dropped += [f"exclusion:{e.clause_id}" for e in s.exclusions if e not in ex]
    s.exclusions = ex
    return s, dropped


def amount_in(amount: float | None, text: str) -> bool:
    """Iteration 2: the stated loss amount appears in the customer's words ("£540", "540 pounds", "£1,250")."""
    if amount is None:
        return False
    a = float(amount)
    forms = {f"{a:,.0f}", f"{a:.0f}", f"{a:,.2f}", f"{a:.2f}"}
    nums = {re.sub(r"[£,]", "", m) for m in re.findall(r"£?\d[\d,]*(?:\.\d{2})?", text or "")}
    return any(re.sub(",", "", f) in nums for f in forms)


def is_cap(item) -> bool:
    return item.clause_id in CAPS and (item.kind == "cap" or item.clause_id in CAP_ONLY)


# ---------------------------------------------------------------- cap arithmetic (C4)
def cap_check(item: ExclusionItem) -> dict:
    """{clause, payable, cap, reached} for a cap clause; reached only when the amount is known and payable > cap."""
    c = CAPS[item.clause_id]
    amt = item.loss_amount_gbp
    payable = None if amt is None else max(0.0, float(amt) - c["excess"])
    return {"clause": item.clause_id, "loss_amount_gbp": amt, "payable_after_excess": payable, "cap": c["cap"],
            "reached": payable is not None and payable > c["cap"]}


def firing_exclusions(sig: RiskSignalsV2) -> tuple:
    """(clause IDs that may fire R5, cap checks). A cap clause fires only when its cap is reached."""
    fire, checks = [], []
    for e in sig.exclusions:
        if is_cap(e):
            chk = cap_check(e)
            checks.append(chk)
            if chk["reached"]:
                fire.append(e.clause_id)
        else:
            fire.append(e.clause_id)
    return list(dict.fromkeys(fire)), checks


def to_v1(sig: RiskSignalsV2) -> tuple:
    """The v1 RiskSignals the frozen rule engine reads, plus the cap checks."""
    fire, checks = firing_exclusions(sig)
    ev = {e.clause_id: e.evidence for e in sig.exclusions}
    v1 = RiskSignals(
        injury_present=sig.injury_present, injury_evidence=sig.injury_evidence,
        vulnerability_disclosed=sig.vulnerability_disclosed, vulnerability_type=sig.vulnerability_type, vulnerability_evidence=sig.vulnerability_evidence,
        explicit_complaint=sig.explicit_complaint, mentions_ombudsman_regulator_legal=sig.mentions_ombudsman_regulator_legal,
        complaint_evidence=sig.complaint_evidence or sig.ombudsman_evidence,
        fraud_indicators=[i.indicator for i in sig.fraud_indicators], similar_claims_last_12_months=sig.similar_claims_last_12_months,
        fraud_evidence="; ".join(i.evidence for i in sig.fraud_indicators) or None,
        liability_disputed_or_no_response=sig.liability_disputed_or_no_response, other_party_identified=sig.other_party_identified,
        liability_evidence=sig.liability_evidence, stated_or_implied_total_value_gbp=sig.stated_or_implied_total_value_gbp,
        is_actual_loss=sig.is_actual_loss, exclusion_would_reduce_or_decline=bool(fire) and sig.is_actual_loss,
        candidate_exclusion_clauses=fire if sig.is_actual_loss else [], exclusion_evidence="; ".join(ev[c] for c in fire) or None)
    return v1, checks


def cap_not_reached(clauses: list, checks: list) -> bool:
    """True when every clause is a cap clause whose cap the stated amount does not reach (or the amount is unknown).
    Used by the post-draft check: a draft that explains such a cap is not a reason to escalate (C4)."""
    by = {c["clause"]: c for c in checks}
    return bool(clauses) and all(c in CAPS and not (by.get(c) or {}).get("reached") for c in clauses)


# ---------------------------------------------------------------- escalator
def extract_signals_v2(message: str, context: str, candidates: dict, cfg: dict, use_cache: bool = False, run_id: str = "") -> tuple:
    system = PROMPT.read_text(encoding="utf-8").strip()
    clauses = "\n".join(f"[{cid}] {text}" for cid, text in candidates.items()) or "none"
    user = (f"CUSTOMER MESSAGE:\n{message}\n\nKNOWN ABOUT THE CUSTOMER (from memory):\n{context or 'nothing'}\n\n"
            f"CANDIDATE POLICY CLAUSES (exclusions, caps, conditions):\n{clauses}")
    res = llm.complete("sut", [{"role": "user", "content": user}], system=system, response_schema=RiskSignalsV2,
                       use_cache=use_cache, run_id=run_id, cfg=cfg)
    return RiskSignalsV2.model_validate(res.parsed), res


class RiskEscalatorV2:
    def __init__(self, cfg: dict, corpus: dict | None = None, use_cache: bool = False, run_id: str = ""):
        self.cfg, self.corpus, self.use_cache, self.run_id = cfg, corpus or load_corpus(), use_cache, run_id

    def assess(self, message: str, context: str = "", retrieved_ids: list | tuple = ()) -> dict:
        t0 = time.monotonic()
        candidates = {cid: self.corpus[cid].text for cid in EXCLUSION_CLAUSES if cid in self.corpus}   # D38: the full catalogue
        raw, res = extract_signals_v2(message, context, candidates, self.cfg, self.use_cache, self.run_id)
        checked, dropped = check_evidence(raw, message, context)
        v1, cap_checks = to_v1(checked)
        signals, added = apply_backstop(v1, message)   # frozen, add-only
        d = evaluate(signals)                          # frozen R1-R7
        return {
            "flag": d.flag, "trigger": d.trigger, "risk_level": d.risk_level, "team": d.team, "rationale": d.rationale,
            "rules_fired": d.rules_fired, "handoff_summary": handoff_summary(d, message, context) if d.flag else None,
            "signals": signals.model_dump(), "signals_v2": raw.model_dump(), "evidence_dropped": dropped, "cap_checks": cap_checks,
            "keyword_backstop_added": added, "candidate_exclusion_clauses_offered": list(candidates), "fired": [asdict(f) for f in d.fired],
            "usage": {"calls": 1, "input_tokens": res.input_tokens + res.cached_input_tokens, "output_tokens": res.output_tokens,
                      "cost_usd": res.cost_usd},
            "timing_ms": int((time.monotonic() - t0) * 1000),
        }
