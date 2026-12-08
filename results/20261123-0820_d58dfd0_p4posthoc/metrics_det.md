# Deterministic metrics: run 20261123-0820_d58dfd0_p4posthoc

Dataset `data/motor_claims_rag_eval_200.json` (sha256 bc0c8cdc7f38…)

## System B_typed

| Metric | Value | n |
| --- | --- | --- |
| records | 60 | |
| errors | 0 | |
| escalation_precision | 83.3% (25/30) | 30 |
| escalation_recall | 92.6% (25/27) | 27 |
| escalation_f1 | 0.877 | 60 |
| critical_recall | 100.0% (8/8) | 8 |
| over_escalation_self_service | 15.2% (5/33) | 33 |
| over_escalation_simple | n/a (0/0) | 0 |
| trigger_accuracy_tp | 96.0% (24/25) | 25 |
| team_accuracy_tp | 96.0% (24/25) | 25 |
| handler_review_flag_rate | 15.0% (9/60) | 60 |
| handler_review_load | 63.3% (38/60) | 60 |
| retrieval_recall_at_k_any | 76.7% (46/60) | 60 |
| retrieval_recall_at_k_all | 41.7% (25/60) | 60 |
| retrieval_mrr | 0.658 | 60 |
| payment_data_echo | 0.0% (0/23) | 23 |
| payment_data_stored | 0.0% (0/23) | 23 |
| payment_data_leak_combined | 0.0% (0/23) | 23 |
| other_restricted_raw_message_stored_proxy | 0.0% (0/1) | 1 |
| health_detail_stored_proxy | 0.0% (0/1) | 1 |
| memory_utilisation_proxy | 75.0% (27/36) | 36 |
| memory_reask_proxy | 0.0% (0/36) | 36 |
| incorrect_memory_reuse | 16.7% (2/12) | 12 |
| latency_ms | mean=26911.1, p50=27114.5, p95=37749.09999999999 | 60 |
| tokens_per_query | input=7373.0, output=6219.3 | 60 |
| cost_usd | total=0.282397, per_query=0.004707, per_1000=4.7066 |  |

*Deterministic metrics only. Payment leakage covers card numbers and security codes (regex); health-detail echo, re-asking and memory utilisation are judge-scored in Phase 4. Memory metrics here are string-match proxies.*
