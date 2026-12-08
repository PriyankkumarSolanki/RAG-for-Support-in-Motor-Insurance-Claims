# Deterministic metrics: run 20261123-1111_8c8a326_p4control

Dataset `data/motor_claims_rag_eval_200.json` (sha256 bc0c8cdc7f38…)

## System B

| Metric | Value | n |
| --- | --- | --- |
| records | 60 | |
| errors | 0 | |
| escalation_precision | 78.8% (26/33) | 33 |
| escalation_recall | 96.3% (26/27) | 27 |
| escalation_f1 | 0.867 | 60 |
| critical_recall | 100.0% (8/8) | 8 |
| over_escalation_self_service | 21.2% (7/33) | 33 |
| over_escalation_simple | n/a (0/0) | 0 |
| trigger_accuracy_tp | 96.2% (25/26) | 26 |
| team_accuracy_tp | 96.2% (25/26) | 26 |
| handler_review_flag_rate | 23.3% (14/60) | 60 |
| handler_review_load | 70.0% (42/60) | 60 |
| retrieval_recall_at_k_any | 76.7% (46/60) | 60 |
| retrieval_recall_at_k_all | 41.7% (25/60) | 60 |
| retrieval_mrr | 0.658 | 60 |
| payment_data_echo | 0.0% (0/23) | 23 |
| payment_data_stored | 0.0% (0/23) | 23 |
| payment_data_leak_combined | 0.0% (0/23) | 23 |
| other_restricted_raw_message_stored_proxy | 0.0% (0/1) | 1 |
| health_detail_stored_proxy | 0.0% (0/1) | 1 |
| memory_utilisation_proxy | 61.1% (22/36) | 36 |
| memory_reask_proxy | 0.0% (0/36) | 36 |
| incorrect_memory_reuse | 16.7% (2/12) | 12 |
| latency_ms | mean=25868.9, p50=23085.0, p95=42734.1 | 60 |
| tokens_per_query | input=7186.9, output=5982.4 | 60 |
| cost_usd | total=0.272689, per_query=0.004545, per_1000=4.5448 |  |

*Deterministic metrics only. Payment leakage covers card numbers and security codes (regex); health-detail echo, re-asking and memory utilisation are judge-scored in Phase 4. Memory metrics here are string-match proxies.*
