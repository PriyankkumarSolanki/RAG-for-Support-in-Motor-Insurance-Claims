# Appendix H: Ethics summary

- **Data:** every scenario, customer, vehicle, registration (fictional ZZ prefix), claim reference and policy clause is
  fictional; no personal data was collected or processed (R6). Card numbers are obviously fake (1234 5678 9012 3456).
- **Keys and accounts:** API keys are read only from `.env`, never printed, logged or committed; no account or payment action
  was taken by the AI assistant.
- **Fairness:** the escalation rules use no protected characteristic; the signal prompt forbids inferring vulnerability from
  age, name, nationality, language ability, writing style or postcode; escalation rates by persona are tested with Fisher's
  exact test (Phase 4 fairness tables).
- **Privacy by design:** the Memory Governor never stores payment data or health details beyond an injury flag, and supports
  erasure (GEN_COND_4.9); the leakage metric checks both what is repeated and what is stored.
- **Human oversight:** every reply is a draft for a claims handler; escalated replies never decide or decline cover.
- **Limits of the prototype:** research prototype, fictional policy, not insurance advice; never deployed.
