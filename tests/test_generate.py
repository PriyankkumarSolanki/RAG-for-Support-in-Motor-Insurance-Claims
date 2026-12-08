"""Offline tests of the generation pipeline (no API key needed). Run: python tests/test_generate.py"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
from claimcheck.dataset import generate  # noqa: E402
from claimcheck.dataset.corpus import load_corpus  # noqa: E402
from claimcheck.dataset.validate import load_plan, tokens  # noqa: E402

CORPUS, PLAN = load_corpus(), load_plan()
SEEDS = json.loads((ROOT / "data" / "seed_scenarios.json").read_text())
SEED_IDS = {s["scenario_id"] for s in SEEDS}


def test_prompt_contains_slot_booklet_and_rules():
    slot = PLAN["CLM_SCN_001"]
    system, user = generate.build_prompt(slot, SEEDS)
    assert "scenario_id: CLM_SCN_001" in user
    assert "GEN_COND_4.10" in user  # whole booklet included
    assert "character for character" in user
    assert tokens(system + user) < 20000, tokens(system + user)


def test_examples_prefer_same_category():
    slot = PLAN["CLM_SCN_001"]
    ex = generate.pick_examples(slot, SEEDS)
    assert all(e["claim_category"] == slot["claim_category"] for e in ex)


def test_mock_success_on_first_attempt():
    rec, attempts, errors = generate.generate_slot(PLAN["CLM_SCN_013"], SEEDS, CORPUS, PLAN, "mock", "")
    assert rec and attempts == 1 and not errors


def test_mock_failure_is_retried_then_reported():
    sid = next(s for s in PLAN if s not in SEED_IDS)
    calls = []
    real = generate.call_llm

    def counting(provider, model, system, messages):
        calls.append(len(messages))
        return real(provider, model, system, messages)

    generate.call_llm = counting
    try:
        rec, attempts, errors = generate.generate_slot(PLAN[sid], SEEDS, CORPUS, PLAN, "mock", "")
    finally:
        generate.call_llm = real
    assert rec is None and attempts == generate.MAX_ATTEMPTS and errors
    assert calls == [1, 3, 5], calls  # validation errors are fed back on each retry


def test_parse_strips_code_fences():
    assert generate.parse_json('```json\n{"a": 1}\n```') == {"a": 1}


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)


def test_prompt_carries_appendix_a_rules_verbatim():
    _, user = generate.build_prompt(PLAN["CLM_SCN_003"], SEEDS)
    for phrase in ["including symptoms appearing later", "≥3 similar claims in 12 months", "for example a cap not reached",
                   "Fault simply not yet known with no dispute", "Precedence:** R1 > R2 > R3 > R4 > R5 > R6 > R7"]:
        assert phrase in user, phrase


def test_static_prompt_part_is_identical_across_slots():
    a = generate.build_prompt_parts(PLAN["CLM_SCN_003"], SEEDS)
    b = generate.build_prompt_parts(PLAN["CLM_SCN_200"], SEEDS)
    assert a[0] == b[0] and a[1] == b[1] and a[2] != b[2]
    assert "scenario_id: CLM_SCN_003" in a[2] and "POLICY BOOKLET" in a[1]


def test_rate_limit_stops_the_slot_without_retrying_it():
    from claimcheck.common import llm
    sid = next(s for s in PLAN if s not in SEED_IDS)
    calls = []
    real = generate.call_llm

    def capped(provider, model, system, messages):
        calls.append(1)
        raise llm.RateLimited("daily cap")
    generate.call_llm = capped
    try:
        import pytest
        with pytest.raises(llm.RateLimited):
            generate.generate_slot(PLAN[sid], SEEDS, CORPUS, PLAN, "gemini", "g")
    finally:
        generate.call_llm = real
    assert calls == [1]


def _slot_with(fake):
    sid = next(s for s in PLAN if s not in SEED_IDS)
    calls = []
    real = generate.call_llm

    def wrapped(provider, model, system, messages):
        calls.append(len(messages))
        return fake(len(calls))
    generate.call_llm = wrapped
    try:
        return generate.generate_slot(PLAN[sid], SEEDS, CORPUS, PLAN, "gemini", "g"), calls
    finally:
        generate.call_llm = real


def test_provider_outage_stops_without_spending_attempts():
    import pytest
    from claimcheck.common import llm

    class RemoteProtocolError(Exception):
        pass

    def boom(n):
        raise RemoteProtocolError("Server disconnected without sending a response.")
    with pytest.raises(llm.ProviderUnavailable):
        _slot_with(boom)


def test_invalid_json_is_retried_with_feedback():
    (rec, attempts, errors), calls = _slot_with(lambda n: "not json at all")
    assert rec is None and attempts == generate.MAX_ATTEMPTS and calls == [1, 3, 5]
    assert "not a valid JSON object" in errors[0]


def test_generator_calls_bypass_the_response_cache(monkeypatch):
    """A retry pass must make fresh calls: replaying a cached failed answer could never succeed (19 Nov 2026 pass)."""
    seen = {}

    class R:
        text, model_returned, input_tokens, cached_input_tokens, cache_write_tokens, output_tokens, cost_usd = "{}", "m", 0, 0, 0, 0, 0.0
        finish_reason, reasoning_tokens = "length", 10

    def fake_complete(role, messages, **kw):
        seen.update(kw, role=role)
        return R()
    monkeypatch.setattr(generate.llm, "complete", fake_complete)
    generate.call_llm("openrouter", "qwen/qwen3.8-27b", "SYS", [{"role": "user", "content": "q"}])
    generate._last_results.clear()
    assert seen["role"] == "generator" and seen["use_cache"] is False


def test_label_audit_row_is_stale_after_regeneration():
    from claimcheck.dataset import label_audit as la
    rec = {"scenario_id": "CLM_SCN_X", "customer_query": "a"}
    row = {"scenario_id": "CLM_SCN_X", "record_sha": la.record_sha(rec), "flags": []}
    assert la.is_current(row, rec)
    assert not la.is_current(row, {**rec, "customer_query": "b"})        # regenerated record: audit again
    assert not la.is_current({"scenario_id": "CLM_SCN_X", "flags": []}, rec)  # old rows without a hash are re-audited (judge cache makes it free)
    assert not la.is_current(None, rec)
