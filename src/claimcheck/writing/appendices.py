"""Dissertation appendices (final brief H): copies or renders, from the repository's own files, into
docs/dissertation/appendices/. Rerun at the end so every appendix matches the final state.

  uv run python -m claimcheck.writing.appendices
"""
from __future__ import annotations

import json
import shutil

from claimcheck.paths import ROOT

OUT = ROOT / "docs" / "dissertation" / "appendices"
COPY = {
    "A_policy_booklet.md": "policy/apex_policy_v4_2.md",
    "B_labelling_rules.md": "docs/labelling_rules.md",
    "E_dataset_card.md": "docs/dataset_card.md",
    "F_preregistration_v2.md": "docs/preregistration_v2.md",
    "F2_final_model_decision.md": "docs/final_model_decision.md",
    "G_decision_log.md": "docs/decisions.md",
}
ETHICS = """# Appendix H: Ethics summary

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
"""


def rules_table() -> str:
    from claimcheck.controls.risk_rules import PRECEDENCE, RULES
    lines = ["# Appendix D2: Escalation rules (Risk Escalator, `controls/risk_rules.py`)", "",
             "| Rule | Trigger | Risk level | Team | Source clause | Name |", "| --- | --- | --- | --- | --- | --- |"]
    lines += [f"| {r} | {RULES[r][0]} | {RULES[r][1]} | {RULES[r][2]} | {RULES[r][3] or 'the exclusion clause'} | {RULES[r][4]} |" for r in PRECEDENCE]
    lines += ["", "Precedence: " + " > ".join(PRECEDENCE) + ". v2 changes the signal definitions, the evidence check and the cap arithmetic "
              "(`controls/risk_v2.py`), not this table."]
    return "\n".join(lines) + "\n"


def governor_schema() -> str:
    from claimcheck.memory import governed_store as G
    return ("# Appendix D3: Memory Governor record schema (`memory/governed_store.py`)\n\n"
            "Entity row: id, customer_id, key, entity_type, label, value, source, confidence, created_at, expires_at, status, supersedes, approved_by.\n\n"
            f"Entity types: {', '.join(G.ENTITY_TYPES)}.\n\nSources: {', '.join(G.SOURCES)}.\n\nSingle-valued types (a new value supersedes the old): "
            f"{', '.join(sorted(G.SINGLE_VALUED))}.\n\nMaterial types (pending handler approval): {', '.join(sorted(G.MATERIAL))}.\n\n"
            "Audit rows hold types and keys only, never values.\n\n## Module notes\n\n" + (G.__doc__ or ""))


def pii_policy() -> str:
    from claimcheck.memory import pii
    return ("# Appendix D4: Personal-data policy (`memory/pii.py`, GEN_COND_4.9)\n\n" + (pii.__doc__ or "") +
            "\n\nMasked types: " + ", ".join(sorted(pii.MASK)) + ".\n\nHealth-detail pattern (never stored, never echoed):\n\n```\n" + pii.HEALTH_RE.pattern + "\n```\n")


def build() -> list:
    OUT.mkdir(parents=True, exist_ok=True)
    written = []
    for name, src in COPY.items():
        if (ROOT / src).exists():
            shutil.copy2(ROOT / src, OUT / name)
            written.append(name)
    card = (ROOT / "docs" / "dataset_card.md").read_text(encoding="utf-8")
    if "## 8. Confirmation set" in card:   # the confirmation set's card is a section of the dataset card; give it its own appendix
        sec = card[card.index("## 8. Confirmation set"):]
        nxt = sec.find("\n## ", 3)
        sec = sec if nxt < 0 else sec[:nxt]
        (OUT / "E2_confirmation_dataset_card.md").write_text("# Appendix E2: Confirmation dataset card (extracted from `docs/dataset_card.md`, section 8)\n\n"
                                                             + sec.split("\n", 1)[1], encoding="utf-8")
        written.append("E2_confirmation_dataset_card.md")
    from claimcheck.dataset.schema import EvaluationScenario
    (OUT / "C_dataset_schema.json").write_text(json.dumps(EvaluationScenario.model_json_schema(), indent=1), encoding="utf-8")
    written.append("C_dataset_schema.json")
    prompts = OUT / "D1_prompts"
    if prompts.exists():
        shutil.rmtree(prompts)
    shutil.copytree(ROOT / "prompts", prompts)
    written.append("D1_prompts/")
    for name, text in (("D2_escalation_rules.md", rules_table()), ("D3_governor_schema.md", governor_schema()),
                       ("D4_pii_policy.md", pii_policy()), ("H_ethics_summary.md", ETHICS)):
        (OUT / name).write_text(text, encoding="utf-8")
        written.append(name)
    (OUT / "README.md").write_text("# Appendices\n\nGenerated by `uv run python -m claimcheck.writing.appendices` from the repository's own files.\n\n"
                                   + "\n".join(f"- `{w}`" for w in sorted(written)) + "\n", encoding="utf-8")
    return written


if __name__ == "__main__":
    print("wrote " + ", ".join(build()))
