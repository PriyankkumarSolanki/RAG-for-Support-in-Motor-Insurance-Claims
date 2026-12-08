# ClaimCheck

**Evaluating Retrieval-Augmented Generation with Evidence Verification for Reliable Decision Support in Motor Insurance Claims.** MSc Data Science dissertation project, Coventry University (7005SCN).

ClaimCheck compares two assistants for UK motor-claims handlers:
- **System A:** basic RAG.
- **System B:** RAG with three controls: a Memory Governor, an Evidence Verifier and a Risk Escalator.

The comparison runs on a 200-scenario fictional benchmark. ClaimCheck v2 (`B_v2`) is built from the v1 error analysis and tested on a fresh 100-scenario confirmation set under a pre-registered rule.

**Result:**
- B v1 beats basic RAG on escalation, critical errors and restricted-data leakage, and this replicates on the confirmation set.
- It is not more complete, and it costs about 7 times the latency.
- **The final model is B v1** (`docs/final_model_decision.md`). v2 improved memory but missed a critical case in 2 of 3 repeats.
- Summary: `reports/FINAL_REPORT.md`.

> Research prototype. Fictional policy and data. Not insurance advice.

## Quick start (no API key needed)

```bash
uv sync                                          # Python 3.12, dependencies pinned by uv.lock
uv run pytest                                    # offline tests: 306 pass in about 15 s
uv run python -m claimcheck.repro --offline      # rebuild every metric, table, figure and report; about 30 s
uv run streamlit run src/claimcheck/app/streamlit_app.py   # handler console, replay mode
```

**Expected output of the reproduction:** `81 of 81 artefacts match; report: reports/repro_check.md`.
- It copies the saved model outputs and judge scores into a temporary folder.
- It recomputes the deterministic scores, analysis, tables, the 8 figures, `report.md`, the failure gallery, the post-hoc comparison, the Phase C analyses and the cross-model judge agreement.
- It compares each file with the committed one.

**Release:** tag `v1.0` (results tag `m5-results`); nothing is pushed.
- **Clean-clone check:** a fresh clone with no `.env` passes the same three steps (`reports/clean_clone_check.md`).
- **Submission archive:** `dist/claimcheck_submission.zip`, built with `git archive --format=zip v1.0` so it holds exactly the committed files. Its SHA-256 is in `dist/claimcheck_submission.zip.sha256`. `dist/` is not committed.

The console's replay mode shows saved outputs for any scenario without calling a model. Confirmation-set records stay hidden until the v2 freeze (R17).

## Results and documents

| What | Where |
| --- | --- |
| Main results (5 systems × 200 scenarios) | `results/20261122-2349_e5e1ea7_p4main/report.md`, `tables/`, `figures/` |
| Stability runs (A and B, 40 scenarios × 3) | `results/20261122-2349_e5e1ea7_p4stab/` |
| Post-hoc variant B_typed and its control (D61, D62) | `results/20261123-0820_d58dfd0_p4posthoc/posthoc_report.md` |
| Confirmation set: A, B v1, B v2 × 3 repeats (replication and final-model decision) | `results/20261123-1547_ff008c2_confirm/report.md`, `docs/final_model_decision.md` |
| B v2 on the original 200 (post hoc, A9) | `results/20261123-1839_dd61885_a9posthoc/posthoc_v2_report.md` |
| Judge agreement: cross-model, secondary (D72) | `reports/judge_crossmodel.md` |
| Final report | `reports/FINAL_REPORT.md` |
| Dissertation evidence pack (fact sheet, final answers, figures, tables, references, appendices, checking tools) | `docs/dissertation/` |
| v1 error analyses (escalation errors, completeness, variance) | `reports/escalation_errors_v1.md`, `reports/completeness_v1.md`, `reports/variance_v1.md` |
| Phase checkpoints and progress | `reports/checkpoints/`, `docs/progress.md` |
| Every decision, with reasons | `docs/decisions.md` |
| Specification | `docs/decisions.md` (decisions D1–D74) |
| Pre-registration for v2 | `docs/preregistration_v2.md` (tag `prereg-v2`) |
| Dataset card | `docs/dataset_card.md` |
| Project handbook | `HANDBOOK.md` |

## Repository layout

| Path | Contents |
| --- | --- |
| `policy/apex_policy_v4_2.md` | the fictional Apex policy booklet: 31 clauses with fixed IDs, the RAG corpus |
| `data/` | sampling plans; seeds; `motor_claims_rag_eval_200.json` (tag `dataset-v1.0`); answer keys; dev fixtures and the confirmation set |
| `src/claimcheck/dataset/` | schema, plan, generation, Pass 1 validation, label audit, answer triage and repair, confirmation pipeline |
| `src/claimcheck/rag/` | clause-aware ingestion (Chroma), retriever, retrieval evaluation |
| `src/claimcheck/memory/` | naive memory (A), governed memory (B), PII masking, v2 typed memory |
| `src/claimcheck/controls/` | Evidence Verifier, Risk Escalator (signals + rules), v2 versions |
| `src/claimcheck/systems/` | System A, System B (LangGraph) and ablations, `B_v2` |
| `src/claimcheck/harness/` | runs, scoring, judges, statistics, analysis, figures, report, review pack, error analyses |
| `src/claimcheck/app/` | the handler console (theme: `.streamlit/config.toml`, `theme.css`, `ui.py`; D74) |
| `prompts/` | every prompt (v1, `v2/`, `judges/`) |
| `tests/` | offline tests (mock model, fake embeddings) |

## Running with an API key (paid calls)

All model roles go through OpenRouter (D34-D37). Copy `.env.example` to `.env` and set `OPENROUTER_API_KEY`. Keys are only ever read from `.env`; they are never printed or logged. Every call is recorded in `results/cost_ledger.csv` (no content), and calls stop before `MAX_SPEND_USD` would be exceeded.

```bash
uv run python -m claimcheck.common.providers --ping                         # pre-flight: models, host pin, prices (under USD 0.001)
uv run python -m claimcheck.rag.ingest                                       # build the clause-aware index (embeddings, under USD 0.01)
uv run python -m claimcheck.harness.run_experiment --system B --split dev   # System B on the 22 dev seeds (about 8 min, about USD 0.10)
uv run python -m claimcheck.harness.evaluate results/<run_id>               # deterministic metrics (offline)
uv run python -m claimcheck.harness.judges score results/<run_id>          # judge scoring (about USD 0.002 per answer)
uv run python -m claimcheck.harness.analysis results/<run_id>              # metrics, CIs, tests, tables (offline)
```

**Splits:** `dev` (22 seeds) and `dev_v2` (seeds + 17 v2 fixtures) are always allowed. `test` and `all` need `systems-frozen-v1`. `confirm` needs both `systems-frozen-v2` and `prereg-v2`.

## Models, hosts and versions

| Role | Model | Routing | Price (USD per million tokens, in / out) |
| --- | --- | --- | --- |
| System under test | `openai/gpt-oss-120b` | pinned to Groq, no fallbacks; temperature 0, seed 7005, 2,048 output tokens | 0.15 / 0.60 |
| Generator | `qwen/qwen3.8-27b` | pinned to DeepInfra fp8; reasoning effort medium, 16,000 tokens | 0.15 / 1.875 |
| Judge | `anthropic/claude-haiku-5.5` | any host | 0.10 / 0.50 |
| Embeddings | `openai/text-embedding-3-small` | OpenRouter | 0.02 |
| Second judge, cross-model check only (D72) | `mistralai/mistral-large-2512` | pinned to Mistral (zdr), no fallbacks; temperature 0, seed 7005; cache off | 0.50 / 1.50 |
| Second judge, cross-model check only (D72; the generator model) | `qwen/qwen3.8-27b` | as the generator | as the generator |

**Main libraries** (pinned in `uv.lock`):

| Library | Version |
| --- | --- |
| Python | 3.12 |
| pydantic | 2.14 |
| chromadb | 1.5.9 |
| langgraph | 1.2.24 |
| openai | 3.46 |
| streamlit | 1.67.0 |
| openpyxl | 3.1.5 |

**Cost:**
- Every call is in `results/cost_ledger.csv`, with the total spend against the USD 25 budget (USD 22.11 after D72: 27,876 API calls and 1,113 cache hits; the breakdown by phase is in HANDBOOK section 12).
- Running System B costs about USD 4.10 per 1,000 answers, plus judging at about USD 0.002 per answer.

## Rules this repository follows

| Rule | What it means here |
| --- | --- |
| R1 | No result is typed in by hand: every number comes from logged outputs |
| R2, R17 | No tuning on test or confirmation data, enforced by git tags and code guards |
| R3 | Datasets are frozen by SHA-256 |
| R5 | The generator and the judge are never the system under test |
| R6 | Fictional data only |
| R16 | v1 files are byte-identical to `systems-frozen-v1`, checked by a test |

Decisions and deviations are in `docs/decisions.md`.
