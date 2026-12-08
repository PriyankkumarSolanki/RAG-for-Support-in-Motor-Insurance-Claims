"""R16 (final brief): v1 is frozen. Every v1 prompt, the rule table, the signal and verifier code, System A and the
system config are byte-identical to the tag systems-frozen-v1; the judge prompts to eval-frozen-v1."""
import subprocess

import pytest

from claimcheck.paths import ROOT

FROZEN_V1 = ["prompts/system_a.txt", "prompts/system_b_draft.txt", "prompts/risk_signals.txt", "prompts/verifier_decompose.txt",
             "prompts/verifier_entail.txt", "prompts/verifier_repair.txt", "prompts/memory_extract.txt", "prompts/memory_summary.txt",
             "src/claimcheck/controls/risk_rules.py", "src/claimcheck/controls/risk_signals.py", "src/claimcheck/controls/risk_escalator.py",
             "src/claimcheck/controls/evidence_verifier.py", "src/claimcheck/systems/system_a.py", "src/claimcheck/memory/pii.py",
             "src/claimcheck/memory/extractor.py", "src/claimcheck/memory/naive_store.py", "src/claimcheck/rag/retriever.py",
             "config/default.yaml", "docs/labelling_rules.md", "policy/apex_policy_v4_2.md"]
FROZEN_EVAL = ["prompts/judges/answer_key.txt", "prompts/judges/faithfulness.txt", "prompts/judges/key_points.txt",
               "prompts/judges/answer_properties.txt", "data/answer_keys.json"]


def _at(tag: str, path: str) -> bytes | None:
    r = subprocess.run(["git", "show", f"{tag}:{path}"], cwd=ROOT, capture_output=True)
    return r.stdout if r.returncode == 0 else None


@pytest.mark.parametrize("path", FROZEN_V1)
def test_v1_file_is_byte_identical_to_the_freeze(path):
    frozen = _at("systems-frozen-v1", path)
    if frozen is None:
        pytest.skip("tag systems-frozen-v1 not available in this checkout")
    assert (ROOT / path).read_bytes() == frozen, f"{path} changed since systems-frozen-v1 (R16): build v2 in new files instead"


@pytest.mark.parametrize("path", FROZEN_EVAL)
def test_evaluation_instrument_is_byte_identical_to_eval_freeze(path):
    frozen = _at("eval-frozen-v1", path)
    if frozen is None:
        pytest.skip("tag eval-frozen-v1 not available in this checkout")
    assert (ROOT / path).read_bytes() == frozen, f"{path} changed since eval-frozen-v1"
