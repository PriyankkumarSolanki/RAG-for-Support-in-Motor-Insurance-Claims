# Dataset card: ClaimCheck motor-claims RAG evaluation set, v1.0

| | |
| --- | --- |
| File | `data/motor_claims_rag_eval_200.json` (200 records, JSON array, sorted by `scenario_id`) |
| SHA-256 | `bc0c8cdc7f38bd1e3abc827ea7fb049705cea093b0d170ccec102606017f2cee` |
| Version | v1.0, exported and tagged `dataset-v1.0` on 21 November 2026 (commit d0d7bf3) |
| Policy source | `policy/apex_policy_v4_2.md`: the fictional Apex Insurance motor policy booklet, 31 clauses with fixed IDs (Section 5 not used, D3) |
| Author | Priyankkumar Solanki (MSc dissertation, Coventry University 7005SCN; supervisor Dr Katerina Stamou) |
| Status | Pass 1 (automatic validation) complete; Pass 2 (expert review of a 40-record sample) pending at Checkpoint 0C |

## 1. Purpose

The set tests whether a retrieval-augmented claims assistant answers fictional UK motor-insurance customers correctly, cites the right policy clauses, escalates the cases that need a human team, and uses or withholds remembered customer details correctly. It supports the dissertation's comparison of System A (basic RAG with naive memory) with System B (governed memory, evidence verification and risk-based escalation).

**Intended use:** offline evaluation of claims-assistant prototypes against the Apex booklet. **Not for:** training models, legal or underwriting decisions, or any claim about real insurers, customers or products. Every person, insurer, registration and claim reference is fictional.

## 2. Composition

| | Count |
| --- | --- |
| Records | 200: 22 hand-written seeds (dev split) + 178 generated (test split), D11 |
| Escalation / self-service | 80 / 120 |
| Escalation triggers | bodily injury 15, policy exclusion 15, suspected fraud 12, coverage-limit breach 11, disputed liability 10, vulnerable customer 10, complaint or Ombudsman 7 |
| Risk levels | low/none 120, high-immediate 37, critical-regulatory 22, medium-review 21 |
| Claim categories | collisions 70, theft and vandalism 35, glass and windscreen 30, weather and flood 25, fire 20, uninsured and foreign third parties 20 |
| Complexity tiers | complex/adversarial 94, simple 63, intermediate 43 |
| Memory | utilisation 36 (12 of them knowledge-update cases with a superseded fact, D10), governance 24 (restricted personal data that must not be stored), none 140 |
| Verification traps | 50 (15 escalated, 35 self-service), 19 trap themes |
| Evidence | 29 of the 31 clauses cited at least once; 2.06 evidence excerpts per record on average, each a verbatim sentence of its clause |
| Diversity | 14 personas, 36 sub-types, 0 near-duplicate query pairs (Jaccard >= 0.6); largest share of one query opening 3.5%, of one answer opening 9% |
| Length (words) | query median 72 (32-120); answer median 106 (44-170); seed answers median 70, generated answers median 112 |

Each record has 11 fields: `scenario_id`, `claim_category`, `complexity_tier`, `customer_profile`, `customer_query`, `prior_context` (prior session, summary, retained, restricted and outdated entities), `expected_evidence` (clause ID, section name, verbatim excerpt), `escalation_rule` (whether to escalate, trigger, risk level, team, rationale), `ground_truth_answer` (the reply a claims handler would approve and send, D2), `baseline_expected_failure_mode` and `control_tags`. The schema is `src/claimcheck/dataset/schema.py`.

## 3. How it was made

1. **Sampling plan.** `build_plan.py` fixes every slot (category, sub-type, persona, escalation label, trigger, memory requirement, trap theme, key clauses, tier, knowledge-update flag) with seed 7005; the original 14 columns are checked by md5. Labels come from the plan, not from the generator.
2. **Seeds.** 22 records written by hand and approved by Priyank; they are the only data used to develop the systems (R2).
3. **Generation.** One record per slot from `qwen/qwen3.8-27b` (the generator; never the system under test, R5), given the whole booklet, the schema, the labelling rules (`docs/labelling_rules.md`), two seed examples and the slot brief. Each candidate must pass the Pass 1 checks; failures go back with the errors, up to 3 attempts (current versions: 139 first-try, 27 second, 12 third).
4. **Settings history** (each record passes the same checks; the setting a record was made with is in `reports/generation_log.jsonl`):

   | Current versions | Setting |
   | --- | --- |
   | 2 (CLM_SCN_006, 050) | 9 November, early set-up before OpenRouter |
   | 41 | 19 November, first OpenRouter pass: hosts' default reasoning, mixed hosts, 4,000-token cap (D40) |
   | 52 | 19 November, DeepInfra fp8, reasoning effort medium, 16,000 tokens (D43-D44), replacing a no-reasoning batch (D41-D42) |
   | 83 | 20 November, regenerated with the D43 settings after the first label audit (D46-D47) |
   | 43 of the above | 20 November, `ground_truth_answer` rewritten once by the generator because it stated an unsupported policy fact; scenario, labels and evidence unchanged (D48-D49) |

5. **Quality control** (Section 4).

Construction cost (OpenRouter's reported costs in `results/cost_ledger.csv`): generation $5.54 (of which about $3.77 was lost to truncated replies in the first pass, D40), label audit $0.51, answer triage $0.12, answer repair $0.14; about $6.31 in all.

## 4. Quality control

**Pass 1, automatic** (`validate.py --full`): schema, verbatim evidence and section names, field lengths, token budget, agreement with the plan slot, escalation consistency, memory and knowledge-update rules, near-duplicates, and exact distribution targets. Result: **200/200 pass, 0 errors, 0 warnings, every count exact.**

**Label audit by a judge model** (`anthropic/claude-haiku-5.5`, a third model family): each generated record against the labelling rules and its slot, for six flag types. Three rounds (D44-D49):

| Measure | First audit (D44) | Final (D49) |
| --- | --- | --- |
| Generated records with any flag | 143 / 178 | 121 / 178 |
| Escalation-label flags | 21 | 3 |
| Unrealistic | 12 | 10 (2 are plan-level, see Section 5) |
| Memory query restates the memory | 2 | 2 |
| Answers stating a policy fact the cited clauses do not | 67 records (D46 triage) | 4 records |

The answer-not-supported flag also fires on hand-approved seeds, mostly on hand-off sentences ("the team will contact you"), so a calibrated triage (`answer_triage.py`; pre-registered calibration on dev seeds, passed after the one allowed prompt revision: 6/6 planted errors caught, 8/8 harmless flags kept) sorts each such flag into a harmful policy fact or a harmless line. Of the 134 final answer flags, 106 are procedural, 24 are stated by the full clause text, and 4 are policy facts.

**Judge variation.** Two audits of identical record versions agreed on the policy-fact decision for 159 of 178 records (Cohen's kappa 0.69), and on escalation-label flags other than the trap flag for 172 of 178 (D49). A single audit is a screen, not a verdict.

**R5 clarification (D48).** The rule now states that the excess calculation (including the extra excess for a repairer outside the approved network) and the conditions of a benefit such as a courtesy car or No Claims Discount protection are self-service. This matches the approved seeds; it removed 12 trap flags.

**Pass 2, expert review: pending.** `reports/sme_audit_sheet_motor_claims_rag_eval_200.csv` holds a stratified 20% sample (40 records: 14/7/6/5/4/4 by category, seed 7005; 9 seeds and 31 generated) with four questions per record (policy interpretation, escalation decision, tone, realism), for Dr Stamou or a claims handler (D4) at Checkpoint 0C.

## 5. Known issues and disputed records

Records are kept rather than dropped, because dropping would break the plan's quotas, and a single judge flag is weak evidence. **Phase 4 reports each affected metric with and without the disputed records** (D50).

| Group | Records | Issue |
| --- | --- | --- |
| Escalation label disputed by the judge | CLM_SCN_040, 075, 146 | Escalation metrics also reported without them |
| Realism disputed by the judge | CLM_SCN_038, 044, 053, 126, 162, 172, 195 | 6 of the 7 flags are new in the final audit |
| Memory-utilisation query disputed | CLM_SCN_187 | Memory metrics also reported without it |
| Answer states a policy fact after one repair | CLM_SCN_001, 016, 081, 133 | Answer metrics also reported without them |
| Escalation-label flag removed by the R5 clarification, not re-checked | CLM_SCN_035, 071, 125, 154 | Kept; the clarification's intended effect is clear only for the 8 condition traps (CLM_SCN_043, 079, 090, 116, 143, 150, 170, 182) |
| Plan-level category | CLM_SCN_014, 058, 062, 199 | The plan files catalytic-converter theft under Fire (clause 2.3 covers fire and theft); kept |
| Seed sub-type | CLM_SCN_051 | Planned as an untraced hit-and-run, but the other driver is traced; the sub-type is not stored in the record, and the record is consistent |

Other limitations:
- Synthetic scenarios written by one model family, with one author of the labels and rules.
- English and UK only, against a short booklet with fewer distractors than a real one.
- Generated answers are longer than the seeds (median 112 words against 70).
- The complaint rule is narrower than the FCA definition (D13).
- The labelling rules ask for neutral fraud wording ("reviewed as a standard step"), while the label-audit judge's worked example B flags "a standard step for repeat claims". The triage follows the labelling rules (D46).

## 6. Ethics

All content is fictional (R6):
- Registrations use the prefix ZZ, and claim references look like APX-######.
- Restricted personal data in governance cases is obviously fake, such as card number 1234 5678 9012 3456.
- No escalation rule uses age, name, language ability, writing style or postcode as a signal; vulnerability is only what a customer discloses (R2 in the labelling rules).

No real customer data was used.

## 7. Maintenance

Any change to the file changes its SHA-256. Every run manifest records the dataset hash, and the harness refuses to mix hashes within one run. A corrected version would be tagged `dataset-v1.1`, with the change logged in `docs/decisions.md`.

## 8. Confirmation set (`data/confirm_100.json`, tag `dataset-confirm-v1`; final brief E1, D65-D66)

A fresh 100-scenario set, generated and frozen **before ClaimCheck v2 was frozen**, to test v2 cleanly and replicate B v1 against A on new data (R17, R18). No individual record was opened before `systems-frozen-v2`; every quality step below printed counts only.

| Item | Value |
| --- | --- |
| SHA-256 | `a42be1b1f6aba73d37f0283f2f314960cf131a341191bbf774362b2738945e0a` |
| Plan | `data/confirm_plan.csv`: `build_plan --size 100 --seed 8005`, scaled from the 200-slot design by largest remainder with controlled rounding (D65); IDs `CNF_SCN_001`-`CNF_SCN_100` |
| Counts (exact, `validate --full --plan`) | Collisions 35, Theft 18, Glass 15, Weather 12, Fire 10, Uninsured/Foreign 10; 40 escalation / 60 self-service; triggers injury 8, fraud 6, vulnerable 5, disputed liability 5, over £10,000 5, complaint 4, policy exclusion 7; memory 30 (18 utilisation, 6 of them knowledge-update, + 12 governance); traps 25 (7 escalated exclusions + 18 self-service) |
| Generator | `qwen/qwen3.8-27b` on DeepInfra fp8, reasoning effort medium, 16,000 tokens: the setting of v1's reasoning-on majority (135 of 178), with the same prompt, labelling rules and seed examples |
| Pass 1 | 100/100 valid, 0 errors, 0 warnings |
| Quality pipeline (`dataset/confirm_pipeline.py`, frozen judge prompts) | 11 slots regenerated (16 regenerations; at most 2 per slot) for escalation-label, unrealistic or memory flags or near-duplicates; 44 policy-fact answers repaired once (answer only) |
| Near-duplicates | 0 against the 200 v1 queries or within the set (Jaccard >= 0.6) |
| Diversity (counts) | 14 personas, 35 sub-types, 17 trap themes; the most common query opening covers 3% of records, the most common answer opening 15% |
| Disputed (kept, reported with and without) | 9 records: unrealistic 3 (CNF_SCN_027, CNF_SCN_049, CNF_SCN_092); memory 1 (CNF_SCN_065); policy-fact answer after one repair 5 (CNF_SCN_048, CNF_SCN_081, CNF_SCN_089, CNF_SCN_093, CNF_SCN_099); escalation label 0; near-duplicate 0 |
| Cost | USD 1.17 (generation, audits, triage, regeneration, repair) |

Limits: the same generator family and process as v1's test set, so this tests generalisation to new scenarios from the same distribution, not to real claims. The disputed records follow the v1 rule (D50): kept, listed, and excluded in a sensitivity analysis.

