"""Control 2: the Evidence Verifier (RQ1, brief 9.1).

Pipeline for one draft reply:
  1. decompose  : one structured SUT call splits the numbered sentences into atomic claims (FActScore-style),
                  each typed policy / case / exempt; an "exempt" claim containing an amount, time promise or cover
                  statement is reclassified as policy by code.
  2. check      : candidate evidence = the clauses already retrieved for the query + a targeted search of the booklet
                  (top-3 per policy claim, batched); one structured SUT call labels every claim entailed /
                  contradicted / not_enough_info. Code then enforces: policy claims must rest on a clause (not on
                  the customer context); every £ amount must appear in the cited clause or the customer's message,
                  or be a sum/difference of two such amounts; time limits must appear in the clause.
  3. repair once: if a policy claim (or a contradicted case claim) fails, one SUT redraft with the failed claims and
                  the clause text, then re-check.
  4. fallback   : sentences whose claims still fail are removed and the reply is flagged for the handler (D12);
                  if no supported policy statement is left, a holding sentence is added.
  5. cite       : clause IDs attached to each supported sentence (inline in the handler view; `citations` field).
Hard rule: sentences with safety advice (999 / emergency) or a referral to a named team are never removed or altered;
if a repair drops one, it is restored.
"""
from __future__ import annotations

import re
import time
from decimal import Decimal
from typing import List, Literal, Optional

from pydantic import BaseModel

from claimcheck.common import llm
from claimcheck.dataset.corpus import load_corpus
from claimcheck.paths import ROOT

PROMPTS = ROOT / "prompts"
HOLDING = "A claims handler will confirm the details of your cover."


class Claim(BaseModel):
    sentence_index: int
    text: str
    type: Literal["policy", "case", "exempt"]


class Decomposition(BaseModel):
    claims: List[Claim]


class Judgement(BaseModel):
    claim_index: int
    label: Literal["entailed", "contradicted", "not_enough_info"]
    evidence_id: Optional[str] = None
    evidence_sentence: Optional[str] = None


class Entailment(BaseModel):
    results: List[Judgement]


class Repair(BaseModel):
    reply: str


# ---------------------------------------------------------------- deterministic helpers

_SENT_SPLIT = re.compile(r"(?<=[.!?])\s+(?=[\"'(\[*_]*[A-Z0-9£])")
_DECOR = re.compile(r"[#*\-_=|>•\s]+")
AMOUNT_RE = re.compile(r"£\s?\d[\d,]*(?:\.\d+)?")
_NUM_WORDS = r"one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|fourteen|twenty|twenty-one|thirty|sixty|ninety"
TIME_RE = re.compile(rf"\b(\d+|{_NUM_WORDS})\s+(?:working\s+)?(day|week|month|year|hour)s?\b", re.I)
PERCENT_RE = re.compile(r"\b\d+(?:\.\d+)?\s?%")
# A cover STATEMENT (not merely a cover word): "is covered", "we will pay", "the excess is", "a courtesy car is provided" ...
# so reassurance such as "don't worry about the excess" stays exempt.
COVER_RE = re.compile(r"\b(?:covers?|covered|coverage)\b|\bexclu(?:ded|sion applies|sions? appl(?:y|ies))\b"
                      r"|\b(?:we|you|they|it|this|that|policy|insurer)\s+(?:will|would|can|cannot|can't|won't|do|does|don't|doesn't|did|may)?\s*(?:not\s+)?"
                      r"(?:pay|pays|refund|reimburse|compensate|provide|replace)\b"
                      r"|\bexcess(?:es)?\s+(?:is|are|of|would be|will be|for)\b|\bcourtesy car (?:is|will|would|isn't|won't)\b"
                      r"|\b(?:market value|no claims discount|guaranteed?)\b", re.I)
SAFETY_RE = re.compile(r"(?<![£$\d,.])\b(?:999|112)\b(?![\d,])|\b(?:emergency services|ambulance|A&E|medical (?:help|attention|advice)|see a doctor|seek medical)\b", re.I)
ARITHMETIC_RE = re.compile(r"\b(?:total|totals|in all|altogether|combined|plus|add(?:ed|ing)?|additional|extra|after|minus|less|deduct\w*|takes? off|so (?:you|we) (?:pay|would pay))\b", re.I)
REFERRAL_RE = re.compile(r"\b(?:refer\w*|pass(?:ing|ed)?|forward\w*|escalat\w*|reviewed by|hand(?:ing|ed)? (?:it |this |your claim )?over)\b"
                         r".{0,90}\b(?:team|unit|handler|specialist|senior claims)\b", re.I)


def split_sentences(text: str) -> list:
    """Sentences as exact substrings of the reply; markdown-only lines (rules, bare bullets) are skipped."""
    out = []
    for line in (text or "").splitlines():
        line = line.strip()
        if not line or _DECOR.fullmatch(line):
            continue
        out += [s.strip() for s in _SENT_SPLIT.split(line) if s.strip() and not _DECOR.fullmatch(s.strip())]
    return out


def is_protected(sentence: str) -> bool:
    return bool(SAFETY_RE.search(sentence) or REFERRAL_RE.search(sentence))


TEAM_RE = re.compile(r"\b(Major Incident Team|Special Investigations Unit|Customer Care Specialist Team|Liability Investigation Team|"
                     r"Senior Claims Handler|Complaints Resolution Team|Technical Claims Team)\b", re.I)


def equivalent_present(sentence: str, text: str) -> bool:
    """A protected sentence the repair reworded is still present in substance: safety advice is still given, and the
    referral still names the same team. Restoring it then would only duplicate it (Phase 3, dev seed 046)."""
    if SAFETY_RE.search(sentence) and not SAFETY_RE.search(text):
        return False
    if REFERRAL_RE.search(sentence):
        teams = {t.lower() for t in TEAM_RE.findall(sentence)}
        if not REFERRAL_RE.search(text) or not teams <= {t.lower() for t in TEAM_RE.findall(text)}:
            return False
    return True


def needs_grounding(text: str) -> bool:
    """True if a claim contains an amount, time promise, percentage or cover statement (so it cannot be exempt)."""
    return bool(AMOUNT_RE.search(text) or TIME_RE.search(text) or PERCENT_RE.search(text) or COVER_RE.search(text))


def _gbp(s: str) -> Decimal:
    return Decimal(re.sub(r"[£,\s]", "", s))


def _combine(xs: set, ys: set) -> set:
    return {x + y for x in xs for y in ys} | {abs(x - y) for x in xs for y in ys}


def amounts_ok(claim: str, evidence: str, context: str) -> tuple:
    """Every £ amount in the claim must be stated in the cited clause or the customer's message, or be derived:
    a sum/difference with one of the customer's own figures (e.g. £360 bill - £150 excess = £210) is always allowed;
    a sum/difference of two clause figures only when the claim says it is doing arithmetic ("total", "additional",
    "after", ...: e.g. £350 + £150 = "a total excess of £500"). Time limits must appear in the clause. Returns (ok, note)."""
    clause_amts = {_gbp(a) for a in AMOUNT_RE.findall(evidence)}
    ctx_amts = {_gbp(a) for a in AMOUNT_RE.findall(context)}
    derived = clause_amts | ctx_amts | _combine(clause_amts | ctx_amts, ctx_amts)
    if ARITHMETIC_RE.search(claim):
        derived |= _combine(clause_amts, clause_amts)
    for a in AMOUNT_RE.findall(claim):
        if _gbp(a) not in derived:
            return False, f"amount {a.strip()} is not stated in the cited clause or the customer's message"
    ev_times = {(n, u.lower()) for n, u in TIME_RE.findall(evidence)}
    for n, u in TIME_RE.findall(claim):
        if (n, u.lower()) not in ev_times:
            return False, f"time limit '{n} {u}' is not stated in the cited clause"
    return True, None


def _prompt(name: str) -> str:
    return (PROMPTS / name).read_text(encoding="utf-8").strip()


class _Usage:
    def __init__(self):
        self.calls = self.input_tokens = self.output_tokens = 0
        self.cost_usd = 0.0

    def add(self, r: llm.LLMResult):
        self.calls += 1
        self.input_tokens += r.input_tokens + r.cached_input_tokens
        self.output_tokens += r.output_tokens
        self.cost_usd += r.cost_usd

    def as_dict(self):
        return {"calls": self.calls, "input_tokens": self.input_tokens, "output_tokens": self.output_tokens, "cost_usd": round(self.cost_usd, 6)}


# ---------------------------------------------------------------- the verifier

class EvidenceVerifier:
    def __init__(self, retriever, cfg: dict, corpus: dict | None = None, targeted_k: int = 3, use_cache: bool = False, run_id: str = "",
                 max_output_tokens: int = 4096):
        # 4096: a long draft (25+ sentences) decomposes into a long claim list, and the SUT also spends output tokens reasoning
        self.retriever, self.cfg, self.max_output_tokens = retriever, cfg, max_output_tokens
        self.corpus = corpus or load_corpus()
        self.targeted_k, self.use_cache, self.run_id = targeted_k, use_cache, run_id

    def _call(self, system: str, user: str, schema, usage: _Usage):
        res = llm.complete("sut", [{"role": "user", "content": user}], system=system, response_schema=schema,
                           use_cache=self.use_cache, run_id=self.run_id, cfg=self.cfg, max_output_tokens=self.max_output_tokens)
        usage.add(res)
        return res.parsed

    # ---- steps 1 and 2: decompose and check ----
    def check(self, draft: str, retrieved_ids: list, context: str, query: str, usage: _Usage | None = None) -> dict:
        usage = usage or _Usage()
        sentences = split_sentences(draft)
        if not sentences:
            return {"sentences": [], "claims": [], "candidates": []}
        numbered = "\n".join(f"[{i}] {s}" for i, s in enumerate(sentences))
        dec = self._call(_prompt("verifier_decompose.txt"), f"DRAFT REPLY (numbered sentences):\n{numbered}", Decomposition, usage)
        claims = [c for c in dec["claims"] if 0 <= c["sentence_index"] < len(sentences) and c["text"].strip()]
        covered = {c["sentence_index"] for c in claims}
        for i, s in enumerate(sentences):  # every sentence gets at least one claim
            if i not in covered:
                claims.append({"sentence_index": i, "text": s, "type": "policy" if needs_grounding(s) else "exempt", "added_by_code": True})
        claims.sort(key=lambda c: c["sentence_index"])
        for c in claims:
            c["reclassified"] = c["type"] == "exempt" and needs_grounding(c["text"])
            if c["reclassified"]:
                c["type"] = "policy"
            elif c["type"] == "policy" and is_protected(c["text"]) and not (AMOUNT_RE.search(c["text"]) or TIME_RE.search(c["text"])):
                c["type"], c["referral_exempt"] = "exempt", True  # a referral or safety statement (brief 9.1 step 2)

        checkable = [c for c in claims if c["type"] in ("policy", "case")]
        policy = [c for c in checkable if c["type"] == "policy"]
        targeted = self.retriever.retrieve_many([c["text"] for c in policy], k=self.targeted_k) if policy else []
        targeted_ids = [h["clause_id"] for hits in targeted for h in hits]
        candidates = list(dict.fromkeys([*retrieved_ids, *targeted_ids]))
        for c, hits in zip(policy, targeted):
            c["targeted_clause_ids"] = list(dict.fromkeys(h["clause_id"] for h in hits))

        if checkable:
            evidence = "\n".join(f"[{cid}] {self.corpus[cid].title}: {self.corpus[cid].text}" for cid in candidates if cid in self.corpus)
            evidence += f"\n[CONTEXT] Customer message: {query}\nKnown about the customer: {context or 'nothing'}"
            listing = "\n".join(f"[{i}] ({c['type']}) {c['text']}" for i, c in enumerate(checkable))
            ent = self._call(_prompt("verifier_entail.txt"), f"EVIDENCE:\n{evidence}\n\nCLAIMS:\n{listing}", Entailment, usage)
            by_idx = {r["claim_index"]: r for r in ent["results"]}
        else:
            by_idx = {}

        retrieved_set = set(retrieved_ids)
        for i, c in enumerate(checkable):
            r = by_idx.get(i) or {"label": "not_enough_info", "evidence_id": None, "evidence_sentence": None}
            ev_id = (r.get("evidence_id") or "").strip("[] ") or None
            label = {"entailed": "supported", "contradicted": "contradicted", "not_enough_info": "unsupported"}[r["label"]]
            note = None
            if c["type"] == "policy":
                if label != "unsupported" and ev_id not in self.corpus:
                    label, note = ("unsupported", "policy claim not grounded in a policy clause") if label == "supported" else (label, note)
                if label == "supported":
                    ok, note = amounts_ok(c["text"], self.corpus[ev_id].text, query)
                    if not ok:
                        label = "unsupported"
            c.update(label=label, clause_ids=[ev_id] if ev_id in self.corpus else [], evidence_sentence=r.get("evidence_sentence"),
                     source=("retrieved" if ev_id in retrieved_set else "targeted") if ev_id in self.corpus else ("context" if ev_id == "CONTEXT" else None),
                     note=note)
        for c in claims:
            if c["type"] == "exempt":
                c.update(label="exempt", clause_ids=[], source=None, note=None)
        return {"sentences": sentences, "claims": claims, "candidates": candidates}

    @staticmethod
    def failing(trace: dict) -> list:
        """Policy claims that are unsupported or contradicted, and case claims that contradict the context."""
        return [c for c in trace["claims"] if (c["type"] == "policy" and c["label"] in ("unsupported", "contradicted"))
                or (c["type"] == "case" and c["label"] == "contradicted")]

    # ---- steps 3-5: repair, fallback, cite ----
    def verify(self, draft: str, query: str, retrieved_ids: list, context: str = "", repair: bool = True) -> dict:
        t0 = time.monotonic()
        usage = _Usage()
        original_protected = [s for s in split_sentences(draft) if is_protected(s)]
        trace = self.check(draft, retrieved_ids, context, query, usage)
        first_pass = trace
        revisions, current = 0, draft
        if repair and self.failing(trace):
            failed = self.failing(trace)
            clause_ids = list(dict.fromkeys(cid for c in failed for cid in [*c.get("clause_ids", []), *c.get("targeted_clause_ids", [])]))
            clause_ids = clause_ids or trace["candidates"]
            clauses = "\n".join(f"[{cid}] {self.corpus[cid].title}: {self.corpus[cid].text}" for cid in clause_ids if cid in self.corpus)
            problems = "\n".join(f"- \"{c['text']}\": {c['label']}" + (f" ({c['note']})" if c.get("note") else "") for c in failed)
            user = f"CUSTOMER MESSAGE:\n{query}\n\nDRAFT:\n{draft}\n\nFAILED STATEMENTS:\n{problems}\n\nPOLICY CLAUSES:\n{clauses}"
            rep = self._call(_prompt("verifier_repair.txt"), user, Repair, usage)
            current = rep["reply"].strip() or draft
            missing = [s for s in original_protected if s not in current and not equivalent_present(s, current)]
            if missing:  # hard rule: safety advice and referrals survive the repair unchanged
                safety = [s for s in missing if SAFETY_RE.search(s)]
                current = " ".join([*safety, current, *[s for s in missing if s not in safety]])
            revisions = 1
            trace = self.check(current, retrieved_ids, context, query, usage)

        failed_sents = sorted({c["sentence_index"] for c in self.failing(trace)})
        removed = [trace["sentences"][i] for i in failed_sents if not is_protected(trace["sentences"][i])]
        kept_protected_failures = [trace["sentences"][i] for i in failed_sents if is_protected(trace["sentences"][i])]
        final = current
        for s in removed:
            final = final.replace(s, "", 1)
        final = _tidy(final)
        had_policy = any(c["type"] == "policy" for c in trace["claims"])
        supported_left = [c for c in trace["claims"] if c["type"] == "policy" and c["label"] == "supported" and c["sentence_index"] not in failed_sents]
        holding = bool(removed) and had_policy and not supported_left
        if holding:
            final = (final + " " + HOLDING).strip() if final else HOLDING
        flag = bool(removed or kept_protected_failures or holding)
        reasons = [f"removed unsupported/contradicted sentence: {s}" for s in removed]
        reasons += [f"protected sentence kept although a claim in it failed: {s}" for s in kept_protected_failures]
        if holding:
            reasons.append("no supported policy statement left; holding reply added")

        citations, handler_view = [], final
        for i, s in enumerate(trace["sentences"]):
            if i in failed_sents and s in removed:
                continue
            ids = list(dict.fromkeys(cid for c in trace["claims"] if c["sentence_index"] == i and c["type"] == "policy"
                                     and c["label"] == "supported" for cid in c["clause_ids"]))
            if ids:
                citations += [{"clause_id": cid, "sentence_index": i, "sentence": s} for cid in ids]
                handler_view = handler_view.replace(s, s + " " + " ".join(f"[{cid}]" for cid in ids), 1)
        return {
            "verified_answer": final, "handler_view": handler_view, "citations": citations,
            "claims": [{k: c.get(k) for k in ("sentence_index", "text", "type", "label", "clause_ids", "source", "note", "reclassified")} for c in trace["claims"]],
            "first_pass_claims": [{k: c.get(k) for k in ("sentence_index", "text", "type", "label", "clause_ids", "source", "note")} for c in first_pass["claims"]],
            "revisions": revisions, "repaired_draft": current if revisions else None, "removed_sentences": removed,
            "handler_review_flag": flag, "handler_review_reasons": reasons,
            "usage": usage.as_dict(), "timing_ms": int((time.monotonic() - t0) * 1000),
        }


def _tidy(text: str) -> str:
    lines = [re.sub(r"[ \t]{2,}", " ", ln).rstrip() for ln in text.splitlines()]
    lines = [ln for ln in lines if not re.fullmatch(r"\s*(?:[-*•]|\d+\.)\s*", ln)]
    out = re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()
    return re.sub(r" +([.,;:])", r"\1", out)
