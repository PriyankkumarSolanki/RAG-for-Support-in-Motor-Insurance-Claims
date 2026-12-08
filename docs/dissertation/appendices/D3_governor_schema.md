# Appendix D3: Memory Governor record schema (`memory/governed_store.py`)

Entity row: id, customer_id, key, entity_type, label, value, source, confidence, created_at, expires_at, status, supersedes, approved_by.

Entity types: claim_ref, vehicle, policy_number, address, phone, email, contact_preference, claim_status, repairer, prior_claims, incident_fact, injury_reported, other.

Sources: customer_stated, document, system, prior_session, model_inferred.

Single-valued types (a new value supersedes the old): address, claim_ref, claim_status, contact_preference, email, injury_reported, phone, policy_number, prior_claims, repairer, vehicle.

Material types (pending handler approval): address, contact_preference, email, phone, policy_number.

Audit rows hold types and keys only, never values.

## Module notes

Control 1, part 2: the governed customer memory (brief 10.1; RQ2). Persistent SQLite, one row per entity.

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
