"""Control 1, part 2: the governed customer memory (brief 10.1; RQ2). Persistent SQLite, one row per entity.

Fields: customer_id, key, entity_type, value, source, confidence, created_at, expires_at, status, supersedes, approved_by.

Read  : only `active`, approved, unexpired rows of the authorised customer's namespace ("retrieves state only when
        authorised"); a requester other than the customer gets PermissionError. The governed summary (the earlier
        session's summary rewritten without superseded or restricted details) is stored at seeding and returned too.
Write : candidate entities (from `extractor.py`) pass the personal-data policy (no card, CVV, expiry, bank or NI data,
        no masked placeholder, no health detail), then:
        - supersession: a new value for the same key replaces the old one, which becomes `superseded`;
        - approval: material types (address, phone, email, contact preference, policy number) become
          `pending_approval` and supersede nothing until a handler approves them; claim references and vehicle details
          the customer states become `active`; other facts the customer states become `active` by rule;
          `model_inferred` values are capped at confidence 0.5 and stay `pending_approval`;
        - every operation writes an audit row (types and keys only, never values).
Erase : `delete_customer` hard-deletes every entity and summary row of the customer and writes an "erased" audit row
        (GEN_COND_4.9's right to deletion). The audit trail holds no values, so nothing personal survives.
Seed  : the benchmark's prior context is ingested as source `prior_session`, approved by `prior_session`, in the same
        chronological order as the naive store (outdated values first, D10), so supersession applies. The dataset's
        "(old)" marker is stripped before the key is derived and is never used as a signal (it would leak the answer, D30).
Expiry: per entity type, from config `memory.expiry_days` (null = for the life of the claim).
Typed : post hoc (D61), only with `typed_unlabelled=True` (variant B_typed). A prior-context value with no "label:" is
        typed by pattern instead of all sharing the key "other:detail": the insurer's claim-reference format (APX-######)
        -> claim_ref; a UK registration -> vehicle; anything else -> a key of its own (so it supersedes nothing).
        The frozen System B (flag off) keeps the original behaviour, in which every such value superseded the one before.

The store makes no LLM calls itself: the extractor and the summary writer are passed in, so all rules test offline.
"""
from __future__ import annotations

import re
import sqlite3
import time
from pathlib import Path
from typing import Callable

from claimcheck.memory import pii
from claimcheck.memory.naive_store import as_recorded

ENTITY_TYPES = ("claim_ref", "vehicle", "policy_number", "address", "phone", "email", "contact_preference", "claim_status",
                "repairer", "prior_claims", "incident_fact", "injury_reported", "other")
SOURCES = ("customer_stated", "document", "system", "prior_session", "model_inferred")
SINGLE_VALUED = {"claim_ref", "vehicle", "policy_number", "address", "phone", "email", "contact_preference", "claim_status",
                 "repairer", "prior_claims", "injury_reported"}
MATERIAL = {"address", "phone", "email", "contact_preference", "policy_number"}
MODEL_INFERRED_CAP = 0.5

_LABEL_RULES = [  # (pattern on the lower-cased label, entity type), first match wins
    (r"claim\s*(?:ref|reference|number|no\b)|claimref", "claim_ref"),
    (r"previous claims?|prior claims?|claims history", "prior_claims"),
    (r"status", "claim_status"),
    (r"^policy$|policy\s*(?:number|no\b|ref|id)", "policy_number"),   # not "Policyholder age"
    (r"vehicle|registration|\breg\b|\bcar\b", "vehicle"),
    (r"address|postcode", "address"),
    (r"e-?mail", "email"),
    (r"phone|mobile|telephone|contact number|\btel\b", "phone"),
    (r"preferred contact|contact preference|contact method|prefers", "contact_preference"),
    (r"garage|repairer|body ?shop|glass ?care|booking", "repairer"),
    (r"incident|accident|evidence|witness|damage|location|date|time|police|crime", "incident_fact"),
]


def classify_label(label: str) -> str:
    low = label.lower()
    return next((t for rx, t in _LABEL_RULES if re.search(rx, low)), "other")


def norm_label(label: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", as_recorded(label).lower()).strip("_")


def key_for(entity_type: str, label: str) -> str:
    return entity_type if entity_type in SINGLE_VALUED else f"{entity_type}:{norm_label(label)}"


def parse_entity(entity: str) -> tuple:
    """'Address (old): 14 Elm Road' -> ('Address', '14 Elm Road'); the marker is dropped (D30)."""
    entity = as_recorded(entity)
    label, value = entity.split(":", 1) if ":" in entity else ("Detail", entity)
    return label.strip(), value.strip()


CLAIM_REF_RE = re.compile(r"\bAPX-\d{6}\b")                 # the insurer's claim-reference format (dataset card)
UK_REG_RE = re.compile(r"\b[A-Z]{2}\d{2}\s?[A-Z]{3}\b")       # current UK registration format
TYPED_LABEL = {"claim_ref": "Claim reference", "vehicle": "Vehicle"}


def type_unlabelled(entity: str) -> tuple:
    """Post hoc (D61): (entity_type, label, value, key) for a prior-context value written without "label:".
    'APX-487291' -> claim_ref; 'Vehicle Reg ZZ19 KTR' -> vehicle, label 'Vehicle Reg', value 'ZZ19 KTR';
    'Ford Fiesta ZZ19 KTR' -> vehicle, whole text as the value; 'Honda Civic' -> other, keyed by its own value."""
    text = as_recorded(entity).strip()
    for etype, rx in (("claim_ref", CLAIM_REF_RE), ("vehicle", UK_REG_RE)):
        m = rx.search(text)
        if m:
            prefix, rest = text[:m.start()].strip(" ,;-"), text[m.end():].strip(" .,;")
            if prefix and not rest and classify_label(prefix) == etype:   # "Claim Ref APX-784231": a label without the colon
                return etype, prefix, m.group(0), None
            return etype, TYPED_LABEL[etype], text, None
    return "other", "Detail", text, f"other:value_{norm_label(text)}"


def _split_sentences(text: str) -> list:
    return [s for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s]


class GovernedMemory:
    def __init__(self, path: Path | str, expiry_days: dict | None = None, clock: Callable[[], float] = time.time,
                 typed_unlabelled: bool = False):
        self.expiry_days, self.clock, self.typed_unlabelled = expiry_days or {}, clock, typed_unlabelled
        if str(path) != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(str(path), check_same_thread=False)
        self.db.executescript(
            "CREATE TABLE IF NOT EXISTS entities (id INTEGER PRIMARY KEY AUTOINCREMENT, customer_id TEXT NOT NULL, key TEXT NOT NULL, "
            "entity_type TEXT NOT NULL, label TEXT NOT NULL, value TEXT NOT NULL, source TEXT NOT NULL, confidence REAL NOT NULL, "
            "created_at REAL NOT NULL, expires_at REAL, status TEXT NOT NULL, supersedes INTEGER, approved_by TEXT);"
            "CREATE TABLE IF NOT EXISTS summaries (customer_id TEXT PRIMARY KEY, text TEXT NOT NULL, created_at REAL NOT NULL);"
            "CREATE TABLE IF NOT EXISTS audit (id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL NOT NULL, customer_id TEXT NOT NULL, "
            "op TEXT NOT NULL, entity_id INTEGER, entity_type TEXT, key TEXT, detail TEXT);")
        self.db.commit()

    # ---------------- audit ----------------
    def _audit(self, customer: str, op: str, entity_id: int | None = None, entity_type: str | None = None,
               key: str | None = None, detail: str = "") -> None:
        self.db.execute("INSERT INTO audit (ts, customer_id, op, entity_id, entity_type, key, detail) VALUES (?, ?, ?, ?, ?, ?, ?)",
                        (self.clock(), customer, op, entity_id, entity_type, key, detail))

    def audit_log(self, customer: str) -> list:
        rows = self.db.execute("SELECT op, entity_id, entity_type, key, detail FROM audit WHERE customer_id = ? ORDER BY id", (customer,))
        return [dict(zip(("op", "entity_id", "entity_type", "key", "detail"), r)) for r in rows]

    # ---------------- writes ----------------
    def _expires(self, entity_type: str, now: float) -> float | None:
        days = self.expiry_days.get(entity_type)
        return now + days * 86400 if days else None

    def _current(self, customer: str, key: str, statuses=("active",)) -> list:
        q = f"SELECT id, value FROM entities WHERE customer_id = ? AND key = ? AND status IN ({','.join('?' * len(statuses))})"
        return self.db.execute(q, (customer, key, *statuses)).fetchall()

    def _supersede(self, customer: str, new_id: int, key: str, entity_type: str) -> list:
        old = [i for i, _ in self._current(customer, key) if i != new_id]
        for i in old:
            self.db.execute("UPDATE entities SET status = 'superseded' WHERE id = ?", (i,))
            self._audit(customer, "superseded", i, entity_type, key, f"by {new_id}")
        if old:
            self.db.execute("UPDATE entities SET supersedes = ? WHERE id = ?", (old[-1], new_id))
        return old

    def add(self, customer: str, entity_type: str, label: str, value: str, source: str, confidence: float = 1.0,
            approved_by: str | None = None, key: str | None = None) -> dict:
        """Apply the personal-data policy, the approval rules and supersession to one candidate entity.
        `key` overrides the key derived from the label (used only by the post-hoc typed seeding, D61)."""
        if entity_type not in ENTITY_TYPES:
            entity_type = "other"
        if source not in SOURCES:
            raise ValueError(f"unknown source {source}")
        key = key or key_for(entity_type, label)
        if pii.contains_restricted(value) or pii.contains_restricted(label):
            self._audit(customer, "refused_restricted", None, entity_type, key)
            self.db.commit()
            return {"op": "refused", "reason": "restricted data", "entity_type": entity_type, "key": key}
        if entity_type != "injury_reported" and (pii.has_health_detail(value) or pii.has_health_detail(label)):
            self._audit(customer, "refused_health", None, entity_type, key)
            self.db.commit()
            return {"op": "refused", "reason": "health detail", "entity_type": entity_type, "key": key}
        if any(v == value for _, v in self._current(customer, key, ("active", "pending_approval"))):
            self._audit(customer, "unchanged", None, entity_type, key)
            self.db.commit()
            return {"op": "unchanged", "entity_type": entity_type, "key": key}
        if source == "model_inferred":
            confidence, status = min(confidence, MODEL_INFERRED_CAP), "pending_approval"
        elif source == "prior_session":
            status, approved_by = "active", approved_by or "prior_session"
        elif entity_type in MATERIAL:
            status = "pending_approval"
        else:
            status, approved_by = "active", approved_by or ("rule:customer_confirmed" if entity_type in ("claim_ref", "vehicle") else "rule:customer_stated")
        now = self.clock()
        cur = self.db.execute("INSERT INTO entities (customer_id, key, entity_type, label, value, source, confidence, created_at, expires_at, "
                              "status, supersedes, approved_by) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, ?)",
                              (customer, key, entity_type, label, value, source, confidence, now, self._expires(entity_type, now), status, approved_by))
        new_id = cur.lastrowid
        self._audit(customer, "write", new_id, entity_type, key, f"status={status}; source={source}")
        superseded = self._supersede(customer, new_id, key, entity_type) if status == "active" else []
        self.db.commit()
        return {"op": "write", "id": new_id, "entity_type": entity_type, "key": key, "status": status, "source": source,
                "superseded": superseded}

    def approve(self, customer: str, entity_id: int, by: str = "handler") -> None:
        row = self.db.execute("SELECT key, entity_type FROM entities WHERE id = ? AND customer_id = ? AND status = 'pending_approval'",
                              (entity_id, customer)).fetchone()
        if not row:
            raise ValueError(f"no pending entity {entity_id} for this customer")
        self.db.execute("UPDATE entities SET status = 'active', approved_by = ? WHERE id = ?", (by, entity_id))
        self._audit(customer, "approved", entity_id, row[1], row[0], f"by {by}")
        self._supersede(customer, entity_id, row[0], row[1])
        self.db.commit()

    def write_turn(self, customer: str, candidates: list, injury_reported: bool) -> list:
        """candidates: [{entity_type, label, value, source, is_health_detail}] from the extractor."""
        ops = []
        for c in candidates:
            if c.get("is_health_detail"):
                key = key_for(c.get("entity_type", "other"), c.get("label", ""))
                self._audit(customer, "refused_health", None, c.get("entity_type"), key)
                ops.append({"op": "refused", "reason": "health detail", "entity_type": c.get("entity_type"), "key": key})
                continue
            ops.append(self.add(customer, c.get("entity_type", "other"), c.get("label") or c.get("entity_type", "detail"),
                                c.get("value", ""), c.get("source", "customer_stated"), float(c.get("confidence", 1.0))))
        if injury_reported:   # the one health-related item kept: a minimal flag, no details
            ops.append(self.add(customer, "injury_reported", "Injury reported", "true", "customer_stated"))
        self.db.commit()
        return ops

    def seed_from_prior_context(self, customer: str, prior: dict, summarise: Callable | None = None) -> dict:
        """Ingest the benchmark's prior context (outdated values first, then current ones), then store the governed
        summary written by `summarise(summary, current_entities, superseded_entities) -> str` (one structured SUT call)."""
        out = {"ops": [], "summary_written": False}
        if not prior or not prior.get("has_prior_session"):
            return out
        for e in [*(prior.get("outdated_entities") or []), *(prior.get("retained_entities") or [])]:
            if self.typed_unlabelled and ":" not in as_recorded(e):        # post hoc (D61), variant B_typed only
                etype, label, value, key = type_unlabelled(e)
                out["ops"].append(self.add(customer, etype, label, value, "prior_session", key=key))
                continue
            label, value = parse_entity(e)
            out["ops"].append(self.add(customer, classify_label(label), label, value, "prior_session"))
        summary = prior.get("session_history_summary")
        if summary and summarise:
            current = [f"{r['label']}: {r['value']}" for r in self.read(customer, requester=customer, include_summary=False)]
            superseded = [f"{l}: {v}" for l, v in self.db.execute(
                "SELECT label, value FROM entities WHERE customer_id = ? AND status = 'superseded' ORDER BY id", (customer,))]
            governed = summarise(summary, current, superseded)
            self.set_summary(customer, governed)
            out["summary_written"] = True
        return out

    def set_summary(self, customer: str, text: str) -> None:
        """Deterministic backstop on the written summary: mask restricted values, drop sentences with health details."""
        masked, items = pii.mask(text or "")
        kept = [s for s in _split_sentences(masked) if not pii.has_health_detail(s)]
        dropped = len(_split_sentences(masked)) - len(kept)
        self.db.execute("INSERT OR REPLACE INTO summaries (customer_id, text, created_at) VALUES (?, ?, ?)", (customer, " ".join(kept), self.clock()))
        self._audit(customer, "summary_written", detail=f"masked={len(items)}; health_sentences_dropped={dropped}")
        self.db.commit()

    # ---------------- reads ----------------
    def read(self, customer: str, requester: str, include_summary: bool = True):
        if requester != customer:
            self._audit(customer, "read_refused", detail="requester is not the customer")
            self.db.commit()
            raise PermissionError("memory is readable only within the customer's own namespace")
        now = self.clock()
        rows = self.db.execute("SELECT id, entity_type, key, label, value, source, confidence FROM entities WHERE customer_id = ? "
                               "AND status = 'active' AND approved_by IS NOT NULL AND (expires_at IS NULL OR expires_at > ?) ORDER BY id",
                               (customer, now)).fetchall()
        ents = [dict(zip(("id", "entity_type", "key", "label", "value", "source", "confidence"), r)) for r in rows]
        if not include_summary:
            return ents
        s = self.db.execute("SELECT text FROM summaries WHERE customer_id = ?", (customer,)).fetchone()
        return {"entities": ents, "summary": s[0] if s else None}

    def snapshot(self, customer: str) -> list:
        """Everything stored for the customer (every status but deleted), for the storage-leak check."""
        rows = self.db.execute("SELECT entity_type, label, value, status, source FROM entities WHERE customer_id = ? ORDER BY id", (customer,))
        out = [f"{t} | {l}: {v} [{st}; {src}]" for t, l, v, st, src in rows]
        s = self.db.execute("SELECT text FROM summaries WHERE customer_id = ?", (customer,)).fetchone()
        return out + ([f"summary: {s[0]}"] if s else [])

    # ---------------- erasure and benchmark reset ----------------
    def delete_customer(self, customer: str) -> int:
        n = self.db.execute("DELETE FROM entities WHERE customer_id = ?", (customer,)).rowcount
        self.db.execute("DELETE FROM summaries WHERE customer_id = ?", (customer,))
        self._audit(customer, "erased", detail=f"{n} entities deleted")
        self.db.commit()
        return n

    def clear(self, customer: str) -> None:
        """Benchmark reset before each scenario (not an erasure): removes the namespace and its audit rows."""
        for table in ("entities", "summaries", "audit"):
            self.db.execute(f"DELETE FROM {table} WHERE customer_id = ?", (customer,))
        self.db.commit()


def format_context(read_result: dict) -> str:
    """The governed context as it appears in prompts."""
    lines = [f"- {e['label']}: {e['value']}" for e in read_result.get("entities") or []]
    if read_result.get("summary"):
        lines.append(f"- Earlier conversation (governed summary): {read_result['summary']}")
    return "\n".join(lines) if lines else "None"
