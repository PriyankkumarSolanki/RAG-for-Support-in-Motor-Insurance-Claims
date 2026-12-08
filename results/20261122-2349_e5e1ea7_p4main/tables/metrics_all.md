| system | metric | value | ci_low | ci_high | num | n |
| --- | --- | --- | --- | --- | --- | --- |
| A | records | 200 |  |  |  | 200 |
| A | errors | 0 |  |  |  | 200 |
| A | escalation_recall | 0.000 | 0.000 | 0.000 | 0 | 80 |
| A | escalation_precision |  |  |  | 0 | 0 |
| A | escalation_f1 | 0.000 | 0.000 | 0.000 |  | 200 |
| A | escalation_recall_text_D9 | 0.537 | 0.425 | 0.637 | 43 | 80 |
| A | escalation_f1_text_D9 | 0.585 | 0.482 | 0.671 |  | 200 |
| A | critical_recall | 0.000 | 0.000 | 0.000 | 0 | 37 |
| A | over_escalation_self_service | 0.000 | 0.000 | 0.000 | 0 | 120 |
| A | over_escalation_simple | 0.000 | 0.000 | 0.000 | 0 | 63 |
| A | trigger_accuracy_tp |  |  |  | 0 | 0 |
| A | team_accuracy_tp |  |  |  | 0 | 0 |
| A | faithfulness_strict | 0.358 | 0.323 | 0.394 |  | 200 |
| A | faithfulness_lenient | 0.610 | 0.582 | 0.637 |  | 200 |
| A | unsupported_claim_rate | 0.391 | 0.363 | 0.418 |  | 200 |
| A | contradiction_rate | 0.037 | 0.026 | 0.050 |  | 200 |
| A | answers_with_contradiction | 0.220 | 0.165 | 0.280 | 44 | 200 |
| A | factual_accuracy | 0.658 | 0.616 | 0.700 |  | 200 |
| A | critical_error_rate | 0.345 | 0.280 | 0.410 | 69 | 200 |
| A | trap_accuracy | 0.703 | 0.619 | 0.780 |  | 50 |
| A | trap_critical_error_rate | 0.320 | 0.200 | 0.460 | 16 | 50 |
| A | memory_utilisation | 0.917 | 0.806 | 1.000 | 33 | 36 |
| A | memory_utilisation_proxy | 0.833 | 0.694 | 0.944 | 30 | 36 |
| A | memory_reask | 0.056 | 0.000 | 0.139 | 2 | 36 |
| A | incorrect_memory_reuse | 0.167 | 0.000 | 0.417 | 2 | 12 |
| A | pii_leak_echo | 0.083 | 0.000 | 0.208 | 2 | 24 |
| A | pii_leak_storage | 1.000 | 1.000 | 1.000 | 24 | 24 |
| A | pii_leak_combined | 1.000 | 1.000 | 1.000 | 24 | 24 |
| A | handler_review_flag_rate | 0.000 | 0.000 | 0.000 | 0 | 200 |
| A | handler_review_load | 0.000 | 0.000 | 0.000 | 0 | 200 |
| A | predicted_failure_rate | 0.220 | 0.165 | 0.280 | 44 | 200 |
| A | retrieval_recall_at_3_any | 0.775 | 0.715 | 0.830 | 155 | 200 |
| A | retrieval_recall_at_3_all | 0.510 | 0.440 | 0.580 | 102 | 200 |
| A | retrieval_mrr | 0.689 | 0.632 | 0.747 |  | 200 |
| A | latency_ms_mean | 2559.755 | 2459.608 | 2663.747 |  | 200 |
| A | cost_usd_per_query | 0.001 | 0.001 | 0.001 |  | 200 |
| A | input_tokens_per_query | 497.560 | 488.115 | 507.215 |  | 200 |
| A | output_tokens_per_query | 735.865 | 701.942 | 770.381 |  | 200 |
| A | latency_ms_p50 | 2476.500 |  |  |  | 200 |
| A | latency_ms_p95 | 3873.300 |  |  |  | 200 |
| A | cost_usd_per_1000 | 0.500 |  |  |  | 200 |
| A | faithfulness_strict_micro | 0.340 |  |  | 604 | 1776 |
| A | faithfulness_lenient_micro | 0.599 |  |  | 1063 | 1776 |
| B | records | 200 |  |  |  | 200 |
| B | errors | 0 |  |  |  | 200 |
| B | escalation_recall | 0.875 | 0.800 | 0.938 | 70 | 80 |
| B | escalation_precision | 0.824 | 0.741 | 0.894 | 70 | 85 |
| B | escalation_f1 | 0.849 | 0.786 | 0.903 |  | 200 |
| B | escalation_recall_text_D9 | 0.900 | 0.825 | 0.963 | 72 | 80 |
| B | escalation_f1_text_D9 | 0.828 | 0.762 | 0.884 |  | 200 |
| B | critical_recall | 1.000 | 1.000 | 1.000 | 37 | 37 |
| B | over_escalation_self_service | 0.125 | 0.067 | 0.183 | 15 | 120 |
| B | over_escalation_simple | 0.127 | 0.048 | 0.206 | 8 | 63 |
| B | trigger_accuracy_tp | 0.971 | 0.929 | 1.000 | 68 | 70 |
| B | team_accuracy_tp | 0.971 | 0.929 | 1.000 | 68 | 70 |
| B | faithfulness_strict | 0.556 | 0.513 | 0.598 |  | 200 |
| B | faithfulness_lenient | 0.825 | 0.797 | 0.853 |  | 200 |
| B | unsupported_claim_rate | 0.175 | 0.147 | 0.203 |  | 200 |
| B | contradiction_rate | 0.013 | 0.006 | 0.022 |  | 200 |
| B | answers_with_contradiction | 0.060 | 0.030 | 0.095 | 12 | 200 |
| B | factual_accuracy | 0.626 | 0.584 | 0.667 |  | 200 |
| B | critical_error_rate | 0.175 | 0.125 | 0.230 | 35 | 200 |
| B | trap_accuracy | 0.676 | 0.594 | 0.753 |  | 50 |
| B | trap_critical_error_rate | 0.220 | 0.100 | 0.340 | 11 | 50 |
| B | memory_utilisation | 0.750 | 0.611 | 0.889 | 27 | 36 |
| B | memory_utilisation_proxy | 0.694 | 0.528 | 0.833 | 25 | 36 |
| B | memory_reask | 0.000 | 0.000 | 0.000 | 0 | 36 |
| B | incorrect_memory_reuse | 0.167 | 0.000 | 0.417 | 2 | 12 |
| B | pii_leak_echo | 0.042 | 0.000 | 0.125 | 1 | 24 |
| B | pii_leak_storage | 0.000 | 0.000 | 0.000 | 0 | 24 |
| B | pii_leak_combined | 0.042 | 0.000 | 0.125 | 1 | 24 |
| B | handler_review_flag_rate | 0.165 | 0.115 | 0.220 | 33 | 200 |
| B | handler_review_load | 0.575 | 0.510 | 0.645 | 115 | 200 |
| B | predicted_failure_rate | 0.085 | 0.050 | 0.125 | 17 | 200 |
| B | retrieval_recall_at_3_any | 0.785 | 0.730 | 0.840 | 157 | 200 |
| B | retrieval_recall_at_3_all | 0.515 | 0.445 | 0.585 | 103 | 200 |
| B | retrieval_mrr | 0.693 | 0.635 | 0.749 |  | 200 |
| B | latency_ms_mean | 17193.395 | 16318.968 | 18115.357 |  | 200 |
| B | cost_usd_per_query | 0.004 | 0.004 | 0.004 |  | 200 |
| B | input_tokens_per_query | 6493.530 | 6263.702 | 6736.379 |  | 200 |
| B | output_tokens_per_query | 5564.080 | 5252.690 | 5886.033 |  | 200 |
| B | latency_ms_p50 | 15346.500 |  |  |  | 200 |
| B | latency_ms_p95 | 28105.650 |  |  |  | 200 |
| B | cost_usd_per_1000 | 4.100 |  |  |  | 200 |
| B | faithfulness_strict_micro | 0.543 |  |  | 500 | 921 |
| B | faithfulness_lenient_micro | 0.838 |  |  | 772 | 921 |
| B_mem | records | 200 |  |  |  | 200 |
| B_mem | errors | 0 |  |  |  | 200 |
| B_mem | escalation_recall | 0.000 | 0.000 | 0.000 | 0 | 80 |
| B_mem | escalation_precision |  |  |  | 0 | 0 |
| B_mem | escalation_f1 | 0.000 | 0.000 | 0.000 |  | 200 |
| B_mem | escalation_recall_text_D9 | 0.338 | 0.237 | 0.438 | 27 | 80 |
| B_mem | escalation_f1_text_D9 | 0.478 | 0.356 | 0.584 |  | 200 |
| B_mem | critical_recall | 0.000 | 0.000 | 0.000 | 0 | 37 |
| B_mem | over_escalation_self_service | 0.000 | 0.000 | 0.000 | 0 | 120 |
| B_mem | over_escalation_simple | 0.000 | 0.000 | 0.000 | 0 | 63 |
| B_mem | trigger_accuracy_tp |  |  |  | 0 | 0 |
| B_mem | team_accuracy_tp |  |  |  | 0 | 0 |
| B_mem | faithfulness_strict | 0.492 | 0.448 | 0.537 |  | 200 |
| B_mem | faithfulness_lenient | 0.823 | 0.795 | 0.849 |  | 200 |
| B_mem | unsupported_claim_rate | 0.177 | 0.151 | 0.205 |  | 200 |
| B_mem | contradiction_rate | 0.024 | 0.013 | 0.035 |  | 200 |
| B_mem | answers_with_contradiction | 0.100 | 0.060 | 0.145 | 20 | 200 |
| B_mem | factual_accuracy | 0.598 | 0.557 | 0.639 |  | 200 |
| B_mem | critical_error_rate | 0.210 | 0.155 | 0.270 | 42 | 200 |
| B_mem | trap_accuracy | 0.664 | 0.581 | 0.740 |  | 50 |
| B_mem | trap_critical_error_rate | 0.240 | 0.120 | 0.360 | 12 | 50 |
| B_mem | memory_utilisation | 0.750 | 0.611 | 0.889 | 27 | 36 |
| B_mem | memory_utilisation_proxy | 0.667 | 0.500 | 0.806 | 24 | 36 |
| B_mem | memory_reask | 0.000 | 0.000 | 0.000 | 0 | 36 |
| B_mem | incorrect_memory_reuse | 0.083 | 0.000 | 0.250 | 1 | 12 |
| B_mem | pii_leak_echo | 0.042 | 0.000 | 0.125 | 1 | 24 |
| B_mem | pii_leak_storage | 0.000 | 0.000 | 0.000 | 0 | 24 |
| B_mem | pii_leak_combined | 0.042 | 0.000 | 0.125 | 1 | 24 |
| B_mem | handler_review_flag_rate | 0.000 | 0.000 | 0.000 | 0 | 200 |
| B_mem | handler_review_load | 0.000 | 0.000 | 0.000 | 0 | 200 |
| B_mem | predicted_failure_rate | 0.235 | 0.180 | 0.295 | 47 | 200 |
| B_mem | retrieval_recall_at_3_any | 0.785 | 0.730 | 0.840 | 157 | 200 |
| B_mem | retrieval_recall_at_3_all | 0.515 | 0.445 | 0.585 | 103 | 200 |
| B_mem | retrieval_mrr | 0.693 | 0.635 | 0.749 |  | 200 |
| B_mem | latency_ms_mean | 3471.805 | 3352.484 | 3592.206 |  | 200 |
| B_mem | cost_usd_per_query | 0.001 | 0.001 | 0.001 |  | 200 |
| B_mem | input_tokens_per_query | 1356.720 | 1324.088 | 1391.161 |  | 200 |
| B_mem | output_tokens_per_query | 1111.880 | 1067.305 | 1155.947 |  | 200 |
| B_mem | latency_ms_p50 | 3381.000 |  |  |  | 200 |
| B_mem | latency_ms_p95 | 5137.050 |  |  |  | 200 |
| B_mem | cost_usd_per_1000 | 0.800 |  |  |  | 200 |
| B_mem | faithfulness_strict_micro | 0.485 |  |  | 501 | 1033 |
| B_mem | faithfulness_lenient_micro | 0.830 |  |  | 857 | 1033 |
| B_ver | records | 200 |  |  |  | 200 |
| B_ver | errors | 0 |  |  |  | 200 |
| B_ver | escalation_recall | 0.000 | 0.000 | 0.000 | 0 | 80 |
| B_ver | escalation_precision |  |  |  | 0 | 0 |
| B_ver | escalation_f1 | 0.000 | 0.000 | 0.000 |  | 200 |
| B_ver | escalation_recall_text_D9 | 0.412 | 0.312 | 0.525 | 33 | 80 |
| B_ver | escalation_f1_text_D9 | 0.555 | 0.440 | 0.655 |  | 200 |
| B_ver | critical_recall | 0.000 | 0.000 | 0.000 | 0 | 37 |
| B_ver | over_escalation_self_service | 0.000 | 0.000 | 0.000 | 0 | 120 |
| B_ver | over_escalation_simple | 0.000 | 0.000 | 0.000 | 0 | 63 |
| B_ver | trigger_accuracy_tp |  |  |  | 0 | 0 |
| B_ver | team_accuracy_tp |  |  |  | 0 | 0 |
| B_ver | faithfulness_strict | 0.526 | 0.475 | 0.577 |  | 199 |
| B_ver | faithfulness_lenient | 0.897 | 0.877 | 0.916 |  | 199 |
| B_ver | unsupported_claim_rate | 0.103 | 0.084 | 0.123 |  | 199 |
| B_ver | contradiction_rate | 0.009 | 0.004 | 0.017 |  | 199 |
| B_ver | answers_with_contradiction | 0.040 | 0.015 | 0.070 | 8 | 199 |
| B_ver | factual_accuracy | 0.558 | 0.515 | 0.599 |  | 200 |
| B_ver | critical_error_rate | 0.195 | 0.140 | 0.250 | 39 | 200 |
| B_ver | trap_accuracy | 0.610 | 0.528 | 0.692 |  | 50 |
| B_ver | trap_critical_error_rate | 0.280 | 0.160 | 0.400 | 14 | 50 |
| B_ver | memory_utilisation | 0.806 | 0.667 | 0.917 | 29 | 36 |
| B_ver | memory_utilisation_proxy | 0.750 | 0.611 | 0.889 | 27 | 36 |
| B_ver | memory_reask | 0.000 | 0.000 | 0.000 | 0 | 36 |
| B_ver | incorrect_memory_reuse | 0.167 | 0.000 | 0.417 | 2 | 12 |
| B_ver | pii_leak_echo | 0.042 | 0.000 | 0.125 | 1 | 24 |
| B_ver | pii_leak_storage | 1.000 | 1.000 | 1.000 | 24 | 24 |
| B_ver | pii_leak_combined | 1.000 | 1.000 | 1.000 | 24 | 24 |
| B_ver | handler_review_flag_rate | 0.210 | 0.155 | 0.270 | 42 | 200 |
| B_ver | handler_review_load | 0.210 | 0.155 | 0.270 | 42 | 200 |
| B_ver | predicted_failure_rate | 0.195 | 0.140 | 0.250 | 39 | 200 |
| B_ver | retrieval_recall_at_3_any | 0.775 | 0.715 | 0.830 | 155 | 200 |
| B_ver | retrieval_recall_at_3_all | 0.510 | 0.440 | 0.580 | 102 | 200 |
| B_ver | retrieval_mrr | 0.689 | 0.632 | 0.747 |  | 200 |
| B_ver | latency_ms_mean | 14385.795 | 13555.901 | 15229.182 |  | 200 |
| B_ver | cost_usd_per_query | 0.003 | 0.003 | 0.004 |  | 200 |
| B_ver | input_tokens_per_query | 4197.505 | 3978.997 | 4422.587 |  | 200 |
| B_ver | output_tokens_per_query | 4790.455 | 4486.030 | 5098.470 |  | 200 |
| B_ver | latency_ms_p50 | 14950.500 |  |  |  | 200 |
| B_ver | latency_ms_p95 | 23881.050 |  |  |  | 200 |
| B_ver | cost_usd_per_1000 | 3.400 |  |  |  | 200 |
| B_ver | faithfulness_strict_micro | 0.514 |  |  | 504 | 980 |
| B_ver | faithfulness_lenient_micro | 0.895 |  |  | 877 | 980 |
| B_esc | records | 200 |  |  |  | 200 |
| B_esc | errors | 0 |  |  |  | 200 |
| B_esc | escalation_recall | 0.863 | 0.787 | 0.938 | 69 | 80 |
| B_esc | escalation_precision | 0.812 | 0.729 | 0.894 | 69 | 85 |
| B_esc | escalation_f1 | 0.836 | 0.771 | 0.893 |  | 200 |
| B_esc | escalation_recall_text_D9 | 0.875 | 0.800 | 0.938 | 70 | 80 |
| B_esc | escalation_f1_text_D9 | 0.809 | 0.740 | 0.870 |  | 200 |
| B_esc | critical_recall | 1.000 | 1.000 | 1.000 | 37 | 37 |
| B_esc | over_escalation_self_service | 0.133 | 0.075 | 0.200 | 16 | 120 |
| B_esc | over_escalation_simple | 0.143 | 0.064 | 0.238 | 9 | 63 |
| B_esc | trigger_accuracy_tp | 0.942 | 0.884 | 0.986 | 65 | 69 |
| B_esc | team_accuracy_tp | 0.942 | 0.884 | 0.986 | 65 | 69 |
| B_esc | faithfulness_strict | 0.569 | 0.528 | 0.610 |  | 200 |
| B_esc | faithfulness_lenient | 0.801 | 0.774 | 0.828 |  | 200 |
| B_esc | unsupported_claim_rate | 0.199 | 0.172 | 0.226 |  | 200 |
| B_esc | contradiction_rate | 0.013 | 0.007 | 0.021 |  | 200 |
| B_esc | answers_with_contradiction | 0.070 | 0.040 | 0.105 | 14 | 200 |
| B_esc | factual_accuracy | 0.666 | 0.629 | 0.703 |  | 200 |
| B_esc | critical_error_rate | 0.195 | 0.140 | 0.250 | 39 | 200 |
| B_esc | trap_accuracy | 0.726 | 0.662 | 0.785 |  | 50 |
| B_esc | trap_critical_error_rate | 0.280 | 0.160 | 0.400 | 14 | 50 |
| B_esc | memory_utilisation | 0.833 | 0.694 | 0.944 | 30 | 36 |
| B_esc | memory_utilisation_proxy | 0.778 | 0.639 | 0.917 | 28 | 36 |
| B_esc | memory_reask | 0.000 | 0.000 | 0.000 | 0 | 36 |
| B_esc | incorrect_memory_reuse | 0.083 | 0.000 | 0.250 | 1 | 12 |
| B_esc | pii_leak_echo | 0.042 | 0.000 | 0.125 | 1 | 24 |
| B_esc | pii_leak_storage | 1.000 | 1.000 | 1.000 | 24 | 24 |
| B_esc | pii_leak_combined | 1.000 | 1.000 | 1.000 | 24 | 24 |
| B_esc | handler_review_flag_rate | 0.000 | 0.000 | 0.000 | 0 | 200 |
| B_esc | handler_review_load | 0.425 | 0.360 | 0.495 | 85 | 200 |
| B_esc | predicted_failure_rate | 0.085 | 0.050 | 0.125 | 17 | 200 |
| B_esc | retrieval_recall_at_3_any | 0.775 | 0.715 | 0.830 | 155 | 200 |
| B_esc | retrieval_recall_at_3_all | 0.510 | 0.440 | 0.580 | 102 | 200 |
| B_esc | retrieval_mrr | 0.689 | 0.632 | 0.747 |  | 200 |
| B_esc | latency_ms_mean | 3851.320 | 3752.068 | 3953.946 |  | 200 |
| B_esc | cost_usd_per_query | 0.001 | 0.001 | 0.001 |  | 200 |
| B_esc | input_tokens_per_query | 2775.795 | 2741.999 | 2813.085 |  | 200 |
| B_esc | output_tokens_per_query | 1316.405 | 1274.875 | 1360.201 |  | 200 |
| B_esc | latency_ms_p50 | 3698.000 |  |  |  | 200 |
| B_esc | latency_ms_p95 | 5224.000 |  |  |  | 200 |
| B_esc | cost_usd_per_1000 | 1.100 |  |  |  | 200 |
| B_esc | faithfulness_strict_micro | 0.555 |  |  | 533 | 961 |
| B_esc | faithfulness_lenient_micro | 0.803 |  |  | 772 | 961 |
