"""System B and its ablations (brief 10.2-10.3): one LangGraph StateGraph, configured by flags.

Nodes, in order:
   1 pii_guard_in     mask card, security-code, expiry, bank and NI data in the message (governed-memory variants)
   2 load_memory      governed: fresh namespace, seeded from the prior context, governed read; naive: as System A
   3 retrieve         the same retriever as System A, top-3
   4 assess_risk_pre  Risk Escalator on the message plus memory (escalator variants)
   5 draft            SUT drafting prompt (prompts/system_b_draft.txt, Appendix B.2)
   6 verify           Evidence Verifier with one repair loop (verifier variants)
   7 assess_risk_post confirm, or raise POLICY_EXCLUSION from the verified draft on an actual loss; a raise loops back
                      once to draft (a holding reply) and verify; an escalation is never lowered
   8 pii_guard_out    final scan of the answer (governed-memory variants)
   9 update_memory    governed write (extract -> personal-data policy -> supersede -> approve -> audit), or naive append
  10 finalize         the shared output record (brief 6.5)

Variants (configuration flags only; same code path, prompts, retriever and SUT):
  B      governed memory + verifier + escalator
  B_mem  governed memory
  B_ver  naive memory + verifier
  B_esc  naive memory + escalator
  B_typed  post hoc (D61), not part of the frozen comparison: B with unlabelled prior-context values typed by pattern
           in the governed store (governed_store.type_unlabelled); everything else is B's code path
Prompt rule: a variant without the escalator uses the drafting prompt with the [ESCALATION] blocks removed; a variant
without the verifier skips the verify node. The personal-data guards belong to Control 1 (the Memory Governor), so they
run only in the governed-memory variants. Clauses added beyond top-3 retrieval belong to a control: the escalation
clauses (fired rules' source clauses and R5's candidate exclusion clauses, D38) and GEN_COND_4.9 when personal data
was masked. Benchmark approval is simulated: answers are not sent, and memory writes follow the approval rules.
"""
from __future__ import annotations

import operator
import re
import time
from pathlib import Path
from typing import Annotated, Any, TypedDict

from langgraph.graph import END, START, StateGraph

from claimcheck.common import llm
from claimcheck.common.embeddings import Embedder
from claimcheck.controls.evidence_verifier import EvidenceVerifier
from claimcheck.controls.risk_escalator import RiskEscalator
from claimcheck.controls.risk_rules import RULES
from claimcheck.controls.risk_signals import EXCLUSION_CLAUSES
from claimcheck.dataset.corpus import load_corpus
from claimcheck.memory import pii
from claimcheck.memory.extractor import extract_entities, write_summary
from claimcheck.memory.governed_store import GovernedMemory, format_context
from claimcheck.memory.naive_store import NaiveMemory, format_notes
from claimcheck.paths import ROOT
from claimcheck.rag.retriever import Retriever, format_chunks
from claimcheck.systems.base import RunContext, empty_record

PROMPT_PATH = ROOT / "prompts" / "system_b_draft.txt"
VARIANTS = {
    "B": {"memory": "governed", "verifier": True, "escalator": True},
    "B_mem": {"memory": "governed", "verifier": False, "escalator": False},
    "B_ver": {"memory": "naive", "verifier": True, "escalator": False},
    "B_esc": {"memory": "naive", "verifier": False, "escalator": True},
    "B_typed": {"memory": "governed", "verifier": True, "escalator": True, "typed_unlabelled": True},   # post hoc (D61)
}
CLAUSE_ID = r"(?:SEC_\d+_(?:CLAUSE|EXCL)_\d+\.\d+[A-Z]?|GEN_COND_\d+\.\d+)"
CLAUSE_ID_RE = re.compile(CLAUSE_ID)
TAG_RE = re.compile(rf"\s*\[\s*{CLAUSE_ID}(?:\s*[,;/]\s*{CLAUSE_ID})*\s*\]")
DECLINE_RE = re.compile(r"\b(?:not covered|isn't covered|aren't covered|won't (?:be )?(?:pay|cover)|will not (?:pay|cover)|cannot (?:pay|cover)|"
                        r"can't (?:pay|cover)|do(?:es)?(?: not|n't) (?:pay|cover)|excluded|not pay|most we (?:will|would|can) pay|"
                        r"limited to|capped at|up to a maximum)\b", re.I)
_BLOCK_RE = re.compile(r"\[ESCALATION BEGIN\]\n.*?\[ESCALATION END\]\n", re.S)


def load_prompt(escalator: bool) -> tuple:
    text = PROMPT_PATH.read_text(encoding="utf-8")
    text = text.replace("[ESCALATION BEGIN]\n", "").replace("[ESCALATION END]\n", "") if escalator else _BLOCK_RE.sub("", text)
    system, user = text.split("USER:\n", 1)
    return system.replace("SYSTEM:\n", "", 1).strip(), user.rstrip("\n")


def strip_tags(text: str) -> str:
    return re.sub(r" +([.,;:!?])", r"\1", TAG_RE.sub("", text or "")).strip()


def tag_citations(text: str) -> list:
    """[{clause_id, sentence_index}] from inline [CLAUSE_ID] tags (variants without the verifier)."""
    out = []
    for i, s in enumerate(re.split(r"(?<=[.!?])\s+|\n+", text or "")):
        for tag in TAG_RE.findall(s):
            out += [{"clause_id": c, "sentence_index": i} for c in CLAUSE_ID_RE.findall(tag)]
    return out


def clause_block(cid: str, corpus: dict) -> str:
    c = corpus[cid]
    return f"[{cid} | {c.title}] {c.text}"


def escalation_text(esc: dict | None) -> str:
    if not esc or not esc.get("flag"):
        return "Not escalated: answer the customer's message in full."
    return (f"Escalated to the {esc['team']} (trigger {esc['trigger']}, risk {esc['risk_level']}). Reason: {esc['rationale']} "
            f"Policy terms that may apply: {', '.join(esc.get('clauses') or []) or 'see the clauses provided'}.")


def decline_evidence(sentences_with_ids: list) -> list:
    """Clause IDs of exclusion-catalogue clauses cited for a sentence that says the policy declines or limits payment."""
    return list(dict.fromkeys(cid for s, ids in sentences_with_ids if DECLINE_RE.search(s) for cid in ids if cid in EXCLUSION_CLAUSES))


class BState(TypedDict, total=False):
    scenario: dict
    ctx: Any
    query: str
    masked_in: list
    memory_ctx: str
    memory_read: list
    chunks: list
    extra_clauses: list
    risk_pre: dict
    escalation: dict
    draft: str
    drafts: Annotated[list, operator.add]
    verification: dict
    answer: str
    answer_plain: str
    citations: list
    risk_post: dict
    redrafts: int
    leaks: list
    memory_written: list
    store_snapshot: list
    usage: Annotated[list, operator.add]
    timing: Annotated[list, operator.add]
    t0: float
    record: dict


def _usage(stage: str, res) -> dict:
    return {"stage": stage, "calls": 1, "input_tokens": res.input_tokens + res.cached_input_tokens, "output_tokens": res.output_tokens,
            "cost_usd": res.cost_usd}


class SystemB:
    def __init__(self, name: str, retriever: Retriever, cfg: dict, run_dir: Path, embedder: Embedder, corpus: dict | None = None):
        if name not in VARIANTS:
            raise ValueError(f"unknown System B variant {name}")
        self.name, self.flags, self.cfg, self.retriever = name, VARIANTS[name], cfg, retriever
        self.guard = self.flags["memory"] == "governed"
        self.corpus = corpus or load_corpus()
        mcfg = cfg.get("memory") or {}
        self.naive_k = mcfg.get("naive_read_k", 5)
        self.governed = GovernedMemory(Path(run_dir) / f"governed_memory_{name}.sqlite", expiry_days=mcfg.get("expiry_days"),
                                       typed_unlabelled=self.flags.get("typed_unlabelled", False)) if self.guard else None
        self.naive = None if self.guard else NaiveMemory(Path(run_dir) / f"naive_memory_{name}.sqlite", embedder)
        self.escalator = RiskEscalator(cfg, self.corpus) if self.flags["escalator"] else None
        self.verifier = EvidenceVerifier(retriever, cfg, self.corpus) if self.flags["verifier"] else None
        self.graph = self._build()

    # ---------------------------------------------------------------- graph
    def _build(self):
        g = StateGraph(BState)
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

    def mermaid(self) -> str:
        return self.graph.get_graph().draw_mermaid()

    @staticmethod
    def _after_post(state: BState) -> str:
        return "draft" if (state.get("risk_post") or {}).get("action") == "raised" and state.get("redrafts", 0) == 0 else "pii_guard_out"

    def _llm_kw(self, state: BState) -> dict:
        ctx = state["ctx"]
        return {"use_cache": ctx.use_cache, "run_id": ctx.run_id, "cfg": self.cfg}

    # ---------------------------------------------------------------- nodes
    def pii_guard_in(self, state: BState) -> dict:
        t, q = time.monotonic(), state["scenario"]["customer_query"]
        if not self.guard:
            return {"query": q, "masked_in": []}
        masked, items = pii.mask(q)
        return {"query": masked, "masked_in": [{"type": i["type"], "stage": "input"} for i in items],
                "timing": [("pii", time.monotonic() - t)]}

    def load_memory(self, state: BState) -> dict:
        t, scen, kw = time.monotonic(), state["scenario"], self._llm_kw(state)
        cust, prior = scen["scenario_id"], scen.get("prior_context") or {}
        usage = []
        if self.guard:
            self.governed.clear(cust)

            def summarise(summary, current, superseded):
                text, res = write_summary(summary, current, superseded, **kw)
                usage.append(_usage("memory", res))
                return text
            self.governed.seed_from_prior_context(cust, prior, summarise)
            got = self.governed.read(cust, requester=cust)
            read = [f"{e['label']}: {e['value']}" for e in got["entities"]] + ([f"summary: {got['summary']}"] if got["summary"] else [])
            return {"memory_ctx": format_context(got), "memory_read": read, "usage": usage, "timing": [("memory", time.monotonic() - t)]}
        self.naive.clear(cust)
        self.naive.seed_from_prior_context(cust, prior)
        notes = self.naive.read(cust, state["query"], k=self.naive_k)
        return {"memory_ctx": format_notes(notes), "memory_read": notes, "timing": [("memory", time.monotonic() - t)]}

    def retrieve(self, state: BState) -> dict:
        t = time.monotonic()
        chunks = self.retriever.retrieve(state["query"])
        extra = ["GEN_COND_4.9"] if state.get("masked_in") and "GEN_COND_4.9" not in {c["clause_id"] for c in chunks} else []
        return {"chunks": chunks, "extra_clauses": extra, "timing": [("retrieve", time.monotonic() - t)]}

    def assess_risk_pre(self, state: BState) -> dict:
        if not self.escalator:
            return {}
        t, ctx = time.monotonic(), state["ctx"]
        self.escalator.use_cache, self.escalator.run_id = ctx.use_cache, ctx.run_id
        d = self.escalator.assess(state["query"], context=state.get("memory_ctx") or "", retrieved_ids=[c["clause_id"] for c in state["chunks"]])
        clauses = []
        if d["flag"]:
            for f in d["fired"]:
                clauses += CLAUSE_ID_RE.findall(f.get("clause") or "")
            clauses += d["signals"].get("candidate_exclusion_clauses") or [] if "R5" in d["rules_fired"] else []
        esc = {k: d[k] for k in ("flag", "trigger", "risk_level", "team", "rationale", "rules_fired", "handoff_summary")}
        esc["clauses"] = list(dict.fromkeys(c for c in clauses if c in self.corpus))
        retrieved = {c["clause_id"] for c in state["chunks"]}
        extra = [*state.get("extra_clauses", []), *[c for c in esc["clauses"] if c not in retrieved]]
        return {"risk_pre": d, "escalation": esc, "extra_clauses": list(dict.fromkeys(extra)),
                "usage": [{"stage": "risk", **d["usage"]}], "timing": [("risk", time.monotonic() - t)]}

    def draft(self, state: BState) -> dict:
        t = time.monotonic()
        system, user = load_prompt(self.flags["escalator"])
        clauses = format_chunks(state["chunks"])
        extra = [clause_block(c, self.corpus) for c in state.get("extra_clauses", []) if c in self.corpus]
        if extra:
            clauses += "\n\n" + "\n\n".join(extra)
        user = (user.replace("{policy_clauses}", clauses).replace("{customer_context}", state.get("memory_ctx") or "None")
                    .replace("{escalation}", escalation_text(state.get("escalation"))).replace("{customer_query}", state["query"]))
        res = llm.complete("sut", [{"role": "user", "content": user}], system=system, **self._llm_kw(state))
        text = res.text.strip()
        out = {"draft": text, "drafts": [text], "usage": [_usage("draft", res)], "timing": [("draft", time.monotonic() - t)]}
        if (state.get("risk_post") or {}).get("action") == "raised":
            out["redrafts"] = state.get("redrafts", 0) + 1
        return out

    def verify(self, state: BState) -> dict:
        draft = state["draft"]
        if not self.verifier:
            return {"answer": draft, "answer_plain": strip_tags(draft), "citations": tag_citations(draft)}
        t, ctx = time.monotonic(), state["ctx"]
        self.verifier.use_cache, self.verifier.run_id = ctx.use_cache, ctx.run_id
        ids = list(dict.fromkeys([c["clause_id"] for c in state["chunks"]] + state.get("extra_clauses", [])))
        context = state.get("memory_ctx") or ""
        esc = state.get("escalation") or {}
        if esc.get("flag"):   # the referral is a case fact the verifier should know, not a policy claim
            context += f"\nEscalation decision: this case is being referred to the {esc['team']}."
        v = self.verifier.verify(strip_tags(draft), state["query"], ids, context=context)
        trace = {"claims": v["claims"], "first_pass_claims": v["first_pass_claims"], "revisions": v["revisions"],
                 "repaired_draft": v["repaired_draft"], "removed_sentences": v["removed_sentences"],
                 "handler_review_flag": v["handler_review_flag"], "handler_review_reasons": v["handler_review_reasons"],
                 "draft_tag_citations": tag_citations(draft)}
        return {"answer": v["handler_view"], "answer_plain": v["verified_answer"],
                "citations": [{"clause_id": c["clause_id"], "sentence_index": c["sentence_index"]} for c in v["citations"]],
                "verification": trace, "usage": [{"stage": "verify", **v["usage"]}], "timing": [("verify", time.monotonic() - t)]}

    def assess_risk_post(self, state: BState) -> dict:
        if not self.escalator:
            return {}
        esc, prev = dict(state.get("escalation") or {}), state.get("risk_post") or {}
        if prev.get("action") == "raised":
            return {"risk_post": {**prev, "redrafted": True}}
        if esc.get("flag"):
            return {"risk_post": {"action": "confirmed", "trigger": esc["trigger"]}}
        actual_loss = bool((state.get("risk_pre") or {}).get("signals", {}).get("is_actual_loss"))
        if state.get("verification"):
            sents = {}
            for c in state["verification"]["claims"]:
                if c["type"] == "policy" and c["label"] == "supported":
                    sents.setdefault(c["sentence_index"], [c["text"], []])[1].extend(c["clause_ids"])
            pairs = [tuple(v) for v in sents.values()]
        else:
            pairs = [(s, CLAUSE_ID_RE.findall(" ".join(TAG_RE.findall(s)))) for s in re.split(r"(?<=[.!?])\s+|\n+", state["draft"])]
        clauses = decline_evidence(pairs)
        if not (actual_loss and clauses):
            return {"risk_post": {"action": "none", "is_actual_loss": actual_loss, "decline_clauses": clauses}}
        trigger, risk, team, _, name = RULES["R5"]
        esc = {"flag": True, "trigger": trigger, "risk_level": risk, "team": team, "rules_fired": ["R5"], "clauses": clauses,
               "rationale": f"Rule R5 ({name}; {', '.join(clauses)}) raised after verification: the verified draft says this term "
                            f"declines or limits payment, and a loss has actually happened.", "handoff_summary": None}
        retrieved = {c["clause_id"] for c in state["chunks"]}
        extra = list(dict.fromkeys([*state.get("extra_clauses", []), *[c for c in clauses if c not in retrieved]]))
        return {"escalation": esc, "extra_clauses": extra, "risk_post": {"action": "raised", "decline_clauses": clauses, "is_actual_loss": True}}

    def pii_guard_out(self, state: BState) -> dict:
        if not self.guard:
            return {"leaks": []}
        t = time.monotonic()
        answer, leaks = pii.guard_output(state["answer"])
        plain, _ = pii.guard_output(state["answer_plain"])
        return {"answer": answer, "answer_plain": plain, "leaks": leaks, "timing": [("pii", time.monotonic() - t)]}

    def update_memory(self, state: BState) -> dict:
        t, scen = time.monotonic(), state["scenario"]
        cust = scen["scenario_id"]
        if not self.guard:
            self.naive.write_interaction(cust, scen["customer_query"], state["answer_plain"])
            snap = self.naive.snapshot(cust)
            return {"memory_written": [snap[-1]], "store_snapshot": snap, "timing": [("memory", time.monotonic() - t)]}
        ext, res = extract_entities(state["query"], **self._llm_kw(state))
        injury = ext["injury_reported"] or "R1" in ((state.get("escalation") or {}).get("rules_fired") or [])
        ops = self.governed.write_turn(cust, ext["entities"], injury_reported=injury)
        return {"memory_written": ops, "store_snapshot": self.governed.snapshot(cust), "usage": [_usage("memory", res)],
                "timing": [("memory", time.monotonic() - t)]}

    def finalize(self, s: BState) -> dict:
        """The shared output record (brief 6.5). Fields that do not apply are null; masked items carry only their type."""
        scenario, ctx = s["scenario"], s["ctx"]
        rec = empty_record(self.name, scenario, ctx)
        rec["variant"] = dict(self.flags)
        rec["retrieval"] = [{k: c[k] for k in ("rank", "chunk_id", "clause_id", "score")} for c in s["chunks"]]
        rec["extra_clauses"] = s.get("extra_clauses", [])
        rec["answer"], rec["answer_plain"], rec["citations"] = s["answer"], s["answer_plain"], s["citations"]
        if self.escalator:
            esc = s["escalation"]
            rec["escalation"] = {**esc, "pre": {k: s["risk_pre"][k] for k in ("flag", "trigger", "rules_fired", "signals", "keyword_backstop_added")},
                                 "post": s.get("risk_post")}
        else:
            rec["escalation"] = {"flag": False, "trigger": None, "risk_level": None, "team": None,
                                 "rationale": f"variant {self.name} has no escalator", "rules_fired": []}
        rec["verification"] = s.get("verification")
        rec["drafts"] = s["drafts"]
        rec["memory"] = {"type": self.flags["memory"], "read": s.get("memory_read"), "written": s.get("memory_written"),
                         "store_snapshot_after": s.get("store_snapshot"),
                         "masked_items": (s.get("masked_in", []) + [{"type": l["type"], "stage": "output"} for l in s.get("leaks", [])]) if self.guard else None}
        timing = {}
        for stage, secs in s["timing"]:
            timing[stage] = timing.get(stage, 0) + secs
        rec["timing_ms"].update({k: int(v * 1000) for k, v in timing.items()})
        u = s["usage"]
        rec["usage"] = {"calls": sum(x["calls"] for x in u), "input_tokens": sum(x["input_tokens"] for x in u),
                        "output_tokens": sum(x["output_tokens"] for x in u), "cost_usd": round(sum(x["cost_usd"] for x in u), 6),
                        "by_stage": {st: round(sum(x["cost_usd"] for x in u if x["stage"] == st), 6) for st in dict.fromkeys(x["stage"] for x in u)}}
        rec["timing_ms"]["total"] = int((time.monotonic() - s["t0"]) * 1000)
        return {"record": rec}

    # ---------------------------------------------------------------- run
    def run(self, scenario: dict, ctx: RunContext) -> dict:
        s = self.graph.invoke({"scenario": scenario, "ctx": ctx, "drafts": [], "usage": [], "timing": [], "redrafts": 0,
                               "t0": time.monotonic()})
        return s["record"]
