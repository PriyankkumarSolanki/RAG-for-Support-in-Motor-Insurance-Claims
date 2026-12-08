"""ClaimCheck v2 Evidence Verifier (final brief E3, change C5). A subclass; the frozen v1 verifier is unchanged.

The steps are v1's: decompose, check against the retrieved and targeted clauses, one repair with the full clause text
of the failed claims (repair happens before anything is removed, as in v1), then fall back. One thing changes:

**Removing claims, not whole sentences.** Where a failing sentence also holds a supported policy claim, v2 keeps the
supported claims' text instead of dropping the whole sentence; v1 removed the sentence. A sentence with no supported
policy claim is removed as in v1. Protected sentences (safety advice, referrals to a named team) are never removed or
altered, and the holding sentence is added under v1's condition (no supported policy statement left).
"""
from __future__ import annotations

import time

from claimcheck.controls.evidence_verifier import (HOLDING, SAFETY_RE, EvidenceVerifier, _prompt, _tidy, _Usage, equivalent_present,
                                                   is_protected, split_sentences, Repair)


def _sentence_text(claims: list) -> str:
    out = []
    for c in claims:
        t = c["text"].strip()
        out.append(t if t.endswith((".", "!", "?")) else t + ".")
    return " ".join(out)


class EvidenceVerifierV2(EvidenceVerifier):
    def verify(self, draft: str, query: str, retrieved_ids: list, context: str = "", repair: bool = True) -> dict:
        t0 = time.monotonic()
        usage = _Usage()
        original_protected = [s for s in split_sentences(draft) if is_protected(s)]
        trace = self.check(draft, retrieved_ids, context, query, usage)
        first_pass = trace
        revisions, current = 0, draft
        if repair and self.failing(trace):   # v1's repair with the failed claims' full clause text, before any removal
            failed = self.failing(trace)
            clause_ids = list(dict.fromkeys(cid for c in failed for cid in [*c.get("clause_ids", []), *c.get("targeted_clause_ids", [])]))
            clause_ids = clause_ids or trace["candidates"]
            clauses = "\n".join(f"[{cid}] {self.corpus[cid].title}: {self.corpus[cid].text}" for cid in clause_ids if cid in self.corpus)
            problems = "\n".join(f"- \"{c['text']}\": {c['label']}" + (f" ({c['note']})" if c.get("note") else "") for c in failed)
            user = f"CUSTOMER MESSAGE:\n{query}\n\nDRAFT:\n{draft}\n\nFAILED STATEMENTS:\n{problems}\n\nPOLICY CLAUSES:\n{clauses}"
            rep = self._call(_prompt("verifier_repair.txt"), user, Repair, usage)
            current = rep["reply"].strip() or draft
            missing = [s for s in original_protected if s not in current and not equivalent_present(s, current)]
            if missing:
                safety = [s for s in missing if SAFETY_RE.search(s)]
                current = " ".join([*safety, current, *[s for s in missing if s not in safety]])
            revisions = 1
            trace = self.check(current, retrieved_ids, context, query, usage)

        failing = self.failing(trace)
        failed_sents = sorted({c["sentence_index"] for c in failing})
        removed, partial, final = [], [], current
        for i in failed_sents:
            s = trace["sentences"][i]
            if is_protected(s):
                continue
            keep = [c for c in trace["claims"] if c["sentence_index"] == i and c["type"] == "policy" and c["label"] == "supported"]
            if keep:   # C5: keep the supported claims of a partly failing sentence
                new = _sentence_text(keep)
                final = final.replace(s, new, 1)
                partial.append({"sentence": s, "kept": new})
            else:
                final = final.replace(s, "", 1)
                removed.append(s)
        kept_protected_failures = [trace["sentences"][i] for i in failed_sents if is_protected(trace["sentences"][i])]
        final = _tidy(final)
        had_policy = any(c["type"] == "policy" for c in trace["claims"])
        supported_left = [c for c in trace["claims"] if c["type"] == "policy" and c["label"] == "supported"
                          and (c["sentence_index"] not in failed_sents or any(p["sentence"] == trace["sentences"][c["sentence_index"]] for p in partial))]
        holding = bool(removed) and had_policy and not supported_left
        if holding:
            final = (final + " " + HOLDING).strip() if final else HOLDING
        flag = bool(removed or partial or kept_protected_failures or holding)
        reasons = [f"removed unsupported/contradicted sentence: {s}" for s in removed]
        reasons += [f"kept only the supported part of a sentence: {p['sentence']}" for p in partial]
        reasons += [f"protected sentence kept although a claim in it failed: {s}" for s in kept_protected_failures]
        if holding:
            reasons.append("no supported policy statement left; holding reply added")

        citations, handler_view = [], final
        partial_src = {p["sentence"]: p["kept"] for p in partial}
        for i, s in enumerate(trace["sentences"]):
            if s in removed:
                continue
            ids = list(dict.fromkeys(cid for c in trace["claims"] if c["sentence_index"] == i and c["type"] == "policy"
                                     and c["label"] == "supported" for cid in c["clause_ids"]))
            shown = partial_src.get(s, s)
            if ids and shown in handler_view:
                citations += [{"clause_id": cid, "sentence_index": i, "sentence": shown} for cid in ids]
                handler_view = handler_view.replace(shown, shown + " " + " ".join(f"[{cid}]" for cid in ids), 1)
        self.last = {"partially_kept": partial}
        return {
            "verified_answer": final, "handler_view": handler_view, "citations": citations,
            "claims": [{k: c.get(k) for k in ("sentence_index", "text", "type", "label", "clause_ids", "source", "note", "reclassified")} for c in trace["claims"]],
            "first_pass_claims": [{k: c.get(k) for k in ("sentence_index", "text", "type", "label", "clause_ids", "source", "note")} for c in first_pass["claims"]],
            "revisions": revisions, "repaired_draft": current if revisions else None, "removed_sentences": removed, "partially_kept": partial,
            "handler_review_flag": flag, "handler_review_reasons": reasons,
            "usage": usage.as_dict(), "timing_ms": int((time.monotonic() - t0) * 1000),
        }
