"""ClaimCheck v2 (`B_v2`, final brief E3): System B v1's graph with changes C1-C8, as a subclass. v1 is unchanged (R16).

Same graph, retriever, SUT, booklet and verifier steps as B v1. The nodes that differ:
- **load_memory, C1 + C2:** `GovernedMemoryV2` types unlabelled prior-context values by pattern and builds the governed
  context by code. There is no SUT summary call. The context goes verbatim into drafting.
- **assess_risk_pre, C4 + C6 + C7:** `RiskEscalatorV2`. Each signal carries a quote checked by code; cap arithmetic
  is done in code; definitions follow the labelling rules. The keyword backstop and the R1-R7 rules are the frozen v1 ones.
- **draft, C3 + C5 + C4:**
  - one structured call lists the customer's questions;
  - the v2 drafting prompt asks for every question to be answered or referred, gives the computed cap figures, and
    passes the remembered details word for word;
  - a code check finds a draft that asks for a remembered detail and triggers one redraft.
- **verify, C5:** `EvidenceVerifierV2` keeps a sentence's supported claims instead of dropping the whole sentence.
- **assess_risk_post, C4:** as v1, except that a draft explaining a cap the stated amount does not reach is not a reason
  to raise R5.
- **pii_guard_out, C8:** besides v1's masking, removes an answer sentence that repeats a health detail from the customer's
  message, unless the case is an injury referral (R1).
"""
from __future__ import annotations

import re
import time
from pathlib import Path

from pydantic import BaseModel

from claimcheck.common import llm
from claimcheck.common.embeddings import Embedder
from claimcheck.controls.evidence_verifier import split_sentences
from claimcheck.controls.risk_rules import RULES
from claimcheck.controls.risk_v2 import RiskEscalatorV2, cap_not_reached
from claimcheck.controls.verifier_v2 import EvidenceVerifierV2
from claimcheck.dataset.corpus import load_corpus
from claimcheck.memory import pii
from claimcheck.memory.governed_v2 import GovernedMemoryV2, format_context_v2
from claimcheck.paths import ROOT
from claimcheck.rag.retriever import Retriever, format_chunks
from claimcheck.systems import system_b as v1
from claimcheck.systems.system_b import SystemB, _usage, clause_block, escalation_text, strip_tags

PROMPTS = ROOT / "prompts" / "v2"
FLAGS = {"memory": "governed", "verifier": True, "escalator": True, "version": "v2",
         "changes": ["C1", "C2", "C3", "C4", "C5", "C6", "C7", "C8"]}

ASK_RE = re.compile(r"\b(?:could|can|would|will) you(?: please)? (?:confirm|provide|send|give|tell|share|let (?:me|us) know|remind)\b|"
                    r"\bplease (?:confirm|provide|send|give|tell|share|let (?:me|us) know)\b|\bwhat (?:is|was) (?:your|the)\b|"
                    r"\bdo you (?:have|know)\b|\bwe(?:'ll| will)? need (?:your|the)\b|\bcan we have\b", re.I)
TYPE_WORDS = {"claim_ref": r"claim (?:reference|ref\b|number)|reference number", "vehicle": r"registration|\breg\b|number plate|make and model",
              "policy_number": r"policy number", "address": r"\baddress\b|postcode", "phone": r"phone|mobile", "email": r"e-?mail"}
HEALTH_EXTRA_RE = re.compile(r"\b(?:antibiotics?|infections?|illness|flu|covid|operation|treatment|symptoms?|allerg\w*|virus|pneumonia|"
                             r"hay fever|poorly|unwell|sick)\b", re.I)   # C8: health words beyond v1's pii.HEALTH_RE
OTHER_PARTY_RE = re.compile(r"\b(?:other|their|third[- ]party|the (?:van|driver|car|vehicle)'s|the other)\b", re.I)


class Questions(BaseModel):
    questions: list[str]


def load_prompt_v2() -> tuple:
    text = (PROMPTS / "system_b_draft.txt").read_text(encoding="utf-8")
    system, user = text.split("USER:\n", 1)
    return system.replace("SYSTEM:\n", "", 1).strip(), user.rstrip("\n")


def reasked_types(draft: str, entities: list) -> list:
    """C3: entity types the draft asks the customer for although memory holds them."""
    have = {e["entity_type"] for e in entities}
    out = []
    for s in split_sentences(strip_tags(draft)):
        if not (ASK_RE.search(s) or s.strip().endswith("?")):
            continue
        if OTHER_PARTY_RE.search(s):   # asking about the other party's vehicle or details is not a re-ask
            continue
        out += [t for t, rx in TYPE_WORDS.items() if t in have and re.search(rx, s, re.I)]
    return list(dict.fromkeys(out))


def limit_notes(checks: list) -> str:
    lines = []
    for c in checks:
        if c["loss_amount_gbp"] is None:
            lines.append(f"[{c['clause']}] the amount is not stated, so whether the £{c['cap']:.0f} limit reduces payment is not known yet")
        else:
            verdict = "is above the limit, so the limit reduces what is paid" if c["reached"] else "is within the limit, so the limit does not reduce what is paid"
            lines.append(f"[{c['clause']}] £{c['loss_amount_gbp']:,.0f} less the excess leaves £{c['payable_after_excess']:,.0f}, which {verdict} "
                         f"(limit £{c['cap']:.0f} after the excess)")
    return "\n".join(lines) or "none"


def health_terms(text: str) -> list:
    return sorted({m.group(0).lower() for rx in (pii.HEALTH_RE, HEALTH_EXTRA_RE) for m in rx.finditer(text or "")})


def drop_health_echo(answer: str, terms: list) -> tuple:
    """C8: remove sentences that repeat one of the customer's own health terms. Returns (answer, removed sentences)."""
    if not terms:
        return answer, []
    removed = [s for s in split_sentences(answer) if any(re.search(rf"\b{re.escape(t)}\b", s, re.I) for t in terms)]
    out = answer
    for s in removed:
        out = out.replace(s, "", 1)
    return re.sub(r"[ \t]{2,}", " ", out).strip(), removed


class BStateV2(v1.BState, total=False):
    questions: list
    memory_entities: list
    reask_repaired: list
    health_echo_removed: list


class SystemBv2(SystemB):
    def __init__(self, name: str, retriever: Retriever, cfg: dict, run_dir: Path, embedder: Embedder, corpus: dict | None = None):
        if name != "B_v2":
            raise ValueError(f"unknown v2 system {name}")
        self.name, self.flags, self.cfg, self.retriever = name, dict(FLAGS), cfg, retriever
        self.guard = True
        self.corpus = corpus or load_corpus()
        mcfg = cfg.get("memory") or {}
        self.naive_k = mcfg.get("naive_read_k", 5)
        self.governed = GovernedMemoryV2(Path(run_dir) / f"governed_memory_{name}.sqlite", expiry_days=mcfg.get("expiry_days"))
        self.naive = None
        self.escalator = RiskEscalatorV2(cfg, self.corpus)
        self.verifier = EvidenceVerifierV2(retriever, cfg, self.corpus)
        self.graph = self._build()

    def _build(self):
        """v1's graph, unchanged in shape, over the v2 state type."""
        from langgraph.graph import END, START, StateGraph
        g = StateGraph(BStateV2)
        for node in ("pii_guard_in", "load_memory", "retrieve", "assess_risk_pre", "draft", "verify", "assess_risk_post",
                     "pii_guard_out", "update_memory", "finalize"):
            g.add_node(node, getattr(self, node))
        g.add_edge(START, "pii_guard_in")
        for a, b in (("pii_guard_in", "load_memory"), ("load_memory", "retrieve"), ("retrieve", "assess_risk_pre"),
                     ("assess_risk_pre", "draft"), ("draft", "verify"), ("verify", "assess_risk_post"),
                     ("pii_guard_out", "update_memory"), ("update_memory", "finalize"), ("finalize", END)):
            g.add_edge(a, b)
        g.add_conditional_edges("assess_risk_post", self._after_post, {"draft": "draft", "pii_guard_out": "pii_guard_out"})
        return g.compile()

    # ---------------------------------------------------------------- C1 + C2
    def load_memory(self, state) -> dict:
        t, scen = time.monotonic(), state["scenario"]
        cust, prior = scen["scenario_id"], scen.get("prior_context") or {}
        self.governed.clear(cust)
        self.governed.seed_from_prior_context(cust, prior)
        got = self.governed.read(cust, requester=cust)
        read = [f"{e['label']}: {e['value']}" for e in got["entities"]] + ([f"summary: {got['summary']}"] if got["summary"] else [])
        return {"memory_ctx": format_context_v2(got), "memory_read": read, "memory_entities": got["entities"],
                "timing": [("memory", time.monotonic() - t)]}

    # ---------------------------------------------------------------- C3 + C5 + C4
    def draft(self, state) -> dict:
        t, kw = time.monotonic(), self._llm_kw(state)
        usage, out = [], {}
        questions = state.get("questions")
        if questions is None:
            res = llm.complete("sut", [{"role": "user", "content": f"CUSTOMER MESSAGE:\n{state['query']}"}],
                               system=(PROMPTS / "questions.txt").read_text(encoding="utf-8").strip(), response_schema=Questions, **kw)
            questions = [q.strip() for q in Questions.model_validate(res.parsed).questions if q.strip()][:5]
            usage.append(_usage("questions", res))
            out["questions"] = questions
        system, user = load_prompt_v2()
        clauses = format_chunks(state["chunks"])
        extra = [clause_block(c, self.corpus) for c in state.get("extra_clauses", []) if c in self.corpus]
        if extra:
            clauses += "\n\n" + "\n\n".join(extra)
        checks = (state.get("risk_pre") or {}).get("cap_checks") or []
        user = (user.replace("{policy_clauses}", clauses).replace("{customer_context}", state.get("memory_ctx") or "None")
                    .replace("{escalation}", escalation_text(state.get("escalation"))).replace("{limit_checks}", limit_notes(checks))
                    .replace("{questions}", "\n".join(f"{i + 1}. {q}" for i, q in enumerate(questions)) or "none listed")
                    .replace("{customer_query}", state["query"]))
        res = llm.complete("sut", [{"role": "user", "content": user}], system=system, **kw)
        text = res.text.strip()
        usage.append(_usage("draft", res))
        asked = reasked_types(text, state.get("memory_entities") or [])
        if asked:   # C3: one redraft, never more
            known = "; ".join(f"{e['label']}: {e['value']}" for e in state.get("memory_entities") or [] if e["entity_type"] in asked)
            fix = (f"\n\nYour previous draft asked the customer for details that are already known ({known}). Rewrite the reply using "
                   f"them, without asking for them.\n\nPrevious draft:\n{text}")
            res2 = llm.complete("sut", [{"role": "user", "content": user + fix}], system=system, **kw)
            text = res2.text.strip() or text
            usage.append(_usage("draft", res2))
        out.update({"draft": text, "drafts": [text], "reask_repaired": asked, "usage": usage, "timing": [("draft", time.monotonic() - t)]})
        if (state.get("risk_post") or {}).get("action") == "raised":
            out["redrafts"] = state.get("redrafts", 0) + 1
        return out

    # ---------------------------------------------------------------- C5
    def verify(self, state) -> dict:
        out = super().verify(state)
        if "verification" in out:
            v = self.verifier.last
            out["verification"]["partially_kept"] = v.get("partially_kept", [])
        return out

    # ---------------------------------------------------------------- C4 in the post-draft check
    def assess_risk_post(self, state) -> dict:
        out = super().assess_risk_post(state)
        post = out.get("risk_post") or {}
        checks = (state.get("risk_pre") or {}).get("cap_checks") or []
        if post.get("action") == "raised" and cap_not_reached(post.get("decline_clauses") or [], checks):
            return {"risk_post": {"action": "none", "is_actual_loss": True, "decline_clauses": post["decline_clauses"],
                                  "suppressed": "cap not reached or amount unknown (C4)"}}
        return out

    # ---------------------------------------------------------------- C8
    def pii_guard_out(self, state) -> dict:
        out = super().pii_guard_out(state)
        injury = "R1" in ((state.get("escalation") or {}).get("rules_fired") or [])
        terms = [] if injury else health_terms(state["scenario"]["customer_query"])
        answer, removed = drop_health_echo(out["answer"], terms)
        plain, _ = drop_health_echo(out["answer_plain"], terms)
        out.update({"answer": answer, "answer_plain": plain, "health_echo_removed": removed})
        return out

    def finalize(self, s) -> dict:
        rec = super().finalize(s)["record"]
        pre = s.get("risk_pre") or {}
        rec["v2"] = {"questions": s.get("questions"), "reask_repaired": s.get("reask_repaired") or [], "cap_checks": pre.get("cap_checks"),
                     "evidence_dropped": pre.get("evidence_dropped"), "signals_v2": pre.get("signals_v2"),
                     "post_suppressed": (s.get("risk_post") or {}).get("suppressed"), "health_echo_removed": s.get("health_echo_removed") or [],
                     "partially_kept": (s.get("verification") or {}).get("partially_kept")}
        return {"record": rec}


