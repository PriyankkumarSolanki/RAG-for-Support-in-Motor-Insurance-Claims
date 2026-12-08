"""The shared output record (brief 6.5): one JSON line per scenario per system.
Fields that do not apply to a system are null, never missing. Masked items record only their type."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class RunContext:
    run_id: str
    dataset_sha256: str
    config_hash: str
    git_commit: str
    sut_model: str
    use_cache: bool = False


def empty_record(system: str, scenario: dict, ctx: RunContext) -> dict:
    return {
        "run_id": ctx.run_id, "system": system, "scenario_id": scenario["scenario_id"], "repeat": 0,
        "dataset_sha256": ctx.dataset_sha256, "config_hash": ctx.config_hash, "git_commit": ctx.git_commit, "sut_model": ctx.sut_model,
        "input": {"customer_query": scenario["customer_query"], "prior_context_given": scenario.get("prior_context")},
        "retrieval": None, "answer": None, "citations": None, "escalation": None, "verification": None, "memory": None,
        "timing_ms": {"total": None, "retrieve": None, "risk": None, "draft": None, "verify": None, "memory": None},
        "usage": {"calls": 0, "input_tokens": 0, "output_tokens": 0, "cost_usd": 0.0},
        "error": None,
    }


REQUIRED_KEYS = set(empty_record("X", {"scenario_id": "s", "customer_query": "q"}, RunContext("r", "d", "c", "g", "m")))
