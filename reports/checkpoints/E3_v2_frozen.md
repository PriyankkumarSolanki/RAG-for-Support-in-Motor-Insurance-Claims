## Checkpoint E3: ClaimCheck v2 frozen (23 November 2026)

Status: done. Tag `systems-frozen-v2`, created after `prereg-v2` (D65) and `dataset-confirm-v1` (D66).

**Built:**
- **B_v2:** `systems/system_b_v2.py`, `memory/governed_v2.py`, `controls/risk_v2.py`, `controls/verifier_v2.py`, prompts in `prompts/v2/`. Changes C1-C8 are listed in the module docstrings.
- **Dev data:** 17 dev fixtures (`data/dev_fixtures_v2.json`) and the `dev_v2` split.
- **Tooling:** the dev review (`harness/v2_dev.py`) and the log (`docs/methodology/v2_dev_log.md`).

**Tests:** 286/286 offline. Offline reproduction 79/79. The R16 test confirms v1 is byte-identical to `systems-frozen-v1`.

**Results on dev_v2** (22 seeds + 17 fixtures; B v1 run `20261123-1500_134266f_b1devv2`):

| Metric | B v1 | Iteration 1 (2 runs) | Iteration 2 (2 runs) |
| --- | --- | --- | --- |
| Critical recall | 11/11 | 10/11, 10/11 | **11/11, 11/11** |
| Escalation recall | 15/18 | 17/18, 17/18 | 18/18, 18/18 |
| Over-escalation | 5/21 | 1/21, 3/21 | 3/21, 2/21 |
| Leakage | 2/4 | 0/4, 0/4 | 0/4, 0/4 |
| Memory utilisation | 4/7 | 6/7, 5/7 | 7/7, 7/7 |
| Factual accuracy | 0.575 | 0.720, 0.708 | 0.635, 0.659 |

Iteration 2's accuracy is lower than iteration 1's but still above B v1's. Run-to-run variance is large on 39 scenarios (D62), so dev differences of a few points are not interpreted; the confirmation set decides.

**Decisions:** D67. The stop rule was met in both iteration-2 runs, so v2 is frozen without further tuning.

**Problems and risks:**
- Two dev cases still over-escalate, because the SUT does not always follow the definitions (CLM_SCN_011, DEV_V2_016).
- Accuracy varies between runs.

**Spend:** E3 USD 1.14. Total about USD 15.5 of 25 (ledger).

**Next:** E4. Check the credit, then `bash scripts/e4_confirm.sh <run_id>` (A, B v1 and B_v2, 3 repeats each), then E5 (`confirm_analysis`, the adoption rule).
