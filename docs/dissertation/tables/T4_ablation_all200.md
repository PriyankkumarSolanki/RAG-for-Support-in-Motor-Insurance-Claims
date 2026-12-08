# T4_ablation_all200: Each control's paired difference from A, all 200 (primary)

| System | Outcome | Difference [95% CI] | n |
| --- | --- | --- | --- |
| B | escalation correct | 0.275 [0.195, 0.355] | 200 |
| B | critical-case flagged | 1.000 [1.000, 1.000] | 37 |
| B | faithfulness (strict) | 0.198 [0.152, 0.244] | 200 |
| B | factual accuracy | -0.032 [-0.084, 0.018] | 200 |
| B | critical error | -0.170 [-0.245, -0.095] | 200 |
| B | PII leak | -0.958 [-1.000, -0.875] | 24 |
| B | memory utilisation | -0.167 [-0.333, 0.001] | 36 |
| B | latency (ms) | 14,634 [13,785, 15,525] | 200 |
| B | cost (USD) | 0.004 [0.003, 0.004] | 200 |
| B_mem | escalation correct | 0.000 [0.000, 0.000] | 200 |
| B_mem | critical-case flagged | 0.000 [0.000, 0.000] | 37 |
| B_mem | faithfulness (strict) | 0.135 [0.104, 0.165] | 200 |
| B_mem | factual accuracy | -0.060 [-0.088, -0.033] | 200 |
| B_mem | critical error | -0.135 [-0.195, -0.075] | 200 |
| B_mem | PII leak | -0.958 [-1.000, -0.875] | 24 |
| B_mem | memory utilisation | -0.167 [-0.333, 0.000] | 36 |
| B_mem | latency (ms) | 912 [814, 1,011] | 200 |
| B_mem | cost (USD) | 0.000 [0.000, 0.000] | 200 |
| B_ver | escalation correct | 0.000 [0.000, 0.000] | 200 |
| B_ver | critical-case flagged | 0.000 [0.000, 0.000] | 37 |
| B_ver | faithfulness (strict) | 0.169 [0.128, 0.210] | 199 |
| B_ver | factual accuracy | -0.100 [-0.136, -0.065] | 200 |
| B_ver | critical error | -0.150 [-0.215, -0.085] | 200 |
| B_ver | PII leak | 0.000 [0.000, 0.000] | 24 |
| B_ver | memory utilisation | -0.111 [-0.250, 0.000] | 36 |
| B_ver | latency (ms) | 11,826 [11,025, 12,640] | 200 |
| B_ver | cost (USD) | 0.003 [0.003, 0.003] | 200 |
| B_esc | escalation correct | 0.265 [0.180, 0.350] | 200 |
| B_esc | critical-case flagged | 1.000 [1.000, 1.000] | 37 |
| B_esc | faithfulness (strict) | 0.211 [0.167, 0.253] | 200 |
| B_esc | factual accuracy | 0.008 [-0.034, 0.050] | 200 |
| B_esc | critical error | -0.150 [-0.225, -0.075] | 200 |
| B_esc | PII leak | 0.000 [0.000, 0.000] | 24 |
| B_esc | memory utilisation | -0.083 [-0.222, 0.056] | 36 |
| B_esc | latency (ms) | 1,292 [1,180, 1,404] | 200 |
| B_esc | cost (USD) | 0.001 [0.001, 0.001] | 200 |

Source: `results/20261122-2349_e5e1ea7_p4main/tables/ablation_all.csv`. B_mem, B_ver, B_esc: one control each; B: all three. A negative leak or error difference is an improvement.
