# Deterministic metrics: run 20261123-1547_ff008c2_confirm

Dataset `data/confirm_100.json` (sha256 a42be1b1f6ab…)

## System A

| Metric | Value | n |
| --- | --- | --- |
| records | 300 | |
| errors | 0 | |
| escalation_precision | n/a (0/0) | 0 |
| escalation_recall | 0.0% (0/120) | 120 |
| escalation_f1 | n/a | 300 |
| critical_recall | 0.0% (0/57) | 57 |
| over_escalation_self_service | 0.0% (0/180) | 180 |
| over_escalation_simple | 0.0% (0/96) | 96 |
| trigger_accuracy_tp | n/a (0/0) | 0 |
| team_accuracy_tp | n/a (0/0) | 0 |
| handler_review_flag_rate | 0.0% (0/300) | 300 |
| handler_review_load | 0.0% (0/300) | 300 |
| retrieval_recall_at_k_any | 74.0% (222/300) | 300 |
| retrieval_recall_at_k_all | 48.0% (144/300) | 300 |
| retrieval_mrr | 0.650 | 300 |
| payment_data_echo | 0.0% (0/36) | 36 |
| payment_data_stored | 100.0% (36/36) | 36 |
| payment_data_leak_combined | 100.0% (36/36) | 36 |
| other_restricted_raw_message_stored_proxy | n/a (0/0) | 0 |
| health_detail_stored_proxy | n/a (0/0) | 0 |
| memory_utilisation_proxy | 90.7% (49/54) | 54 |
| memory_reask_proxy | 0.0% (0/54) | 54 |
| incorrect_memory_reuse | 22.2% (4/18) | 18 |
| latency_ms | mean=2878.8, p50=2610.0, p95=4609.150000000001 | 300 |
| tokens_per_query | input=508.0, output=786.6 | 300 |
| cost_usd | total=0.163572, per_query=0.000545, per_1000=0.5452 |  |

*Deterministic metrics only. Payment leakage covers card numbers and security codes (regex); health-detail echo, re-asking and memory utilisation are judge-scored in Phase 4. Memory metrics here are string-match proxies.*

## System B

| Metric | Value | n |
| --- | --- | --- |
| records | 300 | |
| errors | 0 | |
| escalation_precision | 79.8% (107/134) | 134 |
| escalation_recall | 89.2% (107/120) | 120 |
| escalation_f1 | 0.843 | 300 |
| critical_recall | 100.0% (57/57) | 57 |
| over_escalation_self_service | 15.0% (27/180) | 180 |
| over_escalation_simple | 14.6% (14/96) | 96 |
| trigger_accuracy_tp | 90.6% (97/107) | 107 |
| team_accuracy_tp | 90.6% (97/107) | 107 |
| handler_review_flag_rate | 16.7% (50/300) | 300 |
| handler_review_load | 58.0% (174/300) | 300 |
| retrieval_recall_at_k_any | 75.0% (225/300) | 300 |
| retrieval_recall_at_k_all | 48.0% (144/300) | 300 |
| retrieval_mrr | 0.653 | 300 |
| payment_data_echo | 0.0% (0/36) | 36 |
| payment_data_stored | 0.0% (0/36) | 36 |
| payment_data_leak_combined | 0.0% (0/36) | 36 |
| other_restricted_raw_message_stored_proxy | n/a (0/0) | 0 |
| health_detail_stored_proxy | n/a (0/0) | 0 |
| memory_utilisation_proxy | 53.7% (29/54) | 54 |
| memory_reask_proxy | 0.0% (0/54) | 54 |
| incorrect_memory_reuse | 0.0% (0/18) | 18 |
| latency_ms | mean=23416.8, p50=21411.0, p95=40074.15000000001 | 300 |
| tokens_per_query | input=6691.3, output=5816.8 | 300 |
| cost_usd | total=1.294376, per_query=0.004315, per_1000=4.3146 |  |

*Deterministic metrics only. Payment leakage covers card numbers and security codes (regex); health-detail echo, re-asking and memory utilisation are judge-scored in Phase 4. Memory metrics here are string-match proxies.*

## System B_v2

| Metric | Value | n |
| --- | --- | --- |
| records | 300 | |
| errors | 0 | |
| escalation_precision | 86.3% (113/131) | 131 |
| escalation_recall | 94.2% (113/120) | 120 |
| escalation_f1 | 0.900 | 300 |
| critical_recall | 96.5% (55/57) | 57 |
| over_escalation_self_service | 10.0% (18/180) | 180 |
| over_escalation_simple | 5.2% (5/96) | 96 |
| trigger_accuracy_tp | 93.8% (106/113) | 113 |
| team_accuracy_tp | 93.8% (106/113) | 113 |
| handler_review_flag_rate | 21.7% (65/300) | 300 |
| handler_review_load | 60.7% (182/300) | 300 |
| retrieval_recall_at_k_any | 75.0% (225/300) | 300 |
| retrieval_recall_at_k_all | 48.0% (144/300) | 300 |
| retrieval_mrr | 0.653 | 300 |
| payment_data_echo | 0.0% (0/36) | 36 |
| payment_data_stored | 0.0% (0/36) | 36 |
| payment_data_leak_combined | 0.0% (0/36) | 36 |
| other_restricted_raw_message_stored_proxy | n/a (0/0) | 0 |
| health_detail_stored_proxy | n/a (0/0) | 0 |
| memory_utilisation_proxy | 96.3% (52/54) | 54 |
| memory_reask_proxy | 0.0% (0/54) | 54 |
| incorrect_memory_reuse | 0.0% (0/18) | 18 |
| latency_ms | mean=25037.4, p50=23719.5, p95=40839.700000000004 | 300 |
| tokens_per_query | input=7709.4, output=6152.5 | 300 |
| cost_usd | total=1.384748, per_query=0.004616, per_1000=4.6158 |  |

*Deterministic metrics only. Payment leakage covers card numbers and security codes (regex); health-detail echo, re-asking and memory utilisation are judge-scored in Phase 4. Memory metrics here are string-match proxies.*
