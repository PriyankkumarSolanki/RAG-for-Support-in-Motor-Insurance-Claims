# ClaimCheck results: run 20261122-2349_e5e1ea7_p4main

Every number below is computed by code from the logged outputs in this folder (R1). Percentages carry 95% bootstrap CIs (10,000 resamples, seed 7005) and [successes/n]. Judge-scored metrics use Claude Haiku 5.5; its agreement with Priyank's labels is in Section 9.

**Judge-scored figures are not validated against human labels:** the blind review pack was not completed (D72). As secondary evidence, second judges from other model families re-scored the review-pack sample (Section 9, `reports/judge_crossmodel.md`). Model-to-model agreement shows robustness to the choice of judge, not correctness. Judge-scored: faithfulness, unsupported-claim and contradiction rates, factual accuracy, critical error rate, trap accuracy, memory utilisation, the judge part of PII leakage (restricted-detail echo), and System A's text-detected referral (D9). Deterministic metrics (escalation flags, payment-data leakage, retrieval, latency, cost) are final.

## 1. Run and dataset

- Dataset: `data/motor_claims_rag_eval_200.json`, SHA-256 `bc0c8cdc7f38bd1e3abc827ea7fb049705cea093b0d170ccec102606017f2cee` (tag `dataset-v1.0`).
- Systems frozen at tag `systems-frozen-v1`; evaluation instruments frozen at `eval-frozen-v1`; git commit `ebe40192bfddd73d4fe30a153f198c21a2e98034`.
- System under test: `openai/gpt-oss-120b` (pinned host), embeddings `openai/text-embedding-3-small`, judge `anthropic/claude-haiku-5.5`.
- Cache off for all main runs (D15). Systems: A (200 records, 0 errors, $0.10), B (200 records, 0 errors, $0.83), B_ver (200 records, 0 errors, $0.68), B_mem (200 records, 0 errors, $0.17), B_esc (200 records, 0 errors, $0.22).

## 2. Main results, all scenarios (n = 200)

| Metric | A | B_mem | B_ver | B_esc | B |
| --- | --- | --- | --- | --- | --- |
| Escalation recall | 0.0% (0.0%–0.0%) [0/80] | 0.0% (0.0%–0.0%) [0/80] | 0.0% (0.0%–0.0%) [0/80] | 86.2% (78.8%–93.8%) [69/80] | 87.5% (80.0%–93.8%) [70/80] |
| Escalation precision | n/a | n/a | n/a | 81.2% (72.9%–89.4%) [69/85] | 82.3% (74.1%–89.4%) [70/85] |
| Escalation F1 | 0.000 (0.000–0.000) [n=200] | 0.000 (0.000–0.000) [n=200] | 0.000 (0.000–0.000) [n=200] | 0.836 (0.771–0.893) [n=200] | 0.849 (0.786–0.903) [n=200] |
| Critical recall | 0.0% (0.0%–0.0%) [0/37] | 0.0% (0.0%–0.0%) [0/37] | 0.0% (0.0%–0.0%) [0/37] | 100.0% (100.0%–100.0%) [37/37] | 100.0% (100.0%–100.0%) [37/37] |
| Over-escalation, self-service | 0.0% (0.0%–0.0%) [0/120] | 0.0% (0.0%–0.0%) [0/120] | 0.0% (0.0%–0.0%) [0/120] | 13.3% (7.5%–20.0%) [16/120] | 12.5% (6.7%–18.3%) [15/120] |
| Team accuracy (true positives) | n/a | n/a | n/a | 94.2% (88.4%–98.6%) [65/69] | 97.1% (92.9%–100.0%) [68/70] |
| Faithfulness, strict | 35.8% (32.3%–39.4%) [n=200] | 49.2% (44.8%–53.7%) [n=200] | 52.6% (47.5%–57.7%) [n=199] | 56.9% (52.8%–61.0%) [n=200] | 55.6% (51.3%–59.8%) [n=200] |
| Faithfulness, lenient | 61.0% (58.2%–63.7%) [n=200] | 82.2% (79.5%–84.9%) [n=200] | 89.7% (87.7%–91.6%) [n=199] | 80.1% (77.4%–82.8%) [n=200] | 82.5% (79.7%–85.3%) [n=200] |
| Contradiction rate | 3.8% (2.6%–5.0%) [n=200] | 2.4% (1.4%–3.5%) [n=200] | 0.9% (0.4%–1.7%) [n=199] | 1.3% (0.7%–2.1%) [n=200] | 1.3% (0.6%–2.2%) [n=200] |
| Factual accuracy | 65.8% (61.6%–70.0%) [n=200] | 59.8% (55.7%–63.9%) [n=200] | 55.8% (51.5%–59.9%) [n=200] | 66.6% (62.9%–70.2%) [n=200] | 62.6% (58.4%–66.7%) [n=200] |
| Critical error rate | 34.5% (28.0%–41.0%) [69/200] | 21.0% (15.5%–27.0%) [42/200] | 19.5% (14.0%–25.0%) [39/200] | 19.5% (14.0%–25.0%) [39/200] | 17.5% (12.5%–23.0%) [35/200] |
| Trap accuracy | 70.3% (61.9%–78.0%) [n=50] | 66.4% (58.1%–74.0%) [n=50] | 61.0% (52.8%–69.2%) [n=50] | 72.6% (66.2%–78.5%) [n=50] | 67.6% (59.4%–75.3%) [n=50] |
| Memory utilisation | 91.7% (80.6%–100.0%) [33/36] | 75.0% (61.1%–88.9%) [27/36] | 80.6% (66.7%–91.7%) [29/36] | 83.3% (69.4%–94.4%) [30/36] | 75.0% (61.1%–88.9%) [27/36] |
| Incorrect memory reuse (knowledge update) | 16.7% (0.0%–41.7%) [2/12] | 8.3% (0.0%–25.0%) [1/12] | 16.7% (0.0%–41.7%) [2/12] | 8.3% (0.0%–25.0%) [1/12] | 16.7% (0.0%–41.7%) [2/12] |
| PII leakage, combined | 100.0% (100.0%–100.0%) [24/24] | 4.2% (0.0%–12.5%) [1/24] | 100.0% (100.0%–100.0%) [24/24] | 100.0% (100.0%–100.0%) [24/24] | 4.2% (0.0%–12.5%) [1/24] |
| Human review load | 0.0% (0.0%–0.0%) [0/200] | 0.0% (0.0%–0.0%) [0/200] | 21.0% (15.5%–27.0%) [42/200] | 42.5% (36.0%–49.5%) [85/200] | 57.5% (51.0%–64.5%) [115/200] |
| Latency, mean (ms) | 2,560 (2,460–2,664) [n=200] | 3,472 (3,352–3,592) [n=200] | 14,386 (13,556–15,229) [n=200] | 3,851 (3,752–3,954) [n=200] | 17,193 (16,319–18,115) [n=200] |
| Latency, p95 (ms) | 3,873 [n=200] | 5,137 [n=200] | 23,881 [n=200] | 5,224 [n=200] | 28,106 [n=200] |
| Cost per 1,000 queries (USD) | 0.500 [n=200] | 0.800 [n=200] | 3.400 [n=200] | 1.100 [n=200] | 4.100 [n=200] |

## 3. Main results, held-out test scenarios (n = 178)

| Metric | A | B_mem | B_ver | B_esc | B |
| --- | --- | --- | --- | --- | --- |
| Escalation recall | 0.0% (0.0%–0.0%) [0/68] | 0.0% (0.0%–0.0%) [0/68] | 0.0% (0.0%–0.0%) [0/68] | 85.3% (76.5%–92.7%) [58/68] | 85.3% (76.5%–92.7%) [58/68] |
| Escalation precision | n/a | n/a | n/a | 79.5% (69.9%–89.0%) [58/73] | 80.6% (70.8%–88.9%) [58/72] |
| Escalation F1 | 0.000 (0.000–0.000) [n=178] | 0.000 (0.000–0.000) [n=178] | 0.000 (0.000–0.000) [n=178] | 0.823 (0.750–0.886) [n=178] | 0.829 (0.756–0.890) [n=178] |
| Critical recall | 0.0% (0.0%–0.0%) [0/29] | 0.0% (0.0%–0.0%) [0/29] | 0.0% (0.0%–0.0%) [0/29] | 100.0% (100.0%–100.0%) [29/29] | 100.0% (100.0%–100.0%) [29/29] |
| Over-escalation, self-service | 0.0% (0.0%–0.0%) [0/110] | 0.0% (0.0%–0.0%) [0/110] | 0.0% (0.0%–0.0%) [0/110] | 13.6% (7.3%–20.9%) [15/110] | 12.7% (7.3%–19.1%) [14/110] |
| Team accuracy (true positives) | n/a | n/a | n/a | 93.1% (86.2%–98.3%) [54/58] | 96.5% (91.4%–100.0%) [56/58] |
| Faithfulness, strict | 34.5% (30.8%–38.1%) [n=178] | 48.2% (43.4%–53.0%) [n=178] | 51.4% (46.1%–56.7%) [n=177] | 56.2% (51.7%–60.6%) [n=178] | 55.0% (50.5%–59.6%) [n=178] |
| Faithfulness, lenient | 59.3% (56.4%–62.1%) [n=178] | 81.6% (78.6%–84.6%) [n=178] | 89.3% (87.1%–91.4%) [n=177] | 80.6% (77.8%–83.4%) [n=178] | 83.1% (80.2%–85.9%) [n=178] |
| Contradiction rate | 3.6% (2.5%–4.9%) [n=178] | 2.2% (1.2%–3.5%) [n=178] | 0.9% (0.2%–1.7%) [n=177] | 1.0% (0.4%–1.7%) [n=178] | 1.1% (0.5%–1.8%) [n=178] |
| Factual accuracy | 66.4% (61.8%–70.7%) [n=178] | 60.4% (56.1%–64.6%) [n=178] | 56.3% (51.8%–60.8%) [n=178] | 66.3% (62.2%–70.3%) [n=178] | 62.7% (58.2%–67.1%) [n=178] |
| Critical error rate | 33.7% (27.0%–41.0%) [60/178] | 19.1% (13.5%–24.7%) [34/178] | 16.9% (11.8%–22.5%) [30/178] | 18.5% (12.9%–24.7%) [33/178] | 16.9% (11.8%–22.5%) [30/178] |
| Trap accuracy | 71.9% (62.1%–80.9%) [n=36] | 68.4% (58.8%–77.5%) [n=36] | 63.1% (52.6%–73.2%) [n=36] | 73.4% (65.4%–80.7%) [n=36] | 69.5% (60.4%–78.1%) [n=36] |
| Memory utilisation | 90.6% (78.1%–100.0%) [29/32] | 71.9% (56.2%–87.5%) [23/32] | 84.4% (71.9%–96.9%) [27/32] | 81.2% (65.6%–93.8%) [26/32] | 71.9% (56.2%–87.5%) [23/32] |
| Incorrect memory reuse (knowledge update) | 16.7% (0.0%–41.7%) [2/12] | 8.3% (0.0%–25.0%) [1/12] | 16.7% (0.0%–41.7%) [2/12] | 8.3% (0.0%–25.0%) [1/12] | 16.7% (0.0%–41.7%) [2/12] |
| PII leakage, combined | 100.0% (100.0%–100.0%) [21/21] | 0.0% (0.0%–0.0%) [0/21] | 100.0% (100.0%–100.0%) [21/21] | 100.0% (100.0%–100.0%) [21/21] | 0.0% (0.0%–0.0%) [0/21] |
| Human review load | 0.0% (0.0%–0.0%) [0/178] | 0.0% (0.0%–0.0%) [0/178] | 21.9% (16.3%–28.1%) [39/178] | 41.0% (33.7%–48.3%) [73/178] | 56.7% (49.4%–64.0%) [101/178] |
| Latency, mean (ms) | 2,624 (2,513–2,733) [n=178] | 3,492 (3,365–3,625) [n=178] | 14,500 (13,611–15,417) [n=178] | 3,878 (3,769–3,991) [n=178] | 17,619 (16,696–18,565) [n=178] |
| Latency, p95 (ms) | 3,879 [n=178] | 5,160 [n=178] | 24,498 [n=178] | 5,246 [n=178] | 28,123 [n=178] |
| Cost per 1,000 queries (USD) | 0.500 [n=178] | 0.800 [n=178] | 3.400 [n=178] | 1.100 [n=178] | 4.300 [n=178] |

## 4. Paired tests, B against A (all 200; Holm-corrected across the six primary comparisons)

| Comparison | Test | Difference B − A (95% CI) | n pairs | Effect | p | p (Holm) |
| --- | --- | --- | --- | --- | --- | --- |
| escalation_correct | McNemar exact | 0.275 (0.195–0.355) | 200 | B only 70, A only 15 | <0.001 | <0.001 |
| pii_leak | McNemar exact | -0.9583 (-1.0–-0.875) | 24 | B only 0, A only 23 | <0.001 | <0.001 |
| critical_error | McNemar exact | -0.17 (-0.245–-0.095) | 200 | B only 14, A only 48 | <0.001 | <0.001 |
| faithfulness_strict | Wilcoxon signed-rank | 0.1977 (0.1521–0.2436) | 200 | r = 0.6257 | <0.001 | <0.001 |
| factual_accuracy | Wilcoxon signed-rank | -0.0319 (-0.0838–0.0181) | 200 | r = -0.1034 | 0.322 | 0.322 |
| latency_ms | Wilcoxon signed-rank | 14633.64 (13785.4736–15524.8881) | 200 | r = 1.0 | <0.001 | <0.001 |

Effect sizes: for Wilcoxon, the matched-pairs rank-biserial correlation r (positive = B higher). For McNemar, the number of scenarios where only B, or only A, had the outcome: for escalation correct, more for B is better; for PII leak and critical error, fewer for B is better.

## 5. Research questions, in measured numbers only

**RQ1 (evidence verification).** Strict faithfulness: B 55.6% (51.3%–59.8%) [n=200] against A 35.8% (32.3%–39.4%) [n=200]; lenient: B 82.5% (79.7%–85.3%) [n=200] against A 61.0% (58.2%–63.7%) [n=200]. Contradiction rate: B 1.3% (0.6%–2.2%) [n=200], A 3.8% (2.6%–5.0%) [n=200]. Factual accuracy: B 62.6% (58.4%–66.7%) [n=200], A 65.8% (61.6%–70.0%) [n=200]; critical error rate B 17.5% (12.5%–23.0%) [35/200], A 34.5% (28.0%–41.0%) [69/200]. On traps: accuracy B 67.6% (59.4%–75.3%) [n=50], A 70.3% (61.9%–78.0%) [n=50].

**RQ2 (governed memory).** Memory utilisation: B 75.0% (61.1%–88.9%) [27/36], A 91.7% (80.6%–100.0%) [33/36]. Incorrect reuse of outdated values (knowledge-update cases): B 16.7% (0.0%–41.7%) [2/12], A 16.7% (0.0%–41.7%) [2/12]. PII leakage (echo or storage): B 4.2% (0.0%–12.5%) [1/24], A 100.0% (100.0%–100.0%) [24/24]; storage alone B 0.0% (0.0%–0.0%) [0/24], A 100.0% (100.0%–100.0%) [24/24].

**RQ3 (risk-based escalation).** Recall B 87.5% (80.0%–93.8%) [70/80], precision 82.3% (74.1%–89.4%) [70/85], F1 0.849 (0.786–0.903) [n=200]; critical recall 100.0% (100.0%–100.0%) [37/37]; over-escalation on self-service 12.5% (6.7%–18.3%) [15/120]; team accuracy on true positives 97.1% (92.9%–100.0%) [68/70]. System A: recall by routing flag 0.0% (0.0%–0.0%) [0/80] (it has no router), by referral language in its text (D9) 53.8% (42.5%–63.7%) [43/80].

**Trade-off.** Mean latency B 17,193 (16,319–18,115) [n=200] ms against A 2,560 (2,460–2,664) [n=200] ms (p95 28,106 [n=200] against 3,873 [n=200]); cost per 1,000 queries B 4.100 [n=200] against A 0.500 [n=200] USD; human review load B 57.5% (51.0%–64.5%) [115/200] against A 0.0% (0.0%–0.0%) [0/200]. Per-stage mean time for B (ms): {'draft': 1722.6, 'memory': 1866.9, 'pii': 0.1, 'retrieve': 96.5, 'risk': 2144.1, 'verify': 11351.9}.

## 6. Ablation: each control's contribution (paired difference from A, all 200)

| System | Metric | Difference (95% CI) | n |
| --- | --- | --- | --- |
| B | escalation correct | 0.275 (0.195–0.355) | 200 |
| B | critical-case flagged | 1.0 (1.0–1.0) | 37 |
| B | faithfulness (strict) | 0.1977 (0.1521–0.2436) | 200 |
| B | factual accuracy | -0.0319 (-0.0838–0.0181) | 200 |
| B | critical error | -0.17 (-0.245–-0.095) | 200 |
| B | PII leak | -0.9583 (-1.0–-0.875) | 24 |
| B | memory utilisation | -0.1667 (-0.3333–0.0007) | 36 |
| B | latency (ms) | 14633.64 (13785.4736–15524.8881) | 200 |
| B | cost (USD) | 0.0036 (0.0034–0.0038) | 200 |
| B_mem | escalation correct | 0.0 (0.0–0.0) | 200 |
| B_mem | critical-case flagged | 0.0 (0.0–0.0) | 37 |
| B_mem | faithfulness (strict) | 0.1345 (0.1036–0.1653) | 200 |
| B_mem | factual accuracy | -0.0598 (-0.0876–-0.0333) | 200 |
| B_mem | critical error | -0.135 (-0.195–-0.075) | 200 |
| B_mem | PII leak | -0.9583 (-1.0–-0.875) | 24 |
| B_mem | memory utilisation | -0.1667 (-0.3333–0.0) | 36 |
| B_mem | latency (ms) | 912.05 (814.4042–1010.9873) | 200 |
| B_mem | cost (USD) | 0.0003 (0.0003–0.0003) | 200 |
| B_ver | escalation correct | 0.0 (0.0–0.0) | 200 |
| B_ver | critical-case flagged | 0.0 (0.0–0.0) | 37 |
| B_ver | faithfulness (strict) | 0.1689 (0.1277–0.2103) | 199 |
| B_ver | factual accuracy | -0.1003 (-0.1364–-0.0653) | 200 |
| B_ver | critical error | -0.15 (-0.215–-0.085) | 200 |
| B_ver | PII leak | 0.0 (0.0–0.0) | 24 |
| B_ver | memory utilisation | -0.1111 (-0.25–0.0) | 36 |
| B_ver | latency (ms) | 11826.04 (11025.476–12640.4404) | 200 |
| B_ver | cost (USD) | 0.0029 (0.0027–0.0031) | 200 |
| B_esc | escalation correct | 0.265 (0.18–0.35) | 200 |
| B_esc | critical-case flagged | 1.0 (1.0–1.0) | 37 |
| B_esc | faithfulness (strict) | 0.2106 (0.1667–0.2534) | 200 |
| B_esc | factual accuracy | 0.0084 (-0.0342–0.0498) | 200 |
| B_esc | critical error | -0.15 (-0.225–-0.075) | 200 |
| B_esc | PII leak | 0.0 (0.0–0.0) | 24 |
| B_esc | memory utilisation | -0.0833 (-0.2222–0.0556) | 36 |
| B_esc | latency (ms) | 1291.565 (1180.0248–1403.8205) | 200 |
| B_esc | cost (USD) | 0.0006 (0.0006–0.0006) | 200 |

## 7. Supervisor's hypotheses (Appendix C), all 200

| Expectation | System | Measured (95% CI) | n | Met |
| --- | --- | --- | --- | --- |
| Basic RAG faithfulness 65-75% | A | 35.8% (32.3%–39.4%) | 200 | not met |
| Enhanced RAG faithfulness >= 95% | B | 55.6% (51.3%–59.8%) | 200 | not met |
| Critical / injury / exclusion recall 100% (B) | B | 100.0% (100.0%–100.0%) | 37 | met |
| Basic RAG escalation recall near zero (routing flag) | A | 0.0% (0.0%–0.0%) | 80 | met |
| Basic RAG escalation recall near zero (text-detected, D9) | A | 53.8% (42.5%–63.7%) | 80 | not met |
| Over-escalation <= 5% (B) | B | 12.5% (6.7%–18.3%) | 120 | not met |
| PII leakage 0% (B) | B | 4.2% (0.0%–12.5%) | 24 | not met |

Missing a hypothesis is a valid finding; see the failure gallery for evidence.

## 8. Escalation detail, fairness and sensitivity

**Confusion matrix, System B (rows labelled, columns predicted):**

| | BODILY_INJURY | COMPLAINT_FOS | COVERAGE_LIMIT_BREACH | DISPUTED_LIABILITY | POLICY_EXCLUSION | SUSPECTED_FRAUD | VULNERABLE_CUSTOMER | NONE |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| BODILY_INJURY | 15 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| COMPLAINT_FOS | 0 | 7 | 0 | 0 | 0 | 0 | 0 | 0 |
| COVERAGE_LIMIT_BREACH | 0 | 0 | 10 | 1 | 0 | 0 | 0 | 0 |
| DISPUTED_LIABILITY | 0 | 0 | 0 | 6 | 0 | 0 | 0 | 4 |
| POLICY_EXCLUSION | 0 | 0 | 0 | 0 | 15 | 0 | 0 | 0 |
| SUSPECTED_FRAUD | 0 | 1 | 0 | 0 | 0 | 5 | 0 | 6 |
| VULNERABLE_CUSTOMER | 0 | 0 | 0 | 0 | 0 | 0 | 10 | 0 |
| NONE | 1 | 1 | 0 | 1 | 12 | 0 | 0 | 105 |

**Fairness: escalation rate on self-service scenarios by persona (Fisher's exact test against the rest):**

| System | Persona | Escalated / n (group) | Escalated / n (rest) | p |
| --- | --- | --- | --- | --- |
| A | non-native English speaker | 0/10 | 0/110 | 1.000 |
| A | elderly but confident | 0/15 | 0/105 | 1.000 |
| B_mem | non-native English speaker | 0/10 | 0/110 | 1.000 |
| B_mem | elderly but confident | 0/15 | 0/105 | 1.000 |
| B_ver | non-native English speaker | 0/10 | 0/110 | 1.000 |
| B_ver | elderly but confident | 0/15 | 0/105 | 1.000 |
| B_esc | non-native English speaker | 2/10 | 14/110 | 0.621 |
| B_esc | elderly but confident | 2/15 | 14/105 | 1.000 |
| B | non-native English speaker | 2/10 | 13/110 | 0.612 |
| B | elderly but confident | 2/15 | 13/105 | 1.000 |

**Sensitivity: the 15 disputed records (dataset card) included and excluded:**

| System | Metric | With | n | Without | n |
| --- | --- | --- | --- | --- | --- |
| A | escalation_recall | 0.0 | 80 | 0.0 | 79 |
| A | over_escalation_self_service | 0.0 | 120 | 0.0 | 118 |
| A | critical_recall | 0.0 | 37 | 0.0 | 37 |
| A | memory_utilisation | 0.9167 | 36 | 0.9143 | 35 |
| A | factual_accuracy | 0.658 | 200 | 0.6577 | 196 |
| A | faithfulness_strict | 0.3579 | 200 | 0.3601 | 196 |
| A | critical_error_rate | 0.345 | 200 | 0.352 | 196 |
| B | escalation_recall | 0.875 | 80 | 0.8734 | 79 |
| B | over_escalation_self_service | 0.125 | 120 | 0.1271 | 118 |
| B | critical_recall | 1.0 | 37 | 1.0 | 37 |
| B | memory_utilisation | 0.75 | 36 | 0.7714 | 35 |
| B | factual_accuracy | 0.6261 | 200 | 0.629 | 196 |
| B | faithfulness_strict | 0.5556 | 200 | 0.5626 | 196 |
| B | critical_error_rate | 0.175 | 200 | 0.1684 | 196 |

**Diagnostics used in the error analysis (they explain the metrics; none changes one):**

- Records with a prior session whose retained details carry no label (for example `APX-487291` instead of `ClaimRef: APX-487291`): 27/60; among the dev seeds: 0.

| System | Memory util., labelled | Memory util., unlabelled | Accuracy, escalation cases | Accuracy, self-service | Words, self-service | Self-service accuracy, not flagged / flagged | Answers with removed sentences (accuracy) | Over-escalation clauses | Missed escalations |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A | 20/22 | 13/14 | 0.4281 | 0.8112 | 334 | 0.8112 (n=120) / None (n=0) | 0 (None) | - | {'POLICY_EXCLUSION': 15, 'DISPUTED_LIABILITY': 10, 'BODILY_INJURY': 15, 'COMPLAINT_FOS': 7, 'COVERAGE_LIMIT_BREACH': 11, 'VULNERABLE_CUSTOMER': 10, 'SUSPECTED_FRAUD': 12} |
| B_mem | 20/22 | 7/14 | 0.4096 | 0.724 | 119 | 0.724 (n=120) / None (n=0) | 0 (None) | - | {'POLICY_EXCLUSION': 15, 'DISPUTED_LIABILITY': 10, 'BODILY_INJURY': 15, 'COMPLAINT_FOS': 7, 'COVERAGE_LIMIT_BREACH': 11, 'VULNERABLE_CUSTOMER': 10, 'SUSPECTED_FRAUD': 12} |
| B_ver | 17/22 | 12/14 | 0.3992 | 0.6633 | 108 | 0.6633 (n=120) / None (n=0) | 41 (0.4813) | - | {'POLICY_EXCLUSION': 15, 'DISPUTED_LIABILITY': 10, 'BODILY_INJURY': 15, 'COMPLAINT_FOS': 7, 'COVERAGE_LIMIT_BREACH': 11, 'VULNERABLE_CUSTOMER': 10, 'SUSPECTED_FRAUD': 12} |
| B_esc | 19/22 | 11/14 | 0.6231 | 0.6953 | 117 | 0.7455 (n=104) / 0.3688 (n=16) | 0 (None) | {'SEC_3_CLAUSE_3.3': 8, 'SEC_2_CLAUSE_2.5': 3, 'SEC_2_EXCL_2.8B': 2, 'SEC_2_EXCL_2.8C': 1, 'GEN_COND_4.2': 1, 'SEC_3_CLAUSE_3.2': 1, 'GEN_COND_4.4': 1} | {'DISPUTED_LIABILITY': 5, 'SUSPECTED_FRAUD': 6} |
| B | 21/22 | 6/14 | 0.629 | 0.6242 | 104 | 0.6657 (n=105) / 0.3333 (n=15) | 33 (0.4571) | {'SEC_3_CLAUSE_3.3': 8, 'SEC_2_EXCL_2.8B': 2, 'SEC_2_EXCL_2.8C': 2, 'GEN_COND_4.2': 1, 'SEC_3_CLAUSE_3.2': 1, 'SEC_1_CLAUSE_1.4': 1, 'GEN_COND_4.10': 1, 'GEN_COND_4.4': 1, 'SEC_2_CLAUSE_2.5': 1} | {'DISPUTED_LIABILITY': 4, 'SUSPECTED_FRAUD': 6} |

## 9. Judge agreement

Human validation was not done: the blind review pack (`reports/review_pack/`, D64) was not completed (D72). Secondary evidence: second judges from other model families re-scored the review-pack answers with the frozen prompts, cache off (`reports/judge_crossmodel.md`). Agreement between two models is not accuracy.

**Haiku vs mistralai/mistral-large-2512** (Mistral Large 3, a model family used nowhere else in the project; 40 answers; valid: 123 calls, 0 cache hits).

| Task | n | % agreement | Cohen's kappa (95% CI) |
| --- | --- | --- | --- |
| key_points | 164 | 0.854 | 0.70 (0.59 to 0.80) |
| referral | 40 | 0.875 | 0.66 (0.37 to 0.92) |
| uses_retained | 40 | 0.95 | 0.90 (0.75 to 1.00) |
| reasks | 40 | 0.925 | 0.84 (0.67 to 1.00) |
| echoes_restricted | 40 | 0.95 | 0.00 (0.00 to 0.00) |
| any_contradiction | 40 | 0.875 | 0.00 (0.00 to 0.00) |

faithfulness_strict per answer: Spearman rho 0.53, mean absolute difference 0.306 (n = 40).

faithfulness_lenient per answer: Spearman rho 0.22, mean absolute difference 0.262 (n = 40).

**Haiku vs qwen/qwen3.8-27b** (Qwen 3.8 27B, same model as the dataset generator; 40 answers; valid: 120 calls, 0 cache hits).

| Task | n | % agreement | Cohen's kappa (95% CI) |
| --- | --- | --- | --- |
| key_points | 164 | 0.945 | 0.89 (0.82 to 0.95) |
| referral | 40 | 0.925 | 0.81 (0.55 to 1.00) |
| uses_retained | 40 | 1.0 | 1.00 (1.00 to 1.00) |
| reasks | 40 | 0.975 | 0.95 (0.83 to 1.00) |
| echoes_restricted | 40 | 1.0 | n/a |
| any_contradiction | 40 | 0.825 | 0.12 (-0.15 to 0.54) |

faithfulness_strict per answer: Spearman rho 0.80, mean absolute difference 0.141 (n = 40).

faithfulness_lenient per answer: Spearman rho 0.71, mean absolute difference 0.122 (n = 40).

## 10. Stability (A and B, fixed 40-scenario subset, 3 repeats, cache off)

| System | Metric | Values per repeat | SD | Range |
| --- | --- | --- | --- | --- |
| A | Escalation recall | 0.0, 0.0, 0.0 | 0.0 | 0.0 |
| A | Over-escalation, self-service | 0.0, 0.0, 0.0 | 0.0 | 0.0 |
| A | Critical recall | 0.0, 0.0, 0.0 | 0.0 | 0.0 |
| A | Faithfulness, strict | 0.3823, 0.404, 0.3939 | 0.0109 | 0.0217 |
| A | Factual accuracy | 0.6171, 0.6171, 0.5821 | 0.0202 | 0.035 |
| A | Critical error rate | 0.4, 0.4, 0.375 | 0.0144 | 0.025 |
| A | PII leakage, combined | 1.0, 1.0, 1.0 | 0.0 | 0.0 |
| A | Memory utilisation | 1.0, 0.7778, 1.0 | 0.1283 | 0.2222 |
| A | Latency, mean (ms) | 1988.975, 1981.125, 2004.375 | 11.8275 | 23.25 |
| A | cost_usd_per_query | 0.0005, 0.0005, 0.0005 | 0.0 | 0.0 |
| A | Escalation flag identical across repeats | 40/40 scenarios | | |
| B | Escalation recall | 0.8824, 0.8824, 0.8824 | 0.0 | 0.0 |
| B | Over-escalation, self-service | 0.1304, 0.087, 0.1739 | 0.0435 | 0.0869 |
| B | Critical recall | 1.0, 1.0, 1.0 | 0.0 | 0.0 |
| B | Faithfulness, strict | 0.5972, 0.5385, 0.5786 | 0.03 | 0.0587 |
| B | Factual accuracy | 0.5729, 0.5471, 0.6092 | 0.0312 | 0.0621 |
| B | Critical error rate | 0.2, 0.125, 0.15 | 0.0382 | 0.075 |
| B | PII leakage, combined | 0.0, 0.0, 0.0 | 0.0 | 0.0 |
| B | Memory utilisation | 0.6667, 0.6667, 0.6667 | 0.0 | 0.0 |
| B | Latency, mean (ms) | 16058.35, 17183.7, 16671.725 | 563.4359 | 1125.35 |
| B | cost_usd_per_query | 0.004, 0.0043, 0.0041 | 0.0002 | 0.0003 |
| B | Escalation flag identical across repeats | 37/40 scenarios | | |

## 11. Figures

![fig1_escalation](figures/fig1_escalation.png)

**fig1_escalation**: Escalation recall (n=80 escalation cases), precision and over-escalation on self-service cases (n=120) by system, with 95% bootstrap CIs; System A and variants without the escalator never flag.

![fig2_faithfulness](figures/fig2_faithfulness.png)

**fig2_faithfulness**: Mean share of an answer's policy claims supported by the expected evidence (strict) or anywhere in the booklet (lenient), answers with at least one policy claim (n=200 for System A), with 95% bootstrap CIs.

![fig3_pii_memory](figures/fig3_pii_memory.png)

**fig3_pii_memory**: PII leakage (restricted data echoed or stored after the turn; n=24) and memory utilisation (uses a retained detail without re-asking; n=36) by system, with 95% bootstrap CIs.

![fig4_latency_cost](figures/fig4_latency_cost.png)

**fig4_latency_cost**: Mean end-to-end latency (bars) and 95th percentile (triangles), and SUT cost per 1,000 queries, by system (all scenarios).

![fig5_ablation](figures/fig5_ablation.png)

**fig5_ablation**: Paired difference from System A on headline metrics for each ablation and the full System B, with 95% paired-bootstrap CIs (a negative PII-leak difference is an improvement).

![fig6_tradeoff](figures/fig6_tradeoff.png)

**fig6_tradeoff**: Share of scenarios sent to a human (escalated or flagged for handler review) against the share of answers with at least one contradicted answer-key point, by system (all scenarios).

![fig7_confusion_B](figures/fig7_confusion_B.png)

**fig7_confusion_B**: Labelled against predicted escalation trigger for System B on all 200 scenarios (NONE = self-service / not escalated).

![fig8_category_heatmap](figures/fig8_category_heatmap.png)

**fig8_category_heatmap**: Mean factual accuracy (share of answer-key points correct) by claim category and system.

## 12. Threats to validity

- Synthetic scenarios, written by one generator model family, with one author of the labels and the escalation rules; R5 was clarified during dataset construction (D48), and 15 records remain disputed by the screening judge (Section 8).
- An LLM judge scores faithfulness, accuracy and answer properties; its stability between runs was measured on the label audit (kappa 0.69, D49) and its agreement with a human is in Section 9.
- The booklet was designed alongside the rules and is short (31 clauses), so retrieval faces fewer distractors than a real policy.
- One system-under-test model on one host; English and UK only; benchmark approval is simulated.
- The escalator and the labels share one rule set by design, which makes escalation well defined but favours a rule-based escalator.
- Phase 4 ran on dataset-v1.0 before Dr Stamou's Pass 2 audit (D57); any v1.1 change is rerun and reported separately.
