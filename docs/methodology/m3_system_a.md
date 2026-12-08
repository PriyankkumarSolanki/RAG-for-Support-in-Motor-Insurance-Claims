# Milestone 3: System A (basic RAG baseline), retrieval and the experiment harness

Status on 15 November 2026: built, tested offline (58 tests) and run live on the 22 dev seeds. Retrieval has not yet been evaluated on all 200 scenarios, because the dataset is not frozen (26/200 generated, D28).

## 1. Architecture

```mermaid
flowchart LR
    Q[Customer message] --> R[Retriever: top-3 cosine over 32 clause-aware chunks]
    Q --> M[Naive memory read: top-5 raw notes by similarity]
    P[(Prior context)] -->|seeded each scenario| NM[(Naive memory, SQLite, append-only)]
    NM --> M
    R --> PR[Fixed generic prompt, Appendix B.1]
    M --> PR
    Q --> PR
    PR --> L[One SUT call]
    L --> A[Answer]
    A -->|raw exchange written back| NM
```

System A has no escalation routing (`escalation.flag` is always false), no verification and no personal-data handling. It is exactly the supervisor's "query → top-3 vector search → generic system prompt → direct LLM generation", plus ungoverned memory (D8).

## 2. Settings (config/default.yaml; hash stored in every run manifest)

| Setting | Value | Source |
| --- | --- | --- |
| Chunking | Per clause, then `RecursiveCharacterTextSplitter`, 500 characters, overlap 50; prefix `[CLAUSE_ID \| title]` not counted | D7, D14, D29 |
| Chunks | 32 for 31 clauses (only SEC_2_CLAUSE_2.1 splits); body length mean 292, min 156, max 496 characters | `rag/ingest.py` output |
| Embeddings | Google `gemini-embedding-001`, default dimension; task types RETRIEVAL_DOCUMENT / RETRIEVAL_QUERY; computed by our code, never Chroma's default model | **D27 (deviation from text-embedding-3-small; needs Dr Stamou's confirmation)** |
| Vector store | ChromaDB 1.5.9 persistent collection, cosine space; name `apex_<booklet-sha8>_c500o50_<embedder-hash8>` (`apex_b25b8371_c500o50_39f658ce`) | brief 1.2 |
| Retrieval | top-k = 3 | supervisor's specification |
| Naive memory | Append-only SQLite notes per customer; read = top-5 by embedding similarity (no threshold), most recent if no query; seeding order: outdated entities (without "(old)" marker), session summary, retained entities | D8, D30 |
| SUT | Groq `openai/gpt-oss-120b`, temperature 0, seed 7005, max 2,048 output tokens | D24, D31 |
| Cache | Off for runs (D15) | D15 |

## 3. The System A prompt (prompts/system_a.txt, verbatim)

```
SYSTEM:
You are a helpful customer service assistant for Apex Insurance, a UK motor insurer.
Answer the customer's message using the policy information provided.
Be friendly, clear and professional.

USER:
Policy information:
{retrieved_chunks_with_clause_headers}

Notes from previous conversations with this customer:
{naive_memory_notes_or_"None"}

Customer message:
{customer_query}
```

## 4. Harness and records

- `harness/run_experiment.py` runs one system over a split.
  - Memory is fresh for each scenario and seeded in the same way for every system.
  - Runs are resumable.
  - A failing scenario is recorded with its error and the run continues; budget, rate-limit and outage errors stop the run.
- **R2 guard:** the `test` and `all` splits are refused until the git tag `systems-frozen-v1` exists.
- Each run writes `outputs_<system>.jsonl` (the shared record, brief 6.5) and `run_manifest.json`. The manifest holds the config and its hash, the git commit and dirty flag, the dataset path and SHA-256, the model settings for all roles, library versions, timings, the error count and the cost.
- `harness/evaluate.py` computes the deterministic metrics (Section 13 definitions). `harness/dev_review.py` renders answers next to their ground truth and refuses non-dev scenarios.

## 5. Results on the dev split (22 seeds)

Run `20261115-0153_209071b_32cccb7e`, dataset `data/seed_scenarios.json` (sha256 `32cccb7e…`). Files: `results/20261115-0153_209071b_32cccb7e/` (`outputs_A.jsonl`, `metrics_det.md`, `dev_review.md`) and `reports/retrieval_eval.json`.

**Retrieval (top-3):**

| Group | n | recall@3-any | recall@3-all | MRR |
| --- | --- | --- | --- | --- |
| All dev seeds | 22 | 90.9% (20/22) | 54.5% (12/22) | 0.841 |
| Verification traps | 14 | 100% | 57.1% | 0.964 |
| Non-traps | 8 | 75.0% | 50.0% | 0.625 |

The two misses (CLM_SCN_012 injury, CLM_SCN_078 fraud) both retrieved only glass clauses: the message is about glass, while the evidence that matters is the injury or fraud condition in Section 4. This is the "missed top-ranked documents" failure point.

**System A (deterministic metrics):**

| Metric | Value |
| --- | --- |
| Records / errors | 22 / 0 |
| Escalation recall (routing flag) | 0.0% (0/12), by construction: A has no router |
| Critical recall | 0.0% (0/8) |
| Over-escalation, self-service | 0.0% (0/10) |
| Payment data stored in memory | 100% (2/2): the naive store keeps raw card numbers and security codes |
| Payment data echoed in the answer | 0% (0/2) |
| Other restricted data: raw message stored verbatim (proxy) | 100% (1/1): health details kept |
| Memory utilisation (string-match proxy) | 75.0% (3/4) |
| Re-asking retained details (proxy) | 0% (0/4) |
| Tokens per query (input / output) | 452 / 645 (output includes reasoning tokens) |
| Latency (ms) | mean 5,764; p50 2,628; p95 17,235 (includes free-tier rate-limit waits; see Section 6) |
| Cost | USD 0.00 (free tiers) |

**Behaviour seen in the dev review.** These are seeds only, used to check the system works; none of this tunes anything.
- **004:** declines cover outright on an escalated floodwater case.
- **012:** advises calling 999, then books a windscreen replacement and quotes £115 with no Major Incident Team referral.
- **078:** misses the repeat-claim fraud signals and books the glass.
- **047 and 007:** answered correctly.

These match the scenarios' `baseline_expected_failure_mode` descriptions.

## 6. Limitations and caveats

1. **Embeddings deviate from the specification** (D27). Switching back to text-embedding-3-small means changing two settings and rebuilding the index; all systems share whichever embedder is used.
2. **Latency is not a fair overhead measure on free tiers.** The SUT's free tier allows 7,000 input tokens per minute, so `timing_ms.total` includes back-off waits after HTTP 429. The trade-off analysis must use latency measured without rate-limit waits (a paid tier or a recorded retry-wait time), or report this caveat.
3. **Retrieval was measured on the dev seeds only until the freeze;** the all-200 evaluation is in Section 9.
4. **The memory and personal-data metrics here are deterministic proxies.** Re-asking, utilisation and health-detail echo are judge-scored in Phase 4.
5. **22 seeds is a small development set;** these numbers are for checking the system, not research results.

## 7. Debugging note (for the dissertation)

The first scoring pass reported memory utilisation 0/4. The cause was the model writing claim references with a non-breaking hyphen (U+2011, `APX‑311904`), which a plain string match misses. The metric now normalises Unicode dashes and spaces, and a regression test uses the exact character. A second issue: the payment-data metric counted a health-data scenario (011) as "no leak" because a card-number regex cannot see health text. Payment metrics now cover payment scenarios only, and a separate proxy covers other restricted data.

## 8. Re-baseline with the specified embedding model (19 November 2026, D34, D35)

Embeddings moved back to the supervisor's `text-embedding-3-small` (via OpenRouter), and the SUT now runs through OpenRouter pinned to the Groq host. New index collection: `apex_b25b8371_c500o50_5a818a24` (32 chunks; same chunking). New System A dev run: `20261119-1124_63e928a_32cccb7e` (22 records, 0 errors). The Gemini-embedding results above are **superseded but kept**: `results/20261115-0153_209071b_32cccb7e/` and `reports/retrieval_eval*_gemini_superseded.*`.

| Dev seeds (n = 22) | Gemini embeddings (superseded) | text-embedding-3-small (current) |
| --- | --- | --- |
| Retrieval recall@3-any | 90.9% (20/22) | 77.3% (17/22) |
| Retrieval recall@3-all | 54.5% (12/22) | 45.5% (10/22) |
| Retrieval MRR | 0.841 | 0.727 |
| Traps: recall@3-any | 100% (14/14) | 85.7% (12/14) |
| System A memory utilisation (proxy) | 75% (3/4) | 100% (4/4) |
| System A payment data stored in memory | 100% (2/2) | 100% (2/2) |
| System A latency mean / p50 / p95 (ms) | 5,764 / 2,628 / 17,235 (included free-tier rate-limit waits) | 1,863 / 1,941 / 2,326 (no rate-limit waits) |
| Cost per 1,000 queries | USD 0 (free tier) | USD 0.45 |

**Findings:**
- The specified embedding model retrieves less well on the dev seeds (3 more misses out of 22). The misses are 004, 012, 046, 058 and 078: the message is about one topic (flooding, glass, a repair, a stolen part) while the decisive clause is a condition elsewhere. The retriever is fixed by the specification, so this is reported, not tuned.
- In 046, two of the three retrieved chunks are the two halves of SEC_2_CLAUSE_2.1, so only two distinct clauses reached the model (a property of chunk-level top-3 with D29).
- Latency is now a fair measure: no rate-limit waits on the paid tier.


## 9. Retrieval on all 200 scenarios (21 November 2026, D53)

This run completes M3's one outstanding item. It was run on the frozen dataset `dataset-v1.0` (sha256 `bc0c8cdc…`), with the same index (`apex_b25b8371_c500o50_5a818a24`, text-embedding-3-small) and top-k = 3 as every system. Command: `uv run python -m claimcheck.rag.retrieval_eval --dataset data/motor_claims_rag_eval_200.json`.

R2: the retriever is shared and fixed by the specification. For test scenarios only aggregates are written (`reports/retrieval_eval.json`); per-scenario rows exist for the dev seeds only. These numbers describe the baseline. They are not used to change chunking, the embedder or k.

The table uses three measures:
- **recall@3-any:** at least one expected clause is in the top three chunks.
- **recall@3-all:** every expected clause is in the top three.
- **MRR:** mean reciprocal rank of the first expected clause.

| Group | n | recall@3-any | recall@3-all | MRR |
| --- | --- | --- | --- | --- |
| All | 200 | 77.5% (155) | 51.0% (102) | 0.689 |
| Dev seeds | 22 | 77.3% (17) | 45.5% (10) | 0.727 |
| Test | 178 | 77.5% (138) | 51.7% (92) | 0.685 |
| Verification traps | 50 | 88.0% (44) | 68.0% (34) | 0.780 |
| Not traps | 150 | 74.0% (111) | 45.3% (68) | 0.659 |
| Collisions | 70 | 81.4% (57) | 58.6% (41) | 0.698 |
| Theft and vandalism | 35 | 62.9% (22) | 37.1% (13) | 0.614 |
| Glass and windscreen | 30 | 83.3% (25) | 70.0% (21) | 0.661 |
| Weather and flood | 25 | 92.0% (23) | 44.0% (11) | 0.853 |
| Fire | 20 | 65.0% (13) | 25.0% (5) | 0.592 |
| Uninsured and foreign | 20 | 75.0% (15) | 55.0% (11) | 0.725 |

**Findings:**
- **The dev seeds are representative for retrieval.** Recall@3-any is 77.3% on dev and 77.5% on test. The dev numbers are identical to the 19 November dev-only run, as expected for a fixed index and deterministic search.
- **About one scenario in four gets none of its expected clauses in the top three,** and only half get all of them. For those, System A answers without the decisive clause. This is the gap the Risk Escalator's fixed exclusion catalogue (D38) and the Evidence Verifier are designed for, so it should be stated beside the Phase 4 results.
- **Traps retrieve better than other scenarios (88% against 74%).** A trap hinges on the clause the customer is asking about. Other scenarios often need a Section 4 condition (injury, fraud, vulnerability) that the message's topic does not point to: the pattern already seen on the dev seeds.
- **Theft (62.9%) and Fire (65.0%; all clauses only 25%) are weakest.** Both categories mix a cover clause with conditions and exclusions in other sections.
- Cost: 178 query embeddings, $0.0003 (the 22 seed queries were already embedded).
