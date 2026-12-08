# Tables

Built by `uv run --with python-docx python -m claimcheck.writing.evidence_pack` from computed files. Each table is in Markdown, CSV and Word.

- `T1_primary_all200`: A vs B v1, all 200 (primary)
- `T2_primary_test178`: A vs B v1, test 178 (primary)
- `T3_paired_tests_all200`: Paired tests, B v1 vs A, all 200 (primary)
- `T4_ablation_all200`: Each control's paired difference from A, all 200 (primary)
- `T5_confirm_metrics`: Confirmation set: mean over 3 repeats [each repeat] (replication and final-model decision)
- `T6_confirm_tests`: Confirmation set: pre-registered tests (Wilcoxon on per-scenario means, Holm within family)
- `T7_adoption_rule`: Pre-registered adoption rule (final-model decision)
- `T8_a9_posthoc_test178`: POST HOC: B v2 on the test 178 beside the frozen A and B v1 (A9, reference only)
