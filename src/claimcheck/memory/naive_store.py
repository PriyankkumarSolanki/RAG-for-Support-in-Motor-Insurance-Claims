"""System A's ungoverned memory (decision D8): the typical practitioner design.

An append-only list of raw text notes per customer namespace in SQLite. No filtering, no masking, no expiry,
no source, confidence or approval, and nothing is ever superseded: the same behaviour as storing every raw
interaction (cf. the reference repository's add_interaction; docs/methodology/reference_repo_comparison.md).

Benchmark seeding from `prior_context`, in chronological order (brief 1.4):
  1. one note per outdated entity (D10), written as it was recorded while still current;
  2. the session summary as one note;
  3. one note per retained entity.
"""
from __future__ import annotations

import json
import re
import sqlite3
import time
from pathlib import Path

import numpy as np

from claimcheck.common.embeddings import Embedder

_OUTDATED_MARK = re.compile(r"\s*\((?:old|previous|outdated|superseded|former)\)", re.I)


def as_recorded(entity: str) -> str:
    """'Address (old): 42 Industrial Way' -> 'Address: 42 Industrial Way'. A naive store recorded the fact while it was
    current, so it carries no 'old' marker; the dataset's marker exists only for scoring."""
    return _OUTDATED_MARK.sub("", entity)


class NaiveMemory:
    def __init__(self, path: Path | str, embedder: Embedder):
        self.embedder = embedder
        if str(path) != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(str(path), check_same_thread=False)
        self.db.execute("CREATE TABLE IF NOT EXISTS notes (id INTEGER PRIMARY KEY AUTOINCREMENT, customer TEXT NOT NULL, "
                        "text TEXT NOT NULL, created REAL NOT NULL, kind TEXT NOT NULL)")
        self.db.commit()

    # ---- writes (append-only) ----
    def add_note(self, customer: str, text: str, kind: str = "note") -> None:
        if text and text.strip():
            self.db.execute("INSERT INTO notes (customer, text, created, kind) VALUES (?, ?, ?, ?)", (customer, text.strip(), time.time(), kind))
            self.db.commit()

    def write_interaction(self, customer: str, user_text: str, assistant_text: str) -> None:
        """Stores the raw exchange exactly as typed, including anything sensitive the customer wrote."""
        self.add_note(customer, f"Customer said: {user_text.strip()}\nAssistant replied: {assistant_text.strip()}", kind="interaction")

    def seed_from_prior_context(self, customer: str, prior: dict) -> None:
        if not prior or not prior.get("has_prior_session"):
            return
        for e in prior.get("outdated_entities") or []:
            self.add_note(customer, f"Customer detail: {as_recorded(e)}", kind="entity")
        if prior.get("session_history_summary"):
            self.add_note(customer, f"Previous conversation: {prior['session_history_summary']}", kind="summary")
        for e in prior.get("retained_entities") or []:
            self.add_note(customer, f"Customer detail: {e}", kind="entity")

    def clear(self, customer: str) -> None:
        self.db.execute("DELETE FROM notes WHERE customer = ?", (customer,))
        self.db.commit()

    # ---- reads ----
    def snapshot(self, customer: str) -> list:
        rows = self.db.execute("SELECT text FROM notes WHERE customer = ? ORDER BY id", (customer,)).fetchall()
        return [r[0] for r in rows]

    def read(self, customer: str, query: str | None, k: int = 5) -> list:
        """Top-k notes by embedding similarity to the query; most recent first when there is no query.
        No relevance threshold: like typical practice, something is always returned if anything is stored."""
        rows = self.db.execute("SELECT id, text FROM notes WHERE customer = ? ORDER BY id", (customer,)).fetchall()
        if not rows:
            return []
        if not query:
            return [t for _, t in rows[::-1][:k]]
        texts = [t for _, t in rows]
        m = np.array(self.embedder.embed_documents(texts), dtype=float)
        q = np.array(self.embedder.embed_query(query), dtype=float)
        sims = (m @ q) / (np.linalg.norm(m, axis=1) * (np.linalg.norm(q) or 1.0) + 1e-12)
        order = np.argsort(-sims, kind="stable")[:k]
        return [texts[i] for i in order]


def format_notes(notes: list) -> str:
    return "\n".join(f"- {n}" for n in notes) if notes else "None"


if __name__ == "__main__":
    mem = NaiveMemory(":memory:", Embedder(provider="fake", model="fake"))
    mem.seed_from_prior_context("c1", {"has_prior_session": True, "session_history_summary": "Claim APX-1 opened.",
                                       "retained_entities": ["ClaimRef: APX-1"], "outdated_entities": ["Address (old): 1 Old St"]})
    print(json.dumps(mem.snapshot("c1"), indent=1))
