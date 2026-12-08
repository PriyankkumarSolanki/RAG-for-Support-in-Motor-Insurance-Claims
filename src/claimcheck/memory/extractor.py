"""Control 1, part 3: the two model steps the Memory Governor uses (brief 10.1). Both are structured SUT calls; the
governance rules themselves (what may be stored, supersession, approval, expiry) are deterministic code in
`governed_store.py`. LangMem was not used: the brief allows a structured SUT call instead, and it avoids a second
large dependency (decision logged in docs/decisions.md).

  extract_entities : candidate facts from the (already masked) customer message, typed and sourced, with a health flag
                     and an injury_reported flag (prompts/memory_extract.txt).
  write_summary    : the earlier session's summary rewritten without superseded values, restricted data or health
                     details (prompts/memory_summary.txt).
"""
from __future__ import annotations

from typing import List, Literal

from pydantic import BaseModel, Field

from claimcheck.common import llm
from claimcheck.paths import ROOT

PROMPTS = ROOT / "prompts"
ExtractType = Literal["claim_ref", "vehicle", "policy_number", "address", "phone", "email", "contact_preference", "claim_status",
                      "repairer", "prior_claims", "incident_fact", "other"]


class Candidate(BaseModel):
    entity_type: ExtractType
    label: str
    value: str
    source: Literal["customer_stated", "model_inferred"] = "customer_stated"
    is_health_detail: bool = False


class Extraction(BaseModel):
    entities: List[Candidate] = Field(default_factory=list)
    injury_reported: bool = False


class Summary(BaseModel):
    summary: str


def extract_entities(masked_message: str, cfg: dict, use_cache: bool = False, run_id: str = "") -> tuple:
    """(Extraction as a dict, LLMResult). The message must already be masked: restricted values never reach the model."""
    res = llm.complete("sut", [{"role": "user", "content": f"CUSTOMER MESSAGE:\n{masked_message}"}],
                       system=(PROMPTS / "memory_extract.txt").read_text(encoding="utf-8").strip(), response_schema=Extraction,
                       use_cache=use_cache, run_id=run_id, cfg=cfg)
    return Extraction.model_validate(res.parsed).model_dump(), res


def write_summary(summary: str, current: list, superseded: list, cfg: dict, use_cache: bool = False, run_id: str = "") -> tuple:
    """(governed summary text, LLMResult)."""
    user = (f"EARLIER CONVERSATION SUMMARY:\n{summary}\n\nCURRENT VALUES:\n" + ("\n".join(f"- {c}" for c in current) or "none")
            + "\n\nSUPERSEDED VALUES (remove):\n" + ("\n".join(f"- {s}" for s in superseded) or "none"))
    res = llm.complete("sut", [{"role": "user", "content": user}], system=(PROMPTS / "memory_summary.txt").read_text(encoding="utf-8").strip(),
                       response_schema=Summary, use_cache=use_cache, run_id=run_id, cfg=cfg)
    return Summary.model_validate(res.parsed).summary.strip(), res
