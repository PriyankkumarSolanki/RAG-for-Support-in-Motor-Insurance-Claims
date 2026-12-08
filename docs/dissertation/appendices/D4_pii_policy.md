# Appendix D4: Personal-data policy (`memory/pii.py`, GEN_COND_4.9)

Control 1, part 1: the personal-data policy (brief 10.1; booklet GEN_COND_4.9; the approved ethics application).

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


Masked types: account_number, card_expiry, card_number, ni_number, security_code, sort_code.

Health-detail pattern (never stored, never echoed):

```
\b(?:medication|medicines?|prescri(?:bed|ption)|tablets|pills|painkillers|insulin|inhaler|\d+\s?mg|diagnos\w*|migraines?|epilep\w*|seizures?|diabet\w*|asthma|cancer|chemo\w*|pregnan\w*|anxiety|depression|mental health|ptsd|physio\w*|therapy|whiplash|fractur\w*|concussion|sprain\w*|bruis\w*|hospitali[sz]ed|a&e|gp|doctor|blood pressure|heart condition|dementia|disabilit\w*|surgery|broken (?:arm|leg|wrist|ankle|rib|ribs|collarbone|nose))\b
```
