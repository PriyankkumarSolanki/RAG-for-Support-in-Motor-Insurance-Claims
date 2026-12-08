"""ClaimCheck v2 memory (final brief E3, changes C1 and C2). New module; the frozen governed store is unchanged.

**C1, typed memory.** A prior-context value written without "label:" is typed by pattern:
- the policy-number format APX-POL-######: policy_number;
- the claim-reference format APX-######: claim_ref;
- a UK-style registration (two letters, two digits, three letters; the fictional ZZ prefix included): vehicle;
- a UK-style postcode: address;
- a known vehicle make: vehicle;
- a money amount: an incident fact labelled "Amount";
- a date or weekday: an incident fact labelled "Date";
- otherwise: a key of its own, so it never overwrites another value.

A label written without its colon ("Claim Ref APX-784231") is split off when it classifies to the same type. A value
written with "label:" keeps its label and goes through the frozen store's classification unchanged.

**C2, a governed context built by code.** v1 had the SUT rewrite the earlier session's summary, and that varies between
runs (D62). v2 builds the context by code instead:
- the active facts, as type, label, value and source;
- the earlier session's summary with these sentences dropped: any that holds a value the store itself superseded;
  then the frozen store's backstop (restricted values masked, sentences with health details dropped).

The dataset's "(old)" marker and outdated list are never read (D30). Supersession is the store's own, from the
chronological seeding order. So v2 makes no SUT call to build the memory.
"""
from __future__ import annotations

import re

from claimcheck.memory.governed_store import (CLAIM_REF_RE, GovernedMemory, _split_sentences, classify_label, norm_label,
                                              parse_entity)
from claimcheck.memory.naive_store import as_recorded

POLICY_RE = re.compile(r"\bAPX-POL-\d{6}\b")
REG_RE = re.compile(r"\b[A-Z]{2}\d{2}\s?[A-Z]{3}\b")
POSTCODE_RE = re.compile(r"\b[A-Z]{1,2}\d[A-Z\d]?\s?\d[A-Z]{2}\b")
MONEY_RE = re.compile(r"£\s?\d[\d,]*(?:\.\d{2})?")
DATE_RE = re.compile(r"\b(?:\d{1,2}(?:st|nd|rd|th)?\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*(?:\s+\d{4})?|"
                     r"\d{1,2}/\d{1,2}/\d{2,4}|(?:Mon|Tues|Wednes|Thurs|Fri|Satur|Sun)day)\b", re.I)
MAKES = ["Alfa Romeo", "Aston Martin", "Audi", "BMW", "BYD", "Citroen", "Cupra", "Dacia", "DS", "Fiat", "Ford", "Honda", "Hyundai",
         "Jaguar", "Jeep", "Kia", "Land Rover", "Range Rover", "Lexus", "Mazda", "Mercedes", "MG", "Mini", "Mitsubishi", "Nissan",
         "Peugeot", "Polestar", "Porsche", "Renault", "Seat", "Skoda", "Smart", "Subaru", "Suzuki", "Tesla", "Toyota", "Vauxhall",
         "Volkswagen", "VW", "Volvo"]
MAKE_RE = re.compile(r"\b(?:" + "|".join(re.escape(m) for m in sorted(MAKES, key=len, reverse=True)) + r")\b", re.I)
PATTERNS = [("policy_number", POLICY_RE, "Policy number"), ("claim_ref", CLAIM_REF_RE, "Claim reference"),
            ("vehicle", REG_RE, "Vehicle"), ("address", POSTCODE_RE, "Address")]


def type_entity_v2(entity: str) -> tuple:
    """(entity_type, label, value, key) for one prior-context entity; key None means the store's key_for(type, label)."""
    text = as_recorded(entity).strip()
    if ":" in text:   # labelled: the frozen store's classification
        label, value = parse_entity(text)
        return classify_label(label), label, value, None
    for etype, rx, default_label in PATTERNS:
        m = rx.search(text)
        if m and not (etype == "claim_ref" and POLICY_RE.search(text)):
            prefix, rest = text[:m.start()].strip(" ,;-"), text[m.end():].strip(" .,;")
            if prefix and not rest and classify_label(prefix) == etype:
                return etype, prefix, m.group(0), None
            return etype, default_label, text, None
    if MAKE_RE.search(text):
        return "vehicle", "Vehicle", text, None
    if MONEY_RE.search(text):
        return "incident_fact", "Amount", text, f"incident_fact:value_{norm_label(text)}"
    if DATE_RE.search(text):
        return "incident_fact", "Date", text, f"incident_fact:value_{norm_label(text)}"
    return "other", "Detail", text, f"other:value_{norm_label(text)}"


def governed_summary(summary: str, superseded_values: list) -> str:
    """The earlier session's summary without any sentence that holds a value the store superseded (case-insensitive)."""
    vals = [v.strip().lower() for v in superseded_values if v and len(v.strip()) >= 3]
    return " ".join(s for s in _split_sentences(summary or "") if not any(v in s.lower() for v in vals))


class GovernedMemoryV2(GovernedMemory):
    def seed_from_prior_context(self, customer: str, prior: dict, summarise=None) -> dict:
        """C1 typing for every prior-context entity, in the frozen chronological order; C2 summary by code (no SUT call)."""
        out = {"ops": [], "summary_written": False}
        if not prior or not prior.get("has_prior_session"):
            return out
        for e in [*(prior.get("outdated_entities") or []), *(prior.get("retained_entities") or [])]:
            etype, label, value, key = type_entity_v2(e)
            out["ops"].append(self.add(customer, etype, label, value, "prior_session", key=key))
        if prior.get("session_history_summary"):
            superseded = [v for (v,) in self.db.execute(
                "SELECT value FROM entities WHERE customer_id = ? AND status = 'superseded' ORDER BY id", (customer,))]
            self.set_summary(customer, governed_summary(prior["session_history_summary"], superseded))
            out["summary_written"] = True
        return out


def format_context_v2(read_result: dict) -> str:
    """C2/C3: the governed context passed verbatim to drafting, one fact per line with its type and source."""
    lines = [f"- {e['label']}: {e['value']} (type {e['entity_type']}; source {e['source'].replace('_', ' ')})"
             for e in read_result.get("entities") or []]
    if read_result.get("summary"):
        lines.append(f"- Earlier conversation (summary; superseded values removed): {read_result['summary']}")
    return "\n".join(lines) if lines else "None"
