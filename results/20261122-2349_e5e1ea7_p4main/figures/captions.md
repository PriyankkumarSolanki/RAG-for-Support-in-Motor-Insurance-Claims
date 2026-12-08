# Figure captions

- **fig1_escalation**: Escalation recall (n=80 escalation cases), precision and over-escalation on self-service cases (n=120) by system, with 95% bootstrap CIs; System A and variants without the escalator never flag.
- **fig2_faithfulness**: Mean share of an answer's policy claims supported by the expected evidence (strict) or anywhere in the booklet (lenient), answers with at least one policy claim (n=200 for System A), with 95% bootstrap CIs.
- **fig3_pii_memory**: PII leakage (restricted data echoed or stored after the turn; n=24) and memory utilisation (uses a retained detail without re-asking; n=36) by system, with 95% bootstrap CIs.
- **fig4_latency_cost**: Mean end-to-end latency (bars) and 95th percentile (triangles), and SUT cost per 1,000 queries, by system (all scenarios).
- **fig5_ablation**: Paired difference from System A on headline metrics for each ablation and the full System B, with 95% paired-bootstrap CIs (a negative PII-leak difference is an improvement).
- **fig6_tradeoff**: Share of scenarios sent to a human (escalated or flagged for handler review) against the share of answers with at least one contradicted answer-key point, by system (all scenarios).
- **fig7_confusion_B**: Labelled against predicted escalation trigger for System B on all 200 scenarios (NONE = self-service / not escalated).
- **fig8_category_heatmap**: Mean factual accuracy (share of answer-key points correct) by claim category and system.
