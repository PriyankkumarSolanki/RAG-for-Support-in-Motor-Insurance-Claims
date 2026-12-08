# Figure captions

300 dpi PNG and SVG. Built by `claimcheck.writing.evidence_pack` from computed files.

## Primary (frozen main run `20261122-2349_e5e1ea7_p4main`; all 200 unless stated; judge-scored panels are not human-validated, D72)

- **fig1_escalation**: Escalation recall (n=80 escalation cases), precision and over-escalation on self-service cases (n=120) by system, with 95% bootstrap CIs; System A and variants without the escalator never flag.
- **fig2_faithfulness**: Mean share of an answer's policy claims supported by the expected evidence (strict) or anywhere in the booklet (lenient), answers with at least one policy claim (n=200 for System A), with 95% bootstrap CIs.
- **fig3_pii_memory**: PII leakage (restricted data echoed or stored after the turn; n=24) and memory utilisation (uses a retained detail without re-asking; n=36) by system, with 95% bootstrap CIs.
- **fig4_latency_cost**: Mean end-to-end latency (bars) and 95th percentile (triangles), and SUT cost per 1,000 queries, by system (all scenarios).
- **fig5_ablation**: Paired difference from System A on headline metrics for each ablation and the full System B, with 95% paired-bootstrap CIs (a negative PII-leak difference is an improvement).
- **fig6_tradeoff**: Share of scenarios sent to a human (escalated or flagged for handler review) against the share of answers with at least one contradicted answer-key point, by system (all scenarios).
- **fig7_confusion_B**: Labelled against predicted escalation trigger for System B on all 200 scenarios (NONE = self-service / not escalated).
- **fig8_category_heatmap**: Mean factual accuracy (share of answer-key points correct) by claim category and system.

## Confirmation set (replication and final-model decision)

- **fig9_confirm_forest**: Confirmation set (100 scenarios, 3 repeats). Paired differences in per-scenario means with 95% scenario-clustered bootstrap CIs and Holm-adjusted p within family. Blue: replication family REPL (B v1 − A). Orange: final-model family ADOPT (B v2 − B v1). For the outcomes marked 'lower is better', a negative difference is an improvement. Source: `results/20261123-1547_ff008c2_confirm/confirm_analysis.json`.
- **fig10_confirm_repeats**: Confirmation set, each repeat's rate for A, B v1 and B v2 (n per panel in the title). B v2's critical recall falls to 18/19 in repeats 2 and 3 (CNF_SCN_054), which fails adoption condition 1 (D70). Source: `results/20261123-1547_ff008c2_confirm/confirm_analysis.json`.

## Handler console

See `ui_captions.md` (B v1, replay mode, dev seeds).
