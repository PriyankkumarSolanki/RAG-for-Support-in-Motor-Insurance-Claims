# ClaimCheck progress log

A new session resumes from this file alone: read the latest entry, check `git status` and the latest commits, check the cost ledger and results folders, and never repeat a paid run that already completed.

**Standing state**
- **Specification:** v2.0, adopted 23 Nov 2026 (D63). Stop only for budget, tag-guard, or credit-limit stops.
- **Budget:** USD 25 hard limit. The ledger is the truth: `results/cost_ledger.csv`, summing `reported_cost_usd`, else `cost_usd`.
- **OpenRouter:** the key's limit counts total spend on the key. Before each paid step, check the key's remaining limit and the account credit.
- **Frozen:** A, B v1, ablations (`systems-frozen-v1`), evaluation instruments (`eval-frozen-v1`). v2 is built as new modules, prompts and flags (R16).
- **Confirmation set:** nobody opens individual records before `systems-frozen-v2` and `prereg-v2` (R17).

## 2026-11-23 · Phase A · state audit and reconciliation
Done:
- environment check: 215 tests pass, dataset SHA matches, tags present, `uv sync` clean;
- Phase 4 completeness table;
- Appendix B numbers reconciled (all match);
- provider check passed (no model or host change; prices current);
- D63 recorded (brief adopted, PD1 confirmations, credit).

Files: `docs/decisions.md` (D63), `reports/checkpoints/A_state.md`, `docs/progress.md`.

Tests: 215/215. Spend: USD 13.08 (Phase A under USD 0.001).

Next: Phase B, the blind review pack in `reports/review_pack/`.

Blockers: paid steps need Priyank's top-up (key limit about USD 26, account credit about USD 26).

## 2026-11-23 · Phase B · review pack (S1: ready for Priyank)
Done:
- `harness/review_pack.py` (sample, build, check, agree);
- sample committed before the sheets (76ab40f);
- pack built in `reports/review_pack/`: 40 answers, 402 claims, 164 key points, 20 keys, 40 audit scenarios;
- README and rubric;
- D64.

Files: `src/claimcheck/harness/review_pack.py`, `tests/test_review_pack.py`, `reports/review_pack/*`, `reports/checkpoints/B_review_pack.md`, `docs/decisions.md`, `pyproject.toml` and `uv.lock` (openpyxl).

Tests: 220/220. Spend: USD 13.08 (Phase B USD 0).

Next: Phase C (escalation errors, completeness, variance; failure-point check; RAGAS if budget allows), then E1 and E2.

Blockers: none. Phase D waits for the `_done` workbooks.

## 2026-11-23 · Phase C · v1 analysis completed (RAGAS deferred)
Done:
- C4 escalation errors (`reports/escalation_errors_v1.md`);
- C5 completeness (`reports/completeness_v1.md`; USD 0.06 of judge calls on B's and B_ver's first drafts, run ID `completeness-v1`);
- C6 variance (`reports/variance_v1.md`);
- C9 report banner ("provisional until Phase D");
- checkpoint C.

Files: `src/claimcheck/harness/{escalation_errors,completeness,variance}.py`, `src/claimcheck/harness/report.py`, tests, `reports/*_v1.*`, `reports/checkpoints/C_analysis.md`, results report.md.

Tests: 225/225. Spend: USD 13.14 (Phase C USD 0.06).

Next: E1 (generalise build_plan with --size/--seed; confirm plan of 100; then generation once credit is raised), E2 pre-registration.

Blockers: the key has USD 1.85 left. E1 generation needs Priyank's top-up (key limit about USD 26; account credit about USD 26).

## 2026-11-23 13:45 · Phases E1-E3 · confirmation plan and pipeline, pre-registration, v2 built (dev runs pending)
Done:
- **E1, confirmation set:** `build_plan --size 100 --seed 8005` (controlled rounding; every brief total met; the 200-slot plan unchanged); `data/confirm_plan.csv`; R17 guard in the harness and judge; `dataset/confirm_pipeline.py` (generation plus the automated 0B rules, counts only); validator `--plan` and `--no-plan`.
- **E1 generation:** started 13:21 in the background (`reports/confirm/run.log`). About 1 min and USD 0.008 per record; 9/100 at 13:44. Resumable: `uv run python -m claimcheck.dataset.confirm_pipeline run`.
- **E2:** `docs/preregistration_v2.md`, tagged `prereg-v2` (D65).
- **E3 code (B_v2):**
  - `memory/governed_v2.py` (C1, C2);
  - `controls/risk_v2.py` (C4, C6, C7);
  - `controls/verifier_v2.py` (C5);
  - `systems/system_b_v2.py` (C3, C5 questions, C4 post-check, C8);
  - prompts in `prompts/v2/`.
- **E3 data and scoring:** 17 dev fixtures (`data/dev_fixtures_v2.json`, Pass 1 clean with `--no-plan`); split `dev_v2` (`data/dev_v2.json`, 39 records); separate answer-key files (the judge merges them and refuses to redefine a v1 key).
- **R16 test:** v1 prompts, rules, signal and verifier code, System A, config, labelling rules and booklet are byte-identical to `systems-frozen-v1`; the judge prompts and keys to `eval-frozen-v1`.

Files: see commits d97cd43, 55e48eb, 62a721c (tag prereg-v2), 663b008.

Tests: 271/271. Spend: USD 13.25 (key usage; ledger close).

Next:
- **When the key is topped up:** answer keys for the fixtures; B v1 on the 17 fixtures (once); B_v2 iteration 1 on dev_v2 (2 runs); compare; at most 3 iterations; then freeze `systems-frozen-v2`.
- **Meanwhile, free work:** Phase F console (replay mode); Phase G (offline reproduction, README, CI); Phase H tools.

Blockers: the key has USD 1.78 left (limit 15), enough for E1 only. E3 dev runs (about USD 1.2) and E4 need the top-up Priyank is making (key limit and account credit about USD 26 each).

## 2026-11-23 14:50 · Phases E1, E5 prep, F, G, H tools · work done while generation runs
Done:
- **E1 pipeline:** parallel first generation (`--workers 4`) and atomic working-file writes. The first run was stopped safely at 12/100 (file checked intact) and resumed with 4 workers; about 1 record/min.
- **E5 analysis:** `harness/confirm_analysis.py`, written and tested before any confirmation output (per-scenario means, Holm families ADOPT / REPL / SEC, H1-H8, adoption rule, then `docs/final_model_decision.md`).
- **Phase F console:** `src/claimcheck/app/` (replay and live modes; five panels; LangGraph-interrupt handler review; approval writes approved memory; erasure). Checked in the browser: panels render and an approve decision completes. Screenshots wait for the final model (PD14).
- **Phase G:** `claimcheck.repro --offline` (78/78 artefacts rebuilt from saved outputs match; about 30 s); figures made byte-deterministic; README rewritten; CI workflow `.github/workflows/tests.yml`.
- **Phase H:** `claimcheck.writing.{check_numbers,wordcount,check_refs}` (.md and .docx); `docs/dissertation/outline.md`, `limitations.md` (drafts).

Tests: 284/284.

Next:
- confirmation pipeline: finish, then audit, regenerate, repair, export, `validate --full`, SHA, dataset card, tag `dataset-confirm-v1`;
- E3 dev runs once the key is topped up;
- fact-sheet generator; appendices; references verification; HANDBOOK v1.0 (after results).

Blockers: key limit still USD 15 (about USD 1 left after E1). E3 dev runs (about USD 1.2) and E4 confirmation runs (about USD 3.5-5) need the top-up.

## 2026-11-23 15:40 · E1 frozen; E3 iteration 1 done, iteration 2 running
Done:
- **E1:** confirmation set frozen (`data/confirm_100.json`, SHA a42be1b1..., tag `dataset-confirm-v1`, D66). 100/100 valid with exact counts; 9 disputed; USD 1.17.
- **E3 iteration 1:** B v1 and two B_v2 runs on dev_v2 (`docs/methodology/v2_dev_log.md`; USD 0.67). B_v2 beat B v1 on recall, over-escalation, leakage, memory and accuracy, but critical recall was 10/11: the reached glass cap was dropped because the SUT quoted the policy as evidence.
- **E3 iteration 2 changes (commit 13963d4):** the cap amount counts as evidence; a definition of serious illness; the scope of the breakdown exclusion; a remembered detail in holding replies.

Running: iteration 2 (two B_v2 runs), with review into `v2_dev_log.md`.

Credit: Priyank raised the key limit to USD 20 and is adding USD 3 of account credit for E4 at 3 repeats (check before E4).

Next: review iteration 2. If the stop rule is met, tag `systems-frozen-v2` and write `reports/checkpoints/E3_v2_frozen.md`; otherwise iteration 3 (the last). Then E4 (`bash scripts/e4_confirm.sh <run_id>`), after checking credit.

## 2026-11-23 15:50 · E3 frozen; E4 started
Done:
- **E3:** iteration 2 met the stop rule in both runs; v2 frozen, tag `systems-frozen-v2` (D67; checkpoint `reports/checkpoints/E3_v2_frozen.md`). Dev cost USD 1.14.

Done:
- **E4:** run `20261123-1547_ff008c2_confirm`: 900/900 records and 900/900 judge scores, 0 errors. Judging resumed after the key limit was raised to USD 25.
- **E5 (D70):** **final model B v1**.
  - B v2 failed condition 1: critical recall 1.000, 0.947, 0.947; it missed CNF_SCN_054 in repeats 2 and 3.
  - B v2 passed conditions 2-4; memory utilisation 0.926 vs 0.630, Holm p = 0.012.
  - H8 replicates: B v1 beats A on escalation recall, critical error rate and leakage.
  - Checkpoint `reports/checkpoints/E5_confirmation.md`; fact sheet regenerated.
- **D68:** no decision on partial judge scores.
- **D69:** B v2 vs A added as family V2A, descriptive only.

Spend: ledger USD 21.50 of 25; key limit USD 25 (about USD 3.5 left).

Next:
- **A9 (post hoc, D71):** done. Run `20261123-1839_dd61885_a9posthoc`: 200/200 records, 0 errors, USD 1.24. Report `posthoc_v2_report.md` in the run folder. Same pattern as the confirmation set: better memory and escalation recall, one critical miss. The miss, CLM_SCN_173, came from the wrong amount fed to the cap check. Reference only.
- **Phase F:** done. Console screenshots with B v1 (replay, dev seeds) are in `docs/dissertation/figures/ui_*.png`, with captions in `ui_captions.md`. Rebuild them with `scripts/console_screenshots.py` (Playwright through `uv run --with`; uv.lock unchanged). The console's launch port moved to 8511, because port 8501 is held by another local project.
- **Phase H (evidence pack):** in `docs/dissertation/`. Added `final_answers.md` (all numbers checked by check_numbers), `references.md`/`.bib` (12 cited works verified against Crossref, NeurIPS and OpenReview, plus 5 method references; Holm 1979 and two page ranges flagged for a hand check), the figures (fig1-fig10, 300 dpi PNG and SVG, `captions.md`) and the tables (T1-T8 in md, csv and docx; `writing/evidence_pack.py`). Updated limitations and the outline; rebuilt the appendices (both dataset cards, the final-model decision). Judge-scored rows wait for Phase D.
- **HANDBOOK 1.0 release candidate:** every Appendix A inconsistency fixed. New section 10B covers the review pack, the v1 analyses, the confirmation set, the pre-registration, v2, the decision, A9, the console, reproducibility and the evidence pack. Decision table D1-D71; final costs (USD 21.50) and test count (292). Sections 19-20 replaced by questions an examiner may ask. PDF rebuilt (50 pages). It becomes final once Phase D is added.
- **Correction (23 Nov):** A's text-detected escalation recall (D9) is 43/80 (0.5375), not near zero. Fixed in `final_answers.md` and the handbook, and added to the fact sheet.
- **Phase D (D72):** done without human labels. The review pack was not returned, so there are no answer-key corrections and no v1.1, and judge-scored numbers are reported as "judge-scored, not human-validated". Secondary evidence: cross-model judge agreement on the 40 review-pack answers, cache off. The main comparison is Mistral Large 3 (a family used nowhere else; 123 calls, USD 0.1404); the second is Qwen 3.8 27B (the generator model; 120 calls, USD 0.4684). Key-point kappa is 0.70 / 0.89; contradiction flags are unreliable. Report: `reports/judge_crossmodel.md`. Ledger: USD 22.108191 of 25 (27,876 API calls, 1,113 cache hits). Tests 299 pass; repro 81/81.
- **Release (23 Nov):** done.
  - **Checkpoint D:** `reports/checkpoints/D_v1_final.md`; tag `m5-results` (the annotation says the judge is not human-validated).
  - **HANDBOOK 1.0 final:** new section 10B.6 (Phase D), D72, the cost table, and the test and repro counts. The PDF build now keeps lists and nested lists intact.
  - **Clean clone** at `d7246e0`: 299 tests pass and 81/81 artefacts match, with no `.env` (`reports/clean_clone_check.md`); repeated at the `v1.0` commit before tagging.
  - **Release:** tag `v1.0`, with the archive `dist/claimcheck_submission.zip` (from `git archive v1.0`) and its SHA-256. Nothing pushed.
- **Left for Priyank:** check the three flagged references; write the dissertation (R13); optionally return the review pack; decide whether to push.
- **After v1.0 (2026-11-24), D73:** the handler console was restyled (presentation only): `.streamlit/config.toml`, `src/claimcheck/app/theme.css`, `src/claimcheck/app/ui.py`. 305 tests pass; 81/81 artefacts match. The console screenshots `ui_*.png` were regenerated in the new look (same run, seeds and captions). The `v1.0` tag and the archive keep the old look.
- **D74 (2026-11-24):** the console was restyled again from a second design file (white canvas, one blue accent, dark hero with stacked summary cards, mono numbers); it replaces the D73 look. 306 tests pass; 81/81 artefacts match; the `ui_*.png` screenshots were regenerated.
- **2026-11-25, supervisor-meeting material:** `docs/presentation/` holds the explanation deck (`ClaimCheck_deck.pdf`, 22 slides, from `deck.html`), its slide text and speaker notes (`ClaimCheck_deck.md`), and a zero-to-production walkthrough (`ZERO_TO_PRODUCTION.md` and `.pdf`). Built by `scripts/build_presentation.py`; every number is taken from the fact sheet, the final report or the dataset card (`check_numbers`: 175 of 198 matched, the rest are identifiers, versions or README counts; 2.6 s is the rounded 2,560 ms). No code, result or frozen file changed.
