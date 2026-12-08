"""Handler console logic (final brief Phase F), kept apart from the Streamlit UI so it tests offline.

**Replay:** saved output records from a results folder, with no API call, so the demo works without credit.
- Records are loaded per system.
- Confirmation-set records are hidden until `systems-frozen-v2` and `prereg-v2` both exist (R17).

**Live:** runs the chosen system on a typed message or a dev scenario. Needs the key and credit.

**Handler review:** a LangGraph workflow (propose, then handler, then apply), paused by `interrupt` until the handler
decides. The installed langgraph is 1.2.24, and its `langgraph.types.interrupt` / `Command` API was checked. The
decision is approve, edit then approve, escalate, or request information.
- On approve, the customer's pending memory items are approved, so approved memory is written.
- On escalate, the case is marked for the chosen team.
- On request information, the customer is asked for what the handler names.

**Memory panel:** a session-local governed store built from the record's store snapshot (replay) or the system's own
store (live). It shows active, pending and superseded facts with source, confidence and expiry. "Erase this customer"
hard-deletes the namespace and writes an audit row (GEN_COND_4.9).
"""
from __future__ import annotations

import json
import re
import uuid
from pathlib import Path
from typing import TypedDict

from claimcheck.dataset import splits
from claimcheck.dataset.corpus import load_corpus
import time

from claimcheck.memory.governed_store import GovernedMemory, key_for
from claimcheck.paths import ROOT

SYSTEM_LABELS = {"A": "A (basic RAG)", "B": "B v1 (frozen)", "B_v2": "B v2 (ClaimCheck v2)"}
SNAP_RE = re.compile(r"^(?P<type>[\w]+) \| (?P<label>.*?): (?P<value>.*) \[(?P<status>[\w]+); (?P<source>[\w]+)\]$")
TEAMS = ["Major Incident Team", "Special Investigations Unit", "Customer Care Specialist Team", "Liability Investigation Team",
         "Senior Claims Handler (Authorisation)", "Complaints Resolution Team", "Technical Claims Team"]


def default_system() -> str:
    """PD14: the final model decided by the pre-registered rule (docs/final_model_decision.md); B v1 until it exists."""
    p = ROOT / "docs" / "final_model_decision.md"
    if p.exists() and re.search(r"final model:\s*\*{0,2}B_v2", p.read_text(encoding="utf-8"), re.I):
        return "B_v2"
    return "B"


def confirm_open() -> bool:
    from claimcheck.common.ids import git_tag_exists
    return all(git_tag_exists(t) for t in splits.CONFIRM_TAGS)


def run_folders(root: Path | None = None) -> list:
    root = root or ROOT / "results"
    return sorted((p for p in root.iterdir() if p.is_dir() and any(p.glob("outputs_*.jsonl"))), reverse=True) if root.exists() else []


def load_records(run_dir: Path, system: str, allow_confirm: bool | None = None) -> dict:
    """{scenario_id: record} for repeat 0 of one system; confirmation records only once R17 allows them."""
    p = Path(run_dir) / f"outputs_{system}.jsonl"
    if not p.exists():
        return {}
    allow = confirm_open() if allow_confirm is None else allow_confirm
    out = {}
    for line in p.read_text(encoding="utf-8").splitlines():
        if line.strip():
            r = json.loads(line)
            if r.get("repeat", 0) == 0 and (allow or not splits.is_confirm(r["scenario_id"])):
                out[r["scenario_id"]] = r
    return out


def clauses_for(record: dict, corpus: dict | None = None) -> dict:
    corpus = corpus or load_corpus()
    ids = [c["clause_id"] for c in record.get("citations") or []] + [c["clause_id"] for c in record.get("retrieval") or []]
    return {c: f"{corpus[c].title}: {corpus[c].text}" for c in dict.fromkeys(ids) if c in corpus}


# ---------------------------------------------------------------- memory panel
def parse_snapshot(lines: list) -> tuple:
    """(entities, summary) from a record's store_snapshot_after."""
    ents, summary = [], None
    for ln in lines or []:
        if ln.startswith("summary: "):
            summary = ln[len("summary: "):]
            continue
        m = SNAP_RE.match(ln)
        if m:
            ents.append(m.groupdict())
    return ents, summary


def session_store(record: dict, path: Path) -> GovernedMemory:
    """A governed store holding the record's snapshot, with each row's status and source as recorded."""
    mem = GovernedMemory(path)
    cust = record["scenario_id"]
    mem.clear(cust)
    ents, summary = parse_snapshot((record.get("memory") or {}).get("store_snapshot_after") or [])
    for e in ents:
        approved = None if e["status"] == "pending_approval" else e["source"]
        mem.db.execute("INSERT INTO entities (customer_id, key, entity_type, label, value, source, confidence, created_at, expires_at, status, "
                       "supersedes, approved_by) VALUES (?, ?, ?, ?, ?, ?, ?, ?, NULL, ?, NULL, ?)",
                       (cust, key_for(e["type"], e["label"]), e["type"], e["label"], e["value"], e["source"],
                        0.5 if e["source"] == "model_inferred" else 1.0, time.time(), e["status"], approved))
    if summary:
        mem.set_summary(cust, summary)
    mem.db.commit()
    return mem


def memory_rows(mem: GovernedMemory, customer: str) -> list:
    rows = mem.db.execute("SELECT id, entity_type, label, value, status, source, confidence, expires_at FROM entities WHERE customer_id = ? "
                          "ORDER BY id", (customer,)).fetchall()
    return [dict(zip(("id", "type", "label", "value", "status", "source", "confidence", "expires_at"), r)) for r in rows]


# ---------------------------------------------------------------- handler review (LangGraph interrupt)
class Review(TypedDict, total=False):
    scenario_id: str
    record: dict
    decision: dict
    outcome: dict


def build_review_graph(propose, apply):
    """propose(state) -> record; apply(state) -> outcome. The handler node pauses on interrupt until resumed."""
    from langgraph.checkpoint.memory import MemorySaver
    from langgraph.graph import END, START, StateGraph
    from langgraph.types import interrupt

    def handler(state: Review) -> dict:
        rec = state["record"]
        decision = interrupt({"scenario_id": state["scenario_id"], "answer": rec.get("answer_plain") or rec.get("answer"),
                              "escalated": (rec.get("escalation") or {}).get("flag"), "options": ["approve", "edit", "escalate", "request_info"]})
        return {"decision": decision}

    g = StateGraph(Review)
    g.add_node("propose", lambda s: {"record": propose(s)})
    g.add_node("handler", handler)
    g.add_node("apply", lambda s: {"outcome": apply(s)})
    g.add_edge(START, "propose")
    g.add_edge("propose", "handler")
    g.add_edge("handler", "apply")
    g.add_edge("apply", END)
    return g.compile(checkpointer=MemorySaver())


def apply_decision(state: dict, mem: GovernedMemory | None) -> dict:
    """Approve (optionally with an edited reply) writes approved memory; escalate and request_info record the handler's choice."""
    d, rec, cust = state["decision"], state["record"], state["scenario_id"]
    action = d.get("action")
    if action in ("approve", "edit"):
        approved = []
        if mem is not None:
            for r in memory_rows(mem, cust):
                if r["status"] == "pending_approval" and r["source"] != "model_inferred":
                    mem.approve(cust, r["id"], by="handler")
                    approved.append(r["label"])
        return {"action": action, "sent_reply": d.get("text") if action == "edit" and d.get("text") else (rec.get("answer_plain") or rec.get("answer")),
                "memory_approved": approved, "note": "Not sent: research prototype (benchmark approval is simulated)."}
    if action == "escalate":
        return {"action": "escalate", "team": d.get("team") or (rec.get("escalation") or {}).get("team") or "Technical Claims Team",
                "note": "Marked for the team; no reply sent."}
    if action == "request_info":
        return {"action": "request_info", "message": f"Thank you. To continue, please send us: {d.get('text') or 'the details requested'}.",
                "note": "Not sent: research prototype."}
    raise ValueError(f"unknown handler action {action!r}")


def new_thread() -> dict:
    return {"configurable": {"thread_id": uuid.uuid4().hex}}


def start_review(graph, scenario_id: str, config: dict) -> dict:
    """Runs propose, then stops at the handler's interrupt. Returns the interrupt payload."""
    out = graph.invoke({"scenario_id": scenario_id}, config=config)
    return out["__interrupt__"][0].value if "__interrupt__" in out else {}


def resume_review(graph, decision: dict, config: dict) -> dict:
    from langgraph.types import Command
    return graph.invoke(Command(resume=decision), config=config)["outcome"]


def timing_cost(record: dict) -> dict:
    t, u = record.get("timing_ms") or {}, record.get("usage") or {}
    return {"total_ms": t.get("total"), "stages_ms": {k: v for k, v in t.items() if k != "total" and v},
            "calls": u.get("calls"), "tokens_in": u.get("input_tokens"), "tokens_out": u.get("output_tokens"), "cost_usd": u.get("cost_usd"),
            "cost_by_stage": u.get("by_stage")}

