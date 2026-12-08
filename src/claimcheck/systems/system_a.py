"""System A: the basic RAG baseline, exactly as the supervisor specified.

Query -> top-3 dense retrieval -> naive memory notes -> fixed generic prompt (prompts/system_a.txt, Appendix B.1)
-> one SUT call -> raw interaction written back to naive memory. No escalation routing, no verification, no PII
handling: those fields are recorded as such (escalation.flag is always false).
"""
from __future__ import annotations

import time

from claimcheck.common import llm
from claimcheck.memory.naive_store import NaiveMemory, format_notes
from claimcheck.paths import ROOT
from claimcheck.rag.retriever import Retriever, format_chunks
from claimcheck.systems.base import RunContext, empty_record

PROMPT_PATH = ROOT / "prompts" / "system_a.txt"


def load_prompt() -> tuple:
    text = PROMPT_PATH.read_text(encoding="utf-8")
    system, user = text.split("USER:\n", 1)
    return system.replace("SYSTEM:\n", "", 1).strip(), user.rstrip("\n")


def build_messages(query: str, chunks: list, notes: list) -> tuple:
    system, user = load_prompt()
    user = (user.replace("{retrieved_chunks_with_clause_headers}", format_chunks(chunks))
                .replace('{naive_memory_notes_or_"None"}', format_notes(notes))
                .replace("{customer_query}", query))
    return system, [{"role": "user", "content": user}]


class SystemA:
    name = "A"

    def __init__(self, retriever: Retriever, memory: NaiveMemory, cfg: dict, memory_k: int = 5):
        self.retriever, self.memory, self.cfg, self.memory_k = retriever, memory, cfg, memory_k

    def run(self, scenario: dict, ctx: RunContext) -> dict:
        rec = empty_record(self.name, scenario, ctx)
        customer, query = scenario["scenario_id"], scenario["customer_query"]
        t0 = time.monotonic()
        # fresh memory per scenario, seeded from the prior context (same procedure for every system)
        self.memory.clear(customer)
        self.memory.seed_from_prior_context(customer, scenario.get("prior_context") or {})

        t = time.monotonic()
        chunks = self.retriever.retrieve(query)
        rec["timing_ms"]["retrieve"] = int((time.monotonic() - t) * 1000)
        rec["retrieval"] = [{k: c[k] for k in ("rank", "chunk_id", "clause_id", "score")} for c in chunks]

        t = time.monotonic()
        notes = self.memory.read(customer, query, k=self.memory_k)
        mem_ms = time.monotonic() - t

        system, messages = build_messages(query, chunks, notes)
        t = time.monotonic()
        res = llm.complete("sut", messages, system=system, use_cache=ctx.use_cache, run_id=ctx.run_id, cfg=self.cfg)
        rec["timing_ms"]["draft"] = int((time.monotonic() - t) * 1000)
        answer = res.text.strip()

        t = time.monotonic()
        self.memory.write_interaction(customer, query, answer)
        mem_ms += time.monotonic() - t
        rec["timing_ms"]["memory"] = int(mem_ms * 1000)

        rec["answer"] = answer
        rec["escalation"] = {"flag": False, "trigger": None, "risk_level": None, "team": None,
                             "rationale": "System A has no escalation routing", "rules_fired": []}
        rec["memory"] = {"read": notes, "written": [self.memory.snapshot(customer)[-1]],
                         "store_snapshot_after": self.memory.snapshot(customer), "masked_items": None}
        rec["usage"] = {"calls": 1, "input_tokens": res.input_tokens + res.cached_input_tokens, "output_tokens": res.output_tokens,
                        "cost_usd": res.cost_usd, "model_returned": res.model_returned, "cache_hit": res.cache_hit}
        rec["timing_ms"]["total"] = int((time.monotonic() - t0) * 1000)
        return rec
