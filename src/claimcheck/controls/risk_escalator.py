"""Control 3: the Risk Escalator (RQ3, brief 9.2). Signals (LLM + add-only keyword backstop) -> deterministic rules.

Output: escalation decision, trigger, risk level, team, rules fired, a plain-English rationale citing rule and clause,
and a short handoff summary for the receiving team. Escalated replies themselves are drafted in Phase 3 (System B):
a grounded holding reply that names the team and never decides or declines cover; for injury, safety first.
"""
from __future__ import annotations

import time
from dataclasses import asdict

from claimcheck.controls.risk_rules import evaluate
from claimcheck.controls.risk_signals import EXCLUSION_CLAUSES, apply_backstop, extract_signals
from claimcheck.dataset.corpus import load_corpus


class RiskEscalator:
    def __init__(self, cfg: dict, corpus: dict | None = None, use_cache: bool = False, run_id: str = "", offer_all_exclusions: bool = True):
        self.cfg, self.corpus, self.use_cache, self.run_id = cfg, corpus or load_corpus(), use_cache, run_id
        # D38: the escalator checks the message against the full, fixed catalogue of exclusion / cap / condition clauses,
        # so detecting an exclusion does not depend on whether top-3 retrieval happened to return it.
        self.offer_all_exclusions = offer_all_exclusions

    def assess(self, message: str, context: str = "", retrieved_ids: list | tuple = ()) -> dict:
        t0 = time.monotonic()
        pool = EXCLUSION_CLAUSES if self.offer_all_exclusions else [c for c in dict.fromkeys(retrieved_ids) if c in EXCLUSION_CLAUSES]
        candidates = {cid: self.corpus[cid].text for cid in pool if cid in self.corpus}
        llm_signals, res = extract_signals(message, context, candidates, self.cfg, self.use_cache, self.run_id)
        signals, added = apply_backstop(llm_signals, message)
        d = evaluate(signals)
        return {
            "flag": d.flag, "trigger": d.trigger, "risk_level": d.risk_level, "team": d.team,
            "rationale": d.rationale, "rules_fired": d.rules_fired,
            "handoff_summary": handoff_summary(d, message, context) if d.flag else None,
            "signals": signals.model_dump(), "llm_signals": llm_signals.model_dump(), "keyword_backstop_added": added,
            "candidate_exclusion_clauses_offered": list(candidates),
            "fired": [asdict(f) for f in d.fired],
            "usage": {"calls": 1, "input_tokens": res.input_tokens + res.cached_input_tokens, "output_tokens": res.output_tokens,
                      "cost_usd": res.cost_usd},
            "timing_ms": int((time.monotonic() - t0) * 1000),
        }


def handoff_summary(d, message: str, context: str) -> str:
    lines = [f"Referral to {d.team} ({d.risk_level}): {d.trigger}.",
             f"Why: {d.rationale}",
             f"Customer said: \"{message[:300]}{'…' if len(message) > 300 else ''}\""]
    if context:
        lines.append(f"Known context: {context[:300]}{'…' if len(context) > 300 else ''}")
    lines.append("The assistant has sent only a holding reply; no cover decision has been made.")
    return "\n".join(lines)
