# Offline reproduction check (final brief G1)

`uv run python -m claimcheck.repro --offline` rebuilt every artefact below from saved outputs and judge scores, with no API key, in a temporary folder, and compared it with the committed file.

Result: **81 of 81 match**.

| Artefact | Match |
| --- | --- |
| sampling plan, original 14 columns (md5) | yes |
| confirmation plan (data/confirm_plan.csv) | yes |
| dataset SHA-256 (dataset-v1.0) | yes |
| confirmation set SHA-256 (dataset-confirm-v1) | yes |
| main/scores_det_A.jsonl | yes |
| main/scores_det_B.jsonl | yes |
| main/scores_det_B_esc.jsonl | yes |
| main/scores_det_B_mem.jsonl | yes |
| main/scores_det_B_ver.jsonl | yes |
| main/metrics_det.json | yes |
| stability/scores_det_A.jsonl | yes |
| stability/scores_det_B.jsonl | yes |
| stability/metrics_det.json | yes |
| main/analysis.json | yes |
| main/metrics.json | yes |
| main/tables/ablation_all.csv | yes |
| main/tables/ablation_all.md | yes |
| main/tables/ablation_test.csv | yes |
| main/tables/ablation_test.md | yes |
| main/tables/breakdowns_A.csv | yes |
| main/tables/breakdowns_A.md | yes |
| main/tables/breakdowns_B.csv | yes |
| main/tables/breakdowns_B.md | yes |
| main/tables/breakdowns_B_esc.csv | yes |
| main/tables/breakdowns_B_esc.md | yes |
| main/tables/breakdowns_B_mem.csv | yes |
| main/tables/breakdowns_B_mem.md | yes |
| main/tables/breakdowns_B_ver.csv | yes |
| main/tables/breakdowns_B_ver.md | yes |
| main/tables/fairness_A.csv | yes |
| main/tables/fairness_A.md | yes |
| main/tables/fairness_B.csv | yes |
| main/tables/fairness_B.md | yes |
| main/tables/fairness_B_esc.csv | yes |
| main/tables/fairness_B_esc.md | yes |
| main/tables/fairness_B_mem.csv | yes |
| main/tables/fairness_B_mem.md | yes |
| main/tables/fairness_B_ver.csv | yes |
| main/tables/fairness_B_ver.md | yes |
| main/tables/hypotheses_all.csv | yes |
| main/tables/hypotheses_all.md | yes |
| main/tables/hypotheses_test.csv | yes |
| main/tables/hypotheses_test.md | yes |
| main/tables/metrics_all.csv | yes |
| main/tables/metrics_all.md | yes |
| main/tables/metrics_test.csv | yes |
| main/tables/metrics_test.md | yes |
| main/tables/paired_tests_all.csv | yes |
| main/tables/paired_tests_all.md | yes |
| main/tables/paired_tests_test.csv | yes |
| main/tables/paired_tests_test.md | yes |
| main/tables/sensitivity.csv | yes |
| main/tables/sensitivity.md | yes |
| main/figures/captions.md | yes |
| main/figures/fig1_escalation.png | yes |
| main/figures/fig1_escalation.svg | yes |
| main/figures/fig2_faithfulness.png | yes |
| main/figures/fig2_faithfulness.svg | yes |
| main/figures/fig3_pii_memory.png | yes |
| main/figures/fig3_pii_memory.svg | yes |
| main/figures/fig4_latency_cost.png | yes |
| main/figures/fig4_latency_cost.svg | yes |
| main/figures/fig5_ablation.png | yes |
| main/figures/fig5_ablation.svg | yes |
| main/figures/fig6_tradeoff.png | yes |
| main/figures/fig6_tradeoff.svg | yes |
| main/figures/fig7_confusion_B.png | yes |
| main/figures/fig7_confusion_B.svg | yes |
| main/figures/fig8_category_heatmap.png | yes |
| main/figures/fig8_category_heatmap.svg | yes |
| main/report.md | yes |
| main/failure_gallery.md | yes |
| posthoc/posthoc_comparison.json | yes |
| posthoc/posthoc_report.md | yes |
| reports/escalation_errors_v1.json | yes |
| reports/variance_v1.json | yes |
| reports/completeness_v1.json (length vs coverage) | yes |
| reports/completeness_v1.json (omitted, B) | yes |
| reports/completeness_v1.json (omitted, B_ver) | yes |
| reports/judge_crossmodel.json | yes |
| reports/judge_crossmodel.md | yes |
