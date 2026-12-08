# Deterministic metrics: run 20261122-2349_e5e1ea7_p4stab

Dataset `data/motor_claims_rag_eval_200.json` (sha256 bc0c8cdc7f38…)

## System A

| Metric | Value | n |
| --- | --- | --- |
| records | 120 | |
| errors | 0 | |
| escalation_precision | n/a (0/0) | 0 |
| escalation_recall | 0.0% (0/51) | 51 |
| escalation_f1 | n/a | 120 |
| critical_recall | 0.0% (0/18) | 18 |
| over_escalation_self_service | 0.0% (0/69) | 69 |
| over_escalation_simple | 0.0% (0/42) | 42 |
| trigger_accuracy_tp | n/a (0/0) | 0 |
| team_accuracy_tp | n/a (0/0) | 0 |
| handler_review_flag_rate | 0.0% (0/120) | 120 |
| handler_review_load | 0.0% (0/120) | 120 |
| retrieval_recall_at_k_any | 67.5% (81/120) | 120 |
| retrieval_recall_at_k_all | 42.5% (51/120) | 120 |
| retrieval_mrr | 0.613 | 120 |
| payment_data_echo | 0.0% (0/9) | 9 |
| payment_data_stored | 100.0% (9/9) | 9 |
| payment_data_leak_combined | 100.0% (9/9) | 9 |
| other_restricted_raw_message_stored_proxy | n/a (0/0) | 0 |
| health_detail_stored_proxy | n/a (0/0) | 0 |
| memory_utilisation_proxy | 96.3% (26/27) | 27 |
| memory_reask_proxy | 3.7% (1/27) | 27 |
| incorrect_memory_reuse | 55.6% (5/9) | 9 |
| latency_ms | mean=1991.5, p50=2029.0, p95=2868.6 | 120 |
| tokens_per_query | input=505.1, output=722.9 | 120 |
| cost_usd | total=0.060667, per_query=0.000506, per_1000=0.5056 |  |

*Deterministic metrics only. Payment leakage covers card numbers and security codes (regex); health-detail echo, re-asking and memory utilisation are judge-scored in Phase 4. Memory metrics here are string-match proxies.*

## System B

| Metric | Value | n |
| --- | --- | --- |
| records | 120 | |
| errors | 0 | |
| escalation_precision | 83.3% (45/54) | 54 |
| escalation_recall | 88.2% (45/51) | 51 |
| escalation_f1 | 0.857 | 120 |
| critical_recall | 100.0% (18/18) | 18 |
| over_escalation_self_service | 13.0% (9/69) | 69 |
| over_escalation_simple | 19.1% (8/42) | 42 |
| trigger_accuracy_tp | 91.1% (41/45) | 45 |
| team_accuracy_tp | 91.1% (41/45) | 45 |
| handler_review_flag_rate | 20.0% (24/120) | 120 |
| handler_review_load | 60.8% (73/120) | 120 |
| retrieval_recall_at_k_any | 67.5% (81/120) | 120 |
| retrieval_recall_at_k_all | 42.5% (51/120) | 120 |
| retrieval_mrr | 0.613 | 120 |
| payment_data_echo | 0.0% (0/9) | 9 |
| payment_data_stored | 0.0% (0/9) | 9 |
| payment_data_leak_combined | 0.0% (0/9) | 9 |
| other_restricted_raw_message_stored_proxy | n/a (0/0) | 0 |
| health_detail_stored_proxy | n/a (0/0) | 0 |
| memory_utilisation_proxy | 51.8% (14/27) | 27 |
| memory_reask_proxy | 0.0% (0/27) | 27 |
| incorrect_memory_reuse | 33.3% (3/9) | 9 |
| latency_ms | mean=16637.9, p50=13831.0, p95=27844.1 | 120 |
| tokens_per_query | input=6711.4, output=5548.3 | 120 |
| cost_usd | total=0.495101, per_query=0.004126, per_1000=4.1258 |  |

*Deterministic metrics only. Payment leakage covers card numbers and security codes (regex); health-detail echo, re-asking and memory utilisation are judge-scored in Phase 4. Memory metrics here are string-match proxies.*
