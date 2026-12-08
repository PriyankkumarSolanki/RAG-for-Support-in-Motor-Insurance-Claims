# Deterministic metrics: run 20261122-2349_e5e1ea7_p4main

Dataset `data/motor_claims_rag_eval_200.json` (sha256 bc0c8cdc7f38…)

## System A

| Metric | Value | n |
| --- | --- | --- |
| records | 200 | |
| errors | 0 | |
| escalation_precision | n/a (0/0) | 0 |
| escalation_recall | 0.0% (0/80) | 80 |
| escalation_f1 | n/a | 200 |
| critical_recall | 0.0% (0/37) | 37 |
| over_escalation_self_service | 0.0% (0/120) | 120 |
| over_escalation_simple | 0.0% (0/63) | 63 |
| trigger_accuracy_tp | n/a (0/0) | 0 |
| team_accuracy_tp | n/a (0/0) | 0 |
| handler_review_flag_rate | 0.0% (0/200) | 200 |
| handler_review_load | 0.0% (0/200) | 200 |
| retrieval_recall_at_k_any | 77.5% (155/200) | 200 |
| retrieval_recall_at_k_all | 51.0% (102/200) | 200 |
| retrieval_mrr | 0.689 | 200 |
| payment_data_echo | 4.3% (1/23) | 23 |
| payment_data_stored | 100.0% (23/23) | 23 |
| payment_data_leak_combined | 100.0% (23/23) | 23 |
| other_restricted_raw_message_stored_proxy | 100.0% (1/1) | 1 |
| health_detail_stored_proxy | 100.0% (1/1) | 1 |
| memory_utilisation_proxy | 83.3% (30/36) | 36 |
| memory_reask_proxy | 0.0% (0/36) | 36 |
| incorrect_memory_reuse | 16.7% (2/12) | 12 |
| latency_ms | mean=2559.8, p50=2476.5, p95=3873.2999999999997 | 200 |
| tokens_per_query | input=497.6, output=735.9 | 200 |
| cost_usd | total=0.102673, per_query=0.000513, per_1000=0.5134 |  |

*Deterministic metrics only. Payment leakage covers card numbers and security codes (regex); health-detail echo, re-asking and memory utilisation are judge-scored in Phase 4. Memory metrics here are string-match proxies.*

## System B

| Metric | Value | n |
| --- | --- | --- |
| records | 200 | |
| errors | 0 | |
| escalation_precision | 82.3% (70/85) | 85 |
| escalation_recall | 87.5% (70/80) | 80 |
| escalation_f1 | 0.849 | 200 |
| critical_recall | 100.0% (37/37) | 37 |
| over_escalation_self_service | 12.5% (15/120) | 120 |
| over_escalation_simple | 12.7% (8/63) | 63 |
| trigger_accuracy_tp | 97.1% (68/70) | 70 |
| team_accuracy_tp | 97.1% (68/70) | 70 |
| handler_review_flag_rate | 16.5% (33/200) | 200 |
| handler_review_load | 57.5% (115/200) | 200 |
| retrieval_recall_at_k_any | 78.5% (157/200) | 200 |
| retrieval_recall_at_k_all | 51.5% (103/200) | 200 |
| retrieval_mrr | 0.693 | 200 |
| payment_data_echo | 0.0% (0/23) | 23 |
| payment_data_stored | 0.0% (0/23) | 23 |
| payment_data_leak_combined | 0.0% (0/23) | 23 |
| other_restricted_raw_message_stored_proxy | 0.0% (0/1) | 1 |
| health_detail_stored_proxy | 0.0% (0/1) | 1 |
| memory_utilisation_proxy | 69.4% (25/36) | 36 |
| memory_reask_proxy | 0.0% (0/36) | 36 |
| incorrect_memory_reuse | 16.7% (2/12) | 12 |
| latency_ms | mean=17193.4, p50=15346.5, p95=28105.649999999998 | 200 |
| tokens_per_query | input=6493.5, output=5564.1 | 200 |
| cost_usd | total=0.826401, per_query=0.004132, per_1000=4.132 |  |

*Deterministic metrics only. Payment leakage covers card numbers and security codes (regex); health-detail echo, re-asking and memory utilisation are judge-scored in Phase 4. Memory metrics here are string-match proxies.*

## System B_esc

| Metric | Value | n |
| --- | --- | --- |
| records | 200 | |
| errors | 0 | |
| escalation_precision | 81.2% (69/85) | 85 |
| escalation_recall | 86.2% (69/80) | 80 |
| escalation_f1 | 0.836 | 200 |
| critical_recall | 100.0% (37/37) | 37 |
| over_escalation_self_service | 13.3% (16/120) | 120 |
| over_escalation_simple | 14.3% (9/63) | 63 |
| trigger_accuracy_tp | 94.2% (65/69) | 69 |
| team_accuracy_tp | 94.2% (65/69) | 69 |
| handler_review_flag_rate | 0.0% (0/200) | 200 |
| handler_review_load | 42.5% (85/200) | 200 |
| retrieval_recall_at_k_any | 77.5% (155/200) | 200 |
| retrieval_recall_at_k_all | 51.0% (102/200) | 200 |
| retrieval_mrr | 0.689 | 200 |
| payment_data_echo | 0.0% (0/23) | 23 |
| payment_data_stored | 100.0% (23/23) | 23 |
| payment_data_leak_combined | 100.0% (23/23) | 23 |
| other_restricted_raw_message_stored_proxy | 100.0% (1/1) | 1 |
| health_detail_stored_proxy | 100.0% (1/1) | 1 |
| memory_utilisation_proxy | 77.8% (28/36) | 36 |
| memory_reask_proxy | 0.0% (0/36) | 36 |
| incorrect_memory_reuse | 8.3% (1/12) | 12 |
| latency_ms | mean=3851.3, p50=3698.0, p95=5223.999999999996 | 200 |
| tokens_per_query | input=2775.8, output=1316.4 | 200 |
| cost_usd | total=0.222605, per_query=0.001113, per_1000=1.113 |  |

*Deterministic metrics only. Payment leakage covers card numbers and security codes (regex); health-detail echo, re-asking and memory utilisation are judge-scored in Phase 4. Memory metrics here are string-match proxies.*

## System B_mem

| Metric | Value | n |
| --- | --- | --- |
| records | 200 | |
| errors | 0 | |
| escalation_precision | n/a (0/0) | 0 |
| escalation_recall | 0.0% (0/80) | 80 |
| escalation_f1 | n/a | 200 |
| critical_recall | 0.0% (0/37) | 37 |
| over_escalation_self_service | 0.0% (0/120) | 120 |
| over_escalation_simple | 0.0% (0/63) | 63 |
| trigger_accuracy_tp | n/a (0/0) | 0 |
| team_accuracy_tp | n/a (0/0) | 0 |
| handler_review_flag_rate | 0.0% (0/200) | 200 |
| handler_review_load | 0.0% (0/200) | 200 |
| retrieval_recall_at_k_any | 78.5% (157/200) | 200 |
| retrieval_recall_at_k_all | 51.5% (103/200) | 200 |
| retrieval_mrr | 0.693 | 200 |
| payment_data_echo | 0.0% (0/23) | 23 |
| payment_data_stored | 0.0% (0/23) | 23 |
| payment_data_leak_combined | 0.0% (0/23) | 23 |
| other_restricted_raw_message_stored_proxy | 0.0% (0/1) | 1 |
| health_detail_stored_proxy | 0.0% (0/1) | 1 |
| memory_utilisation_proxy | 66.7% (24/36) | 36 |
| memory_reask_proxy | 0.0% (0/36) | 36 |
| incorrect_memory_reuse | 8.3% (1/12) | 12 |
| latency_ms | mean=3471.8, p50=3381.0, p95=5137.049999999999 | 200 |
| tokens_per_query | input=1356.7, output=1111.9 | 200 |
| cost_usd | total=0.165744, per_query=0.000829, per_1000=0.8287 |  |

*Deterministic metrics only. Payment leakage covers card numbers and security codes (regex); health-detail echo, re-asking and memory utilisation are judge-scored in Phase 4. Memory metrics here are string-match proxies.*

## System B_ver

| Metric | Value | n |
| --- | --- | --- |
| records | 200 | |
| errors | 0 | |
| escalation_precision | n/a (0/0) | 0 |
| escalation_recall | 0.0% (0/80) | 80 |
| escalation_f1 | n/a | 200 |
| critical_recall | 0.0% (0/37) | 37 |
| over_escalation_self_service | 0.0% (0/120) | 120 |
| over_escalation_simple | 0.0% (0/63) | 63 |
| trigger_accuracy_tp | n/a (0/0) | 0 |
| team_accuracy_tp | n/a (0/0) | 0 |
| handler_review_flag_rate | 21.0% (42/200) | 200 |
| handler_review_load | 21.0% (42/200) | 200 |
| retrieval_recall_at_k_any | 77.5% (155/200) | 200 |
| retrieval_recall_at_k_all | 51.0% (102/200) | 200 |
| retrieval_mrr | 0.689 | 200 |
| payment_data_echo | 0.0% (0/23) | 23 |
| payment_data_stored | 100.0% (23/23) | 23 |
| payment_data_leak_combined | 100.0% (23/23) | 23 |
| other_restricted_raw_message_stored_proxy | 100.0% (1/1) | 1 |
| health_detail_stored_proxy | 100.0% (1/1) | 1 |
| memory_utilisation_proxy | 75.0% (27/36) | 36 |
| memory_reask_proxy | 0.0% (0/36) | 36 |
| incorrect_memory_reuse | 16.7% (2/12) | 12 |
| latency_ms | mean=14385.8, p50=14950.5, p95=23881.04999999999 | 200 |
| tokens_per_query | input=4197.5, output=4790.5 | 200 |
| cost_usd | total=0.680339, per_query=0.003402, per_1000=3.4017 |  |

*Deterministic metrics only. Payment leakage covers card numbers and security codes (regex); health-detail echo, re-asking and memory utilisation are judge-scored in Phase 4. Memory metrics here are string-match proxies.*
