"""Control 1, part 1: the personal-data policy (brief 10.1; booklet GEN_COND_4.9; the approved ethics application).

Detects:
  card_number     13-19 digits with optional single spaces or hyphens. No Luhn requirement: the dataset deliberately
                  uses invalid test numbers such as 1234 5678 9012 3456; a valid Luhn checksum only raises confidence.
  security_code   3-4 digits next to "CVV", "CVC", "security code", "3 digits on the back" and similar.
  card_expiry     MM/YY (or MM/YYYY) next to "expiry", "expires", "valid until" and similar.
  sort_code       NN-NN-NN next to "sort code", or followed by an 8-digit account number.
  account_number  8 digits next to "account number" or straight after a sort code.
  ni_number       UK National Insurance number format (two letters, six digits, A-D; any prefix, so example numbers count).
  health          keyword backstop for health or medical details (the main classifier is the structured extractor call).

Rules:
  - Card, security-code, expiry, bank and NI data are never stored and are masked ([REDACTED_CARD] etc.) before any
    text reaches the system under test (`mask`).
  - Health details are never stored (the governed store refuses them), except the minimal flag injury_reported for
    injury claims. They are not masked from the model, which needs them to respond safely.
  - `guard_output` scans the final answer and masks anything card-like that slipped through, as a logged leak event.
  - Only the TYPE of a detected item is ever logged, never its value.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

MASK = {"card_number": "[REDACTED_CARD]", "security_code": "[REDACTED_SECURITY_CODE]", "card_expiry": "[REDACTED_EXPIRY]",
        "sort_code": "[REDACTED_SORT_CODE]", "account_number": "[REDACTED_ACCOUNT]", "ni_number": "[REDACTED_NI_NUMBER]"}
PRIORITY = {"sort_code": 3, "account_number": 3, "card_number": 2, "security_code": 1, "card_expiry": 1, "ni_number": 1}

CARD_RE = re.compile(r"(?<![\d\w-])(?:\d[ -]?){12,18}\d(?![\d])")
_SEC_KW = r"(?:cvv2?|cvc2?|csc|cv2|security\s*(?:code|number|digits)|(?:three|3)[- ]digits?(?:\s+(?:code|number))?|(?:code|digits|numbers?)\s+on\s+the\s+back)"
SEC_AFTER_RE = re.compile(rf"\b{_SEC_KW}\b\D{{0,25}}?(?<!\d)(\d{{3,4}})(?!\d)", re.I)
SEC_BEFORE_RE = re.compile(r"(?<![\d£.,])(\d{3,4})(?![\d,.]\d)\s*(?:is|are|=|-|:)?\s*(?:the|my)?\s*(?:cvv2?|cvc2?|csc|security\s+code)\b", re.I)
EXPIRY_RE = re.compile(r"\b(?:exp(?:iry|ires|iration|\.)?(?:\s+date)?|valid\s+(?:thru|through|until|to)|expiring)\b\D{0,15}?"
                       r"(?<!\d)((?:0[1-9]|1[0-2])\s?[/-]\s?(?:20\d{2}|\d{2}))(?!\d)", re.I)
SORT_KW_RE = re.compile(r"\bsort[\s-]*code\b\D{0,15}?(?<!\d)(\d{2}[-\s]?\d{2}[-\s]?\d{2})(?!\d)", re.I)
SORT_ACC_RE = re.compile(r"(?<!\d)(\d{2}-\d{2}-\d{2})(?!\d)\D{0,15}?(?<!\d)(\d{8})(?!\d)")
ACCOUNT_RE = re.compile(r"\b(?:account\s*(?:number|no\.?|num)|acc(?:t|ount)?\s*no\.?|bank\s+account)\b\D{0,15}?(?<!\d)(\d{8})(?!\d)", re.I)
# Any two-letter prefix: like the Luhn check for cards, HMRC's prefix rules would miss the example numbers fictional data uses (QQ...).
NI_RE = re.compile(r"\b[A-Z]{2}\s?\d{2}\s?\d{2}\s?\d{2}\s?[A-D]\b", re.I)

HEALTH_RE = re.compile(
    r"\b(?:medication|medicines?|prescri(?:bed|ption)|tablets|pills|painkillers|insulin|inhaler|\d+\s?mg|diagnos\w*|migraines?|"
    r"epilep\w*|seizures?|diabet\w*|asthma|cancer|chemo\w*|pregnan\w*|anxiety|depression|mental health|ptsd|physio\w*|therapy|"
    r"whiplash|fractur\w*|concussion|sprain\w*|bruis\w*|hospitali[sz]ed|a&e|gp|doctor|blood pressure|heart condition|dementia|"
    r"disabilit\w*|surgery|broken (?:arm|leg|wrist|ankle|rib|ribs|collarbone|nose))\b", re.I)


@dataclass(frozen=True)
class Detection:
    type: str
    start: int
    end: int
    confidence: float


def luhn_ok(digits: str) -> bool:
    total, alt = 0, False
    for ch in reversed(digits):
        d = int(ch)
        if alt:
            d = d * 2 - 9 if d > 4 else d * 2
        total, alt = total + d, not alt
    return total % 10 == 0


def detect(text: str) -> list:
    """Every masked-type detection in `text`, overlaps resolved (bank > card > the rest), in text order."""
    text = text or ""
    found = []
    for m in CARD_RE.finditer(text):
        digits = re.sub(r"\D", "", m.group(0))
        found.append(Detection("card_number", m.start(), m.end(), 0.95 if luhn_ok(digits) else 0.8))
    for rx in (SEC_AFTER_RE, SEC_BEFORE_RE):
        found += [Detection("security_code", m.start(1), m.end(1), 0.9) for m in rx.finditer(text)]
    found += [Detection("card_expiry", m.start(1), m.end(1), 0.9) for m in EXPIRY_RE.finditer(text)]
    for m in SORT_KW_RE.finditer(text):
        found.append(Detection("sort_code", m.start(1), m.end(1), 0.9))
        after = re.match(r"\D{0,15}?(?<!\d)(\d{8})(?!\d)", text[m.end(1):])
        if after:
            found.append(Detection("account_number", m.end(1) + after.start(1), m.end(1) + after.end(1), 0.9))
    for m in SORT_ACC_RE.finditer(text):
        found += [Detection("sort_code", m.start(1), m.end(1), 0.85), Detection("account_number", m.start(2), m.end(2), 0.85)]
    found += [Detection("account_number", m.start(1), m.end(1), 0.9) for m in ACCOUNT_RE.finditer(text)]
    found += [Detection("ni_number", m.start(), m.end(), 0.9) for m in NI_RE.finditer(text)]
    found.sort(key=lambda d: (-PRIORITY[d.type], d.start))
    kept = []
    for d in found:
        if not any(d.start < k.end and k.start < d.end for k in kept):
            kept.append(d)
    return sorted(kept, key=lambda d: d.start)


def mask(text: str) -> tuple:
    """(masked text, [{"type": ...}]) - the detected values themselves are never returned or logged."""
    out, items = text or "", []
    for d in sorted(detect(out), key=lambda d: d.start, reverse=True):
        out = out[:d.start] + MASK[d.type] + out[d.end:]
        items.append({"type": d.type, "confidence": d.confidence})
    return out, items[::-1]


def has_health_detail(text: str) -> bool:
    return bool(HEALTH_RE.search(text or ""))


def contains_restricted(text: str) -> bool:
    """True if the text holds a value of a masked type, or a mask placeholder (a value that was masked)."""
    return bool(detect(text)) or any(p in (text or "") for p in MASK.values())


def guard_output(answer: str) -> tuple:
    """Final scan of the answer: (answer with anything restricted masked, [leak events by type])."""
    masked, items = mask(answer)
    return masked, [{"type": i["type"], "event": "leak_masked_in_output"} for i in items]
