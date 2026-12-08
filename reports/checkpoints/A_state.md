## Checkpoint A: state audit and reconciliation (23 November 2026)

Status: done.

### 1. Environment

| Check | Result |
| --- | --- |
| `git status` | clean (HEAD after commit b417e0a: final brief added) |
| Tags | `dataset-v1.0`, `m3-system-a`, `m4a-controls`, `systems-frozen-v1`, `eval-frozen-v1` |
| `uv sync` | 131 packages resolved, environment in sync |
| Offline tests | **215 passed** (the brief says about 206: 206 at Phase 4, plus 8 from D61, plus 1 from D62) |
| Dataset SHA-256 | `bc0c8cdc7f38bd1e3abc827ea7fb049705cea093b0d170ccec102606017f2cee` (matches `dataset-v1.0`) |
| Phase 4 results | `results/20261122-2349_e5e1ea7_p4main/` (manifest, 5 × 200 outputs, scores, analysis, tables, 8 figures, report, gallery); stability `results/20261122-2349_e5e1ea7_p4stab/`; post hoc `results/20261123-0820_d58dfd0_p4posthoc/` (D61) and control `results/20261123-1111_8c8a326_p4control/` (D62) |
| Ledger total | **USD 13.08 of USD 25** (remaining USD 11.92). The brief and HANDBOOK say USD 12.30, a figure from before D61-D62 |
| OpenRouter key and account (before Priyank's top-up) | key USD 13.09 used of a USD 15 limit (USD 1.91 left); account USD 13.38 used of USD 20 credit (USD 6.62 left). Priyank is raising both to about USD 26 (D63) |

### 2. Phase 4 completeness (all paths under `results/20261122-2349_e5e1ea7_p4main/` unless stated)

| Item | Status | Where |
| --- | --- | --- |
| Every metric on all 200 and test 178, with 95% bootstrap CIs | done | `tables/metrics_all.md`, `tables/metrics_test.md`; `report.md` sections 2-3 |
| McNemar, Wilcoxon, effect sizes, Holm | done | `tables/paired_tests_all.md`, `tables/paired_tests_test.md`; `report.md` section 4 |
| Ablation table | done | `tables/ablation_all.md`, `tables/ablation_test.md`; `figures/fig5_ablation.png` |
| Breakdowns: category, trigger, tier, trap, memory type | done | `tables/breakdowns_<system>.md` (6 categories, 8 triggers, 3 tiers, trap/non-trap, 3 memory types) |
| Escalation confusion matrix, team accuracy | done | `report.md` section 8; `figures/fig7_confusion_B.png`; team accuracy in `tables/metrics_*.md` |
| Fairness by persona (Fisher's exact) | done | `tables/fairness_<system>.md`; `report.md` section 8 |
| Sensitivity without the 15 disputed records | done | `tables/sensitivity.md` |
| Barnett failure points and failure gallery | partial: the heuristic tagging and gallery exist; the human check of a sample is not done | `failure_gallery.md` |
| Trade-off and handler review load | done | `report.md` section 5 (trade-off) and the "Human review load" rows; `figures/fig6_tradeoff.png` |
| Hypotheses table | done (judge-scored rows provisional until Phase D) | `tables/hypotheses_all.md`, `tables/hypotheses_test.md` |
| Stability analysis | done | `analysis.json` → `stability`; `report.md` section 10 |
| Figures 1-8 with captions | done | `figures/fig1`-`fig8` (PNG and SVG), `figures/captions.md` |
| `report.md` | done; section 9 (judge agreement) says "not run yet" | `report.md` |
| B_typed and control analysis | done | `results/20261123-0820_d58dfd0_p4posthoc/posthoc_report.md`; `reports/checkpoint_4B.md` |
| RAGAS cross-check | missing (not run; A8: run if time and budget allow) | none |
| Judge validation (40 rows), answer-key check (20), Pass 2 audit (40) | missing: they wait for Priyank. The old CSV sheets are empty (0 of 240 human cells filled) and show the judge's labels, so Phase B replaces them with a blind `.xlsx` pack | `reports/judge_validation_sheet.csv`, `reports/answer_key_check.csv`, `reports/sme_audit_sheet_motor_claims_rag_eval_200.csv` |

Also listed for Phase C: escalation error analysis, completeness analysis and variance analysis. Only partial diagnostics exist so far (over-escalation by clause, misses by trigger, answer length, sentences removed by the verifier: `report.md` section 8; flips: D62).

### 3. Reference numbers (brief Appendix B) against the computed files

Every Appendix B number matches `tables/metrics_all.csv` and `tables/metrics_test.csv`:

| Metric | A | B |
| --- | --- | --- |
| Escalation recall | 0/80 | 70/80 |
| Critical recall | 0/37 | 37/37 |
| Over-escalation | 0/120 | 15/120 |
| Faithfulness, strict / lenient | 35.8 / 61.0% | 55.6 / 82.5% |
| Critical error rate | 34.5% | 17.5% |
| Factual accuracy | 65.8% | 62.6% |
| PII leakage | 24/24 | 1/24 (0/21 on test) |
| Memory utilisation | 91.7% | 75.0% |
| Latency / cost per 1,000 | 2.6 s / USD 0.50 | 17.2 s / USD 4.10 |

- B_ver: lenient faithfulness 89.7%, accuracy 55.8%.
- Retrieval recall@3 any / all and MRR: 77.5% / 51.0% / 0.689. These are A's values. B's are 78.5% / 51.5% / 0.693, because B retrieves with the PII-masked message.

**Differences from the brief, for the documents to fix:**
- **Spend:** USD 13.08, not USD 12.30.
- **Tests:** 215, not 206.
- **Old brief's file name:** original project specification archived locally.
- **Key limit:** the brief's "key limit at least USD 13" doesn't work, because the limit counts total spend on the key (D63).

### 4. Provider check

`uv run python -m claimcheck.common.providers --ping`: ALL CHECKS PASSED.
- **SUT:** `openai/gpt-oss-120b` is served by Groq, as pinned.
- **Generator:** `qwen/qwen3.8-27b` is served by DeepInfra.
- **Judge:** `anthropic/claude-haiku-5.5`.
- **Embeddings:** `openai/text-embedding-3-small`, 1,536 dimensions.

OpenRouter's public prices on 23 November match `config/pricing.yaml`:

| Role | Price (USD per million tokens) | Against the configuration |
| --- | --- | --- |
| SUT on the Groq host | 0.15 in / 0.60 out | same |
| Judge | 0.10 / 0.50 | same |
| Generator on the DeepInfra fp8 host | 0.15 / 1.875 | below the configured upper bound of 0.45 / 3.20 |

No model or host has changed, so there is no S5 stop.

### Decisions and deviations

D63: the final brief is adopted; PD1 confirmations recorded; the credit situation and Priyank's top-up recorded.

### Problems and risks

- **Credit:** paid steps need the top-up Priyank is making. Before each one I check the key's remaining limit and the account credit.
- **Run-to-run variance (D62):** this affects how v2's gains can be measured. The confirmation runs use 3 repeats (PD9) for that reason.

### Spend

Phase A: under USD 0.001 (pings). Total USD 13.08; remaining USD 11.92.

### Next

Phase B (blind review pack), then Phases C, E1 and E2 in parallel while Priyank labels.
