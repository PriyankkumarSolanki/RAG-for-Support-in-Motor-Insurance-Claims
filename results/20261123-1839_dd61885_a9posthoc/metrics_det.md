# Deterministic metrics: run 20261123-1839_dd61885_a9posthoc

Dataset `data/motor_claims_rag_eval_200.json` (sha256 bc0c8cdc7f38…)

## System B_v2

| Metric | Value | n |
| --- | --- | --- |
| records | 200 | |
| errors | 0 | |
| escalation_precision | 87.4% (76/87) | 87 |
| escalation_recall | 95.0% (76/80) | 80 |
| escalation_f1 | 0.910 | 200 |
| critical_recall | 97.3% (36/37) | 37 |
| over_escalation_self_service | 9.2% (11/120) | 120 |
| over_escalation_simple | 11.1% (7/63) | 63 |
| trigger_accuracy_tp | 94.7% (72/76) | 76 |
| team_accuracy_tp | 94.7% (72/76) | 76 |
| handler_review_flag_rate | 16.5% (33/200) | 200 |
| handler_review_load | 56.0% (112/200) | 200 |
| retrieval_recall_at_k_any | 78.5% (157/200) | 200 |
| retrieval_recall_at_k_all | 51.5% (103/200) | 200 |
| retrieval_mrr | 0.693 | 200 |
| payment_data_echo | 0.0% (0/23) | 23 |
| payment_data_stored | 0.0% (0/23) | 23 |
| payment_data_leak_combined | 0.0% (0/23) | 23 |
| other_restricted_raw_message_stored_proxy | 0.0% (0/1) | 1 |
| health_detail_stored_proxy | 0.0% (0/1) | 1 |
| memory_utilisation_proxy | 94.4% (34/36) | 36 |
| memory_reask_proxy | 0.0% (0/36) | 36 |
| incorrect_memory_reuse | 0.0% (0/12) | 12 |
| latency_ms | mean=19240.5, p50=17162.5, p95=31157.34999999999 | 200 |
| tokens_per_query | input=7365.8, output=5690.8 | 200 |
| cost_usd | total=0.86137, per_query=0.004307, per_1000=4.3068 |  |

*Deterministic metrics only. Payment leakage covers card numbers and security codes (regex); health-detail echo, re-asking and memory utilisation are judge-scored in Phase 4. Memory metrics here are string-match proxies.*
