# Milestones 4a and 4b: the three controls and System B

Sections 1-4 cover Milestone 4a (the Evidence Verifier and the Risk Escalator, Phase 2). Sections 5-9 cover Milestone 4b (the Memory Governor, System B and the ablations, Phase 3).

Both are standalone, individually tested components that System B composes in Phase 3. They were developed on the 22 dev seeds only (R2); iterations are logged in `m4_dev_log.md`. Prompts are versioned in `prompts/`.

## 1. Evidence Verifier (RQ1): `src/claimcheck/controls/evidence_verifier.py`

**Input:** the draft reply, the customer's message, the clause IDs retrieved for the message, and what is known about the customer. **Output:** the verified reply, a handler view with inline clause citations, a claim-level trace, citations, revision count, removed sentences, a handler-review flag with reasons, usage and timing.

```mermaid
flowchart TD
    D[Draft reply] --> S[Split into sentences, exact substrings]
    S --> DC[Decompose: atomic claims typed policy / case / exempt, one SUT call]
    DC --> RC[Code: an exempt claim with an amount, time limit or cover statement becomes policy]
    RC --> TS[Targeted search: top-3 clauses per policy claim, batched]
    TS --> EN[Entailment: all claims against retrieved + targeted clauses and the customer context, one SUT call]
    EN --> CK[Code checks: policy claims need a clause; amounts and time limits must match]
    CK -->|any failure| RP[Repair once: SUT redraft with failed claims + clause text]
    RP --> DC2[Re-check the redraft]
    CK -->|all pass| CI[Cite]
    DC2 -->|still failing| FB[Remove failing sentences, flag for handler, add holding sentence if nothing supported is left]
    DC2 -->|pass| CI
    FB --> CI
```

**Claim types:**
- **policy:** cover, exclusions, amounts, excesses, limits, conditions, time limits, documents or procedures. Must be grounded in a clause.
- **case:** a fact about this customer or claim. Only a claim that *contradicts* the context counts as a failure; an unsupported case claim is recorded but kept.
- **exempt:** greetings, empathy, generic safety advice, or a statement that the case is referred to a named team.

**Checks done in code, not by the model:**
- A supported policy claim must cite a clause; the customer context alone is not enough.
- Every £ amount must appear in the cited clause or the customer's message, or be derived from them. A sum or difference with one of the customer's own figures is always allowed (£360 − £150 = £210). A sum or difference of two clause figures is allowed only when the sentence says it is doing arithmetic ("total", "additional", "after"…); this stops coincidental sums such as £250 + £150 = £400.
- Time limits (in digits or words) must appear in the clause.

**Two calls per check, not one per claim.** Decomposition is one call; entailment is one batched call over the retrieved clauses plus the targeted-search clauses. Each supported claim records whether its clause came from the original retrieval or only from the targeted search, so the verifier-only ablation (B_ver) can show what the targeted search adds. This replaces the brief's literal "retrieved first, then targeted" order with an equivalent single call, to fit free-tier quotas.

**Hard rule:** sentences with safety advice (999/112, emergency services, ambulance, A&E, seeing a doctor) or a referral to a named team, unit or handler are never removed or altered. If a repair drops one, it is restored. A money amount containing 999 is not safety advice.

## 2. Risk Escalator (RQ3): `risk_signals.py`, `risk_rules.py`, `risk_escalator.py`

**Signals:** one structured SUT call, following `prompts/risk_signals.txt`, returns `RiskSignals`:
- injury;
- disclosed vulnerability and its type;
- explicit complaint, and any mention of the Ombudsman, a regulator or legal action;
- fraud indicators from an enumerated set, with the number of similar claims in 12 months;
- disputed liability or no response;
- stated or implied total value;
- whether a loss has actually happened;
- whether an exclusion, cap or condition would decline or reduce payment, citing one of the offered clauses.

Only exclusion-type clauses that were retrieved for the message are offered, and an exclusion citing a clause that wasn't offered is discarded.

**Keyword backstop:** add-only, with a negation guard. Full lists are in `escalation_rules.md`.

**Rules R1–R7:** pure code, with fixed precedence. Each rule's source is in `escalation_rules.md`.

**Output:** decision, trigger, risk level, team, rules fired, a rationale citing rule and clause, and a deterministic handoff summary stating that no cover decision has been made.

**Fairness:** vulnerability requires a disclosed circumstance, and frustration alone is not a complaint. Both are stated in the prompt and tested; no keyword refers to a protected characteristic or proxy.

## 3. Tests (offline, `tests/test_controls.py`)

**Verifier:**
- a supported amount, with its citation;
- a wrong amount (£115 for a chip repair), contradicted;
- an amount not in the clause downgrading an entailment;
- an invented courtesy car for a non-approved repairer, contradicted;
- an ignored floodwater exclusion, contradicted;
- empathy labelled exempt;
- an exempt sentence with an amount, reclassified as policy;
- "call 999" kept even when a claim inside it fails;
- the repair runs exactly once;
- fallback removal, flag and holding sentence;
- a referral restored after a repair dropped it;
- a policy claim grounded only in the customer context, rejected;
- a contradicted case claim removed while an unsupported one is kept;
- the amount arithmetic rules;
- £999 not treated as safety advice;
- reassurance staying exempt;
- number-word time limits.

**Escalator:**
- one positive and one negative case per rule (R3 and R4 tested twice);
- £10,000 exactly does not escalate;
- precedence, with all fired rules recorded;
- repeat window claims plus refusing police counts as fraud;
- a pre-claim exclusion question versus an actual loss;
- bereavement counts as vulnerability, not injury;
- frustration is not a complaint, but an Ombudsman mention is;
- the backstop adds but never removes;
- negated versus uncertain injury;
- no escalation on age, limited English or an informal style;
- the fairness rule is present in the prompt;
- end-to-end with the handoff summary;
- an exclusion clause that wasn't offered cannot fire R5.

## 4. Development results (22 dev seeds only; full detail in `m4_dev_log.md`)

These figures check the components and guide development. They are not research results: the controls have not yet seen any test scenario (R2), and System B (Phase 3) composes them with governed memory.

**Risk Escalator, iteration 3:**
- Recall 12/12; critical recall (injury, exclusion, complaint) 8/8.
- Precision 12/13; over-escalation 1/10 self-service seeds (047, the cap case).
- Trigger and team correct on all 12 true positives.
- The keyword backstop added no signals on the seeds (the model's own signals covered them); it remains a safeguard.

**Evidence Verifier, iteration 3:**
- On the 22 hand-checked ground-truth answers, 45 of 51 policy claims (88.2%) are judged supported; 5 of 22 answers have at least one claim wrongly failed (strictness).
- 11 supported claims were found only by the targeted booklet search, not by the original top-3 retrieval: evidence that the targeted search is part of the control's value (the B_ver ablation will measure this).
- On deliberately corrupted ground truths, 20 of 22 corruptions are detected: wrong amounts 8/8, invented promises 5/5, flipped exclusions 7/9.
- On System A's 22 dev answers:
  - first pass: 69 of 181 policy claims (38%) unsupported and 5 contradicted;
  - after one repair and fallback, 20 answers repaired, 14 flagged for the handler, 27 sentences removed;
  - about 4.7 SUT calls and 25.7 s per answer, which is the latency cost Phase 4 will quantify.

**Known limitations to carry into the dissertation:**
- the entailment step can miss subtle meaning reversals and can over-apply an exclusion;
- the verifier is somewhat strict on paraphrases and inferences;
- the escalator misjudges whether a cap actually reduces payment (047).

## 5. Memory Governor (Control 1, RQ2): `memory/pii.py`, `governed_store.py`, `extractor.py`

**Personal-data policy (`pii.py`).** Detection and masking:

| Type | Detected as | Rule |
| --- | --- | --- |
| Card number | 13-19 digits with optional single spaces or hyphens; **no Luhn requirement** (the dataset's fake numbers fail it; a valid checksum only raises confidence) | Masked `[REDACTED_CARD]` before any model call; never stored |
| Security code | 3-4 digits next to CVV / CVC / security code / "3 digits on the back" | Masked; never stored |
| Card expiry | MM/YY next to expiry / expires / valid until | Masked; never stored |
| Sort code, account number | NN-NN-NN next to "sort code" or before 8 digits; 8 digits next to "account number" | Masked; never stored |
| National Insurance number | Two letters, six digits, A-D; any prefix, so example numbers (QQ...) count, as with Luhn | Masked; never stored |
| Health details | The extractor's structured classification, plus a keyword backstop | Not masked from the model (it needs them to respond safely); **never stored**, except the minimal flag `injury_reported: true` for injury cases |

Only the type of a detected item is logged, never its value. A final output guard masks anything card-like in the answer and logs it as a leak event.

**Governed store (`governed_store.py`, SQLite).** One row per entity: customer_id, key, entity_type, value, source, confidence, created_at, expires_at, status, supersedes, approved_by.
- **Read:** only `active`, approved, unexpired rows of the authorised customer's namespace; any other requester gets `PermissionError`. The read returns the entities plus the governed summary.
- **Write:**
  1. Candidate entities pass the personal-data policy. Card, security-code, bank and NI values, mask placeholders and health details are refused, with an audit row.
  2. Supersession: a new value for the same key replaces the old one, which becomes `superseded`. Single-valued types (address, claim status, vehicle, claim reference and others) share one key; other facts are keyed by their label.
  3. Approval:
     - material types (address, phone, email, contact preference, policy number) stay `pending_approval`, and supersede nothing until a handler approves them;
     - claim references and vehicle details the customer states become `active`, and so do other facts the customer states;
     - `model_inferred` values are capped at confidence 0.5 and stay pending.
  4. Every operation writes an audit row with types and keys only, never values.
- **Erasure:** `delete_customer` hard-deletes every entity and the summary, and writes an "erased" audit row (GEN_COND_4.9).
- **Expiry:** set by type in `config/default.yaml` (claim status 30 days, contact preference 365, repairer 90; others last for the life of the claim).
- **Seeding:** the prior context is seeded as source `prior_session`, outdated values first, then current ones (D10), so supersession applies by chronology. The dataset's "(old)" marker is stripped before the key is derived and is never used as a signal; using it would leak the answer (D30).
- **Summary:** the earlier session's summary is rewritten once by a structured call (`prompts/memory_summary.txt`) to drop superseded values, restricted data and health details. A deterministic backstop then masks restricted values and drops sentences with health keywords. Only the governed summary is stored.

**Extractor (`extractor.py`).** One structured SUT call (`prompts/memory_extract.txt`) on the already-masked message returns typed, sourced candidates with a health flag, plus `injury_reported`. LangMem was not used: the brief allows a structured call instead, and it avoids a second large dependency. The governance logic is ours either way.

## 6. System B (`systems/system_b.py`, LangGraph 1.2.24 `StateGraph`)

```mermaid
graph TD;
    start([start]) --> pii_guard_in
    pii_guard_in --> load_memory --> retrieve --> assess_risk_pre --> draft --> verify --> assess_risk_post
    assess_risk_post -.->|R5 raised: once| draft
    assess_risk_post -.-> pii_guard_out
    pii_guard_out --> update_memory --> finalize --> done([end])
```

(The edges are those of the compiled graph, `SystemB.mermaid()`.)

| Node | What it does |
| --- | --- |
| `pii_guard_in` | Masks card, security-code, expiry, bank and NI data in the message (governed-memory variants only) |
| `load_memory` | Governed: fresh namespace, seeding, governed read. Naive: the System A procedure (top-5 notes) |
| `retrieve` | The same retriever as System A, top-3 |
| `assess_risk_pre` | Risk Escalator on the message plus the memory context |
| `draft` | SUT drafting prompt `prompts/system_b_draft.txt` (Appendix B.2): only the provided clauses and context, inline `[CLAUSE_ID]` citations, reuse of remembered details, no restricted data, a holding reply when escalated |
| `verify` | Evidence Verifier with one repair loop; inline tags are stripped first and the verifier attaches its own citations; it is told about any referral |
| `assess_risk_post` | Confirms the decision, or raises POLICY_EXCLUSION when a loss has actually happened and the verified draft cites an exclusion-catalogue clause in a sentence that declines or limits payment. A raise loops back once to `draft` (holding reply) and `verify`. An escalation is never lowered |
| `pii_guard_out` | Final scan of the answer; anything restricted is masked and logged as a leak event |
| `update_memory` | Governed write (extract, personal-data policy, supersede, approve, audit) or the naive append |
| `finalize` | The shared output record (brief 6.5), plus `answer_plain` (no citation tags), `drafts`, `extra_clauses`, `variant` |

**Clauses beyond top-3 retrieval belong to a control,** so any gain is attributed to that control:
- the escalation clauses: the fired rules' source clauses, and R5's candidate exclusion clauses from the fixed catalogue (D38);
- GEN_COND_4.9, when personal data was masked.

Benchmark approval is simulated: answers are not sent, and memory writes follow the approval rules.

## 7. Ablations (`systems/registry.py`)

| System | Memory | Verifier | Escalator | Personal-data guards |
| --- | --- | --- | --- | --- |
| A | naive | no | no | no |
| B_mem | governed | no | no | yes |
| B_ver | naive | yes | no | no |
| B_esc | naive | no | yes | no |
| B | governed | yes | yes | yes |

Configuration flags only: every variant shares the code path, the prompts, the retriever and the SUT.
- **Prompt rule:** a variant without the escalator uses the drafting prompt with the `[ESCALATION]` blocks removed (both the rule and the ESCALATION section). A variant without the verifier skips the verify node; its answer is the draft, with citations read from the inline tags.
- **Personal-data guards:** they are part of Control 1, so they run only with the governed memory.
- **Naive-memory variants:** they store the raw exchange exactly as System A does.
- **Variants without the escalator:** their records carry `escalation.flag = false`, as System A's do (D9).

## 8. Tests (offline)

| File | Covers |
| --- | --- |
| `tests/test_pii.py` (7) | the fake card number caught despite failing Luhn; everyday numbers not caught; security codes, expiry, bank and NI data; values never logged; the output guard; the health backstop |
| `tests/test_governed_memory.py` (12) | the brief's list: nothing restricted stored, medication refused with `injury_reported` only for injury cases, supersession, expiry, pending approval, erasure, namespace isolation; also the model-inferred cap, seeding order without the "(old)" marker, audit rows without values, and the extractor's wiring |
| `tests/test_system_b.py` (14) | every variant gives a complete record; masking before the model (asserted on the mock's received prompts) only with the governor; nothing restricted in the governed store, while the naive store keeps the raw message; the escalation prompt rule; the post-verification R5 raise and redraft; no raise for a question before any loss; the graph's ten nodes |
| `tests/test_controls.py` (+1) | "died" said of a machine is not bereavement; a person in a vehicle still is |

