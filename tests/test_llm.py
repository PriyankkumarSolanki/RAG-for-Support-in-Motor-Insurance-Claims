"""Offline tests of the shared LLM client (mock provider only; no API key, no network)."""
import copy
import csv
import warnings

import pytest
from pydantic import BaseModel

from claimcheck.common import llm
from claimcheck.common.config import load_config
from claimcheck.common.cost import BudgetExceeded, PricingMissing, check_budget, cost_usd


def make_cfg(tmp_path, **models):
    cfg = load_config(env={})
    cfg = copy.deepcopy(cfg)
    cfg["budget"]["ledger_path"] = str(tmp_path / "ledger.csv")
    cfg["runtime"]["cache_path"] = str(tmp_path / "cache.sqlite")
    cfg["runtime"]["retry"]["base_delay_s"] = 0
    for role, (prov, model) in models.items():
        cfg["models"][role].update(provider=prov, model=model)
    return cfg


def ledger_rows(tmp_path):
    with (tmp_path / "ledger.csv").open() as f:
        return list(csv.DictReader(f))


def test_mock_call_is_ledgered_then_cached(tmp_path):
    cfg = make_cfg(tmp_path, judge=("mock", "mock-model"))
    calls = []
    llm.set_mock_responder(lambda role, system, messages: calls.append(1) or '{"ok": true}')
    r1 = llm.complete("judge", [{"role": "user", "content": "hello"}], json_mode=True, cfg=cfg)
    r2 = llm.complete("judge", [{"role": "user", "content": "hello"}], json_mode=True, cfg=cfg)
    assert r1.parsed == {"ok": True} and not r1.cache_hit
    assert r2.cache_hit and r2.parsed == {"ok": True} and len(calls) == 1
    rows = ledger_rows(tmp_path)
    assert [r["cache_hit"] for r in rows] == ["False", "True"]
    assert set(rows[0]) >= {"role", "model", "input_tokens", "output_tokens", "cost_usd"}
    assert "hello" not in (tmp_path / "ledger.csv").read_text()  # no content in the ledger


def test_cache_can_be_disabled(tmp_path):
    cfg = make_cfg(tmp_path, judge=("mock", "mock-model"))
    calls = []
    llm.set_mock_responder(lambda *a: calls.append(1) or "x")
    for _ in range(2):
        llm.complete("judge", [{"role": "user", "content": "q"}], use_cache=False, cfg=cfg)
    assert len(calls) == 2


def test_schema_validation_retries_with_error(tmp_path):
    class Out(BaseModel):
        label: str
    cfg = make_cfg(tmp_path, judge=("mock", "mock-model"))
    replies = iter(['{"wrong": 1}', '{"label": "supported"}'])
    seen = []
    llm.set_mock_responder(lambda role, system, messages: seen.append(len(messages)) or next(replies))
    r = llm.complete("judge", [{"role": "user", "content": "label it"}], response_schema=Out, use_cache=False, cfg=cfg)
    assert r.parsed == {"label": "supported"} and seen == [1, 3]


def test_r5_generator_equal_to_sut_is_refused(tmp_path):
    cfg = make_cfg(tmp_path, sut=("openai", "model-x"), generator=("openai", "model-x"))
    with pytest.raises(llm.ModelSeparationError):
        llm.complete("generator", [{"role": "user", "content": "q"}], cfg=cfg)


def test_r5_judge_equal_to_sut_is_refused(tmp_path):
    cfg = make_cfg(tmp_path, sut=("anthropic", "model-y"), judge=("anthropic", "model-y"))
    with pytest.raises(llm.ModelSeparationError):
        llm.complete("judge", [{"role": "user", "content": "q"}], cfg=cfg)


def test_r5_needs_a_known_sut(tmp_path):
    cfg = make_cfg(tmp_path, generator=("openai", "model-g"))
    with pytest.raises(llm.ModelSeparationError):
        llm.complete("generator", [{"role": "user", "content": "q"}], cfg=cfg)


def test_r5_judge_equal_to_generator_warns(tmp_path):
    cfg = make_cfg(tmp_path, sut=("openai", "s"), generator=("gemini", "g"), judge=("gemini", "g"))
    with warnings.catch_warnings(record=True) as w:
        warnings.simplefilter("always")
        llm.check_separation(cfg, "judge", "gemini", "g")
    assert any("judge model equals generator" in str(x.message) for x in w)


def test_unpriced_real_model_is_refused_before_any_call(tmp_path):
    cfg = make_cfg(tmp_path, sut=("openai", "s"), judge=("gemini", "unpriced-model"))
    with pytest.raises(PricingMissing):
        llm.complete("judge", [{"role": "user", "content": "q"}], cfg=cfg)
    assert not (tmp_path / "ledger.csv").exists()


def test_budget_guard_and_cost_arithmetic(tmp_path):
    pricing = {"m": {"input_per_m": 2.0, "output_per_m": 10.0, "cached_input_per_m": 0.5}}
    assert cost_usd("m", pricing, 1_000_000, 100_000, cached_input_tokens=1_000_000) == pytest.approx(2.0 + 1.0 + 0.5)
    ledger = tmp_path / "ledger.csv"
    from claimcheck.common.cost import append_ledger
    append_ledger(ledger, {"cost_usd": 24.5})
    check_budget(ledger, 25, 0.4)  # fits
    with pytest.raises(BudgetExceeded):
        check_budget(ledger, 25, 0.6)


def test_cache_blocks_are_flattened_for_mock(tmp_path):
    cfg = make_cfg(tmp_path, judge=("mock", "mock-model"))
    got = []
    llm.set_mock_responder(lambda role, system, messages: got.append(llm.flatten(messages[0]["content"])) or "ok")
    llm.complete("judge", [{"role": "user", "content": [{"text": "STATIC", "cache": True}, {"text": "VARIABLE"}]}], cfg=cfg)
    assert got == ["STATIC\n\nVARIABLE"]


def test_transient_errors_are_retried(tmp_path, monkeypatch):
    cfg = make_cfg(tmp_path, judge=("mock", "mock-model"))

    class RateLimitError(Exception):
        status_code = 429
    attempts = []

    def flaky(role, system, messages):
        attempts.append(1)
        if len(attempts) < 3:
            raise RateLimitError()
        return "fine"
    llm.set_mock_responder(flaky)
    assert llm.complete("judge", [{"role": "user", "content": "q"}], use_cache=False, cfg=cfg).text == "fine"
    assert len(attempts) == 3


def teardown_function():
    llm.set_mock_responder(lambda role, system, messages: "{}")


# ---- provider adapters, exercised with fake SDK clients (no network) ----
from types import SimpleNamespace as NS  # noqa: E402

P = {"temperature": 0, "seed": 7005, "json_mode": True, "max_output_tokens": 100, "prompt_caching": True}
MSGS = [{"role": "user", "content": [{"text": "STATIC", "cache": True}, {"text": "VAR"}]}]


def test_openai_adapter(monkeypatch):
    sent = {}

    def create(**kw):
        sent.update(kw)
        return NS(model="oa-1", choices=[NS(message=NS(content='{"a":1}'))],
                  usage=NS(prompt_tokens=100, completion_tokens=20, prompt_tokens_details=NS(cached_tokens=60)))
    monkeypatch.setitem(llm._clients, "openai", NS(chat=NS(completions=NS(create=create))))
    out = llm._call_openai("oa-1", "SYS", MSGS, P)
    assert sent["max_completion_tokens"] == 100 and sent["temperature"] == 0 and sent["seed"] == 7005
    assert sent["response_format"] == {"type": "json_object"}
    assert sent["messages"][0] == {"role": "system", "content": "SYS"} and sent["messages"][1]["content"] == "STATIC\n\nVAR"
    assert (out["input_tokens"], out["cached_input_tokens"], out["output_tokens"]) == (40, 60, 20)


def test_anthropic_adapter_marks_cache_block_and_sends_no_temperature(monkeypatch):
    sent = {}

    def create(**kw):
        sent.update(kw)
        return NS(model="cl-1", content=[NS(type="text", text="hi")],
                  usage=NS(input_tokens=10, output_tokens=5, cache_read_input_tokens=900, cache_creation_input_tokens=0))
    monkeypatch.setitem(llm._clients, "anthropic", NS(messages=NS(create=create)))
    out = llm._call_anthropic("cl-1", "SYS", MSGS, P)
    blocks = sent["messages"][0]["content"]
    assert blocks[0]["cache_control"] == {"type": "ephemeral"} and "cache_control" not in blocks[1]
    assert "temperature" not in sent and sent["max_tokens"] == 100 and sent["system"] == "SYS"
    assert (out["input_tokens"], out["cached_input_tokens"], out["output_tokens"]) == (10, 900, 5)


def test_gemini_adapter_counts_thinking_as_output(monkeypatch):
    sent = {}

    def generate_content(model, contents, config):
        sent.update(model=model, contents=contents, config=config)
        return NS(text='{"a":1}', model_version="gm-1",
                  usage_metadata=NS(prompt_token_count=100, cached_content_token_count=30, candidates_token_count=20, thoughts_token_count=50))
    monkeypatch.setitem(llm._clients, "gemini", NS(models=NS(generate_content=generate_content)))
    out = llm._call_gemini("gm-1", "SYS", MSGS + [{"role": "assistant", "content": "prev"}], P)
    assert sent["config"].response_mime_type == "application/json" and sent["config"].system_instruction == "SYS"
    assert [c.role for c in sent["contents"]] == ["user", "model"]
    assert (out["input_tokens"], out["cached_input_tokens"], out["output_tokens"]) == (70, 30, 70)


# ---- OpenAI-compatible free-tier providers and the daily-cap stop ----

def _fake_compat(monkeypatch, provider, sent):
    """Strict fake: rejects any keyword the real openai SDK's chat.completions.create would reject."""
    import inspect
    from openai.resources.chat.completions import Completions
    allowed = set(inspect.signature(Completions.create).parameters) - {"self"}

    def create(**kw):
        unknown = set(kw) - allowed
        if unknown:
            raise TypeError(f"Completions.create() got an unexpected keyword argument {sorted(unknown)[0]!r}")
        sent.update(kw)
        return NS(model=None, choices=[NS(message=NS(content='{"ok": true}'))],
                  usage=NS(prompt_tokens=50, completion_tokens=5, prompt_tokens_details=None))
    monkeypatch.setitem(llm._clients, provider, NS(chat=NS(completions=NS(create=create))))


def test_groq_uses_its_parameter_names(tmp_path, monkeypatch):
    sent = {}
    _fake_compat(monkeypatch, "groq", sent)
    cfg = make_cfg(tmp_path, sut=("groq", "llama-test"))
    out = llm._call_openai("llama-test", "SYS", MSGS, P, provider="groq", compat=cfg["openai_compatible"]["groq"])
    assert sent["max_completion_tokens"] == 100 and sent["seed"] == 7005 and "max_tokens" not in sent
    assert out["model_returned"] == "llama-test" and out["cached_input_tokens"] == 0 and out["input_tokens"] == 50


def test_mistral_uses_max_tokens_and_random_seed(tmp_path, monkeypatch):
    sent = {}
    _fake_compat(monkeypatch, "mistral", sent)
    cfg = make_cfg(tmp_path, sut=("groq", "s"), judge=("mistral", "mistral-test"))
    llm._call_openai("mistral-test", "SYS", MSGS, P, provider="mistral", compat=cfg["openai_compatible"]["mistral"])
    assert sent["max_tokens"] == 100 and sent["extra_body"] == {"random_seed": 7005} and "seed" not in sent and "max_completion_tokens" not in sent
    assert sent["response_format"] == {"type": "json_object"}


def test_compat_provider_goes_through_complete_with_ledger(tmp_path, monkeypatch):
    sent = {}
    _fake_compat(monkeypatch, "mistral", sent)
    cfg = make_cfg(tmp_path, sut=("groq", "s"), judge=("mistral", "mistral-test"))
    import claimcheck.common.llm as L
    monkeypatch.setattr(L, "load_pricing", lambda: {"mistral-test": {"input_per_m": 0, "output_per_m": 0}})
    r = llm.complete("judge", [{"role": "user", "content": "q"}], json_mode=True, cfg=cfg)
    assert r.parsed == {"ok": True} and r.cost_usd == 0 and r.provider == "mistral"
    assert ledger_rows(tmp_path)[0]["role"] == "judge"


def test_unknown_provider_is_refused(tmp_path, monkeypatch):
    import claimcheck.common.llm as L
    monkeypatch.setattr(L, "load_pricing", lambda: {"m": {"input_per_m": 0, "output_per_m": 0}})
    cfg = make_cfg(tmp_path, sut=("groq", "s"), judge=("nosuch", "m"))
    with pytest.raises(ValueError):
        llm.complete("judge", [{"role": "user", "content": "q"}], cfg=cfg)


def test_persistent_429_raises_rate_limited(tmp_path):
    cfg = make_cfg(tmp_path, judge=("mock", "mock-model"))

    class RateLimitError(Exception):
        status_code = 429
    attempts = []
    llm.set_mock_responder(lambda *a: attempts.append(1) or (_ for _ in ()).throw(RateLimitError()))
    with pytest.raises(llm.RateLimited):
        llm.complete("judge", [{"role": "user", "content": "q"}], use_cache=False, cfg=cfg)
    assert len(attempts) == cfg["runtime"]["retry"]["max_attempts"]


def test_persistent_5xx_raises_provider_unavailable(tmp_path):
    cfg = make_cfg(tmp_path, judge=("mock", "mock-model"))

    class ServerError(Exception):
        code = 503
    llm.set_mock_responder(lambda *a: (_ for _ in ()).throw(ServerError("high demand")))
    with pytest.raises(llm.ProviderUnavailable, match="high demand"):
        llm.complete("judge", [{"role": "user", "content": "q"}], use_cache=False, cfg=cfg)


def test_dropped_connection_is_transient(tmp_path):
    cfg = make_cfg(tmp_path, judge=("mock", "mock-model"))

    class RemoteProtocolError(Exception):
        pass
    n = []
    llm.set_mock_responder(lambda *a: n.append(1) or (_ for _ in ()).throw(RemoteProtocolError()) if len(n) < 2 else "ok")
    assert llm.complete("judge", [{"role": "user", "content": "q"}], use_cache=False, cfg=cfg).text == "ok"


def test_parse_json_skips_reasoning_block():
    assert llm.parse_json('<think>plan the record</think>\n{"a": 1}') == {"a": 1}
    assert llm.parse_json('<think>x</think>```json\n{"a": 2}\n```') == {"a": 2}


def test_groq_json_validation_400_is_retried_with_feedback(tmp_path):
    class BadRequestError(Exception):
        status_code = 400
        body = {"error": {"message": "Failed to validate JSON", "failed_generation": '{"claims": [{"sentence_'}}
    cfg = make_cfg(tmp_path, judge=("mock", "mock-model"))
    seen = []

    def respond(role, system, messages):
        seen.append([m["content"] for m in messages])
        if len(seen) == 1:
            raise BadRequestError("Error code: 400 - Failed to validate JSON. Please adjust your prompt.")
        return '{"ok": true}'
    llm.set_mock_responder(respond)
    r = llm.complete("judge", [{"role": "user", "content": "q"}], json_mode=True, use_cache=False, cfg=cfg)
    assert r.parsed == {"ok": True} and len(seen) == 2
    assert seen[1][1] == '{"claims": [{"sentence_' and "not valid JSON" in seen[1][2]


def test_other_400_errors_are_not_retried(tmp_path):
    class BadRequestError(Exception):
        status_code = 400
    cfg = make_cfg(tmp_path, judge=("mock", "mock-model"))
    llm.set_mock_responder(lambda *a: (_ for _ in ()).throw(BadRequestError("invalid model parameter")))
    with pytest.raises(BadRequestError):
        llm.complete("judge", [{"role": "user", "content": "q"}], json_mode=True, use_cache=False, cfg=cfg)


# ---- OpenRouter (D34-D36): routing, serving host, reported cost, provider-qualified prices, ledger migration ----

def _fake_router(monkeypatch, provider, sent, served_by="Groq", cost=0.000123):
    import inspect
    from openai.resources.chat.completions import Completions
    allowed = set(inspect.signature(Completions.create).parameters) - {"self"}

    def create(**kw):
        assert not set(kw) - allowed, set(kw) - allowed
        sent.update(kw)
        return NS(model="openai/gpt-oss-120b", provider=served_by, choices=[NS(message=NS(content='{"ok": true}'))],
                  usage=NS(prompt_tokens=100, completion_tokens=20, prompt_tokens_details=None, cost=cost))
    monkeypatch.setitem(llm._clients, provider, NS(chat=NS(completions=NS(create=create))))


def test_openrouter_routing_goes_in_extra_body_and_host_and_cost_are_recorded(tmp_path, monkeypatch):
    sent = {}
    _fake_router(monkeypatch, "openrouter", sent)
    cfg = make_cfg(tmp_path, sut=("openrouter", "openai/gpt-oss-120b"))
    import claimcheck.common.llm as L
    monkeypatch.setattr(L, "load_pricing", lambda: {"openrouter:openai/gpt-oss-120b": {"input_per_m": 0.15, "output_per_m": 0.60}})
    r = llm.complete("sut", [{"role": "user", "content": "q"}], json_mode=True, use_cache=False, cfg=cfg)
    assert sent["extra_body"]["provider"] == {"order": ["groq"], "allow_fallbacks": False, "require_parameters": True}
    assert sent["seed"] == 7005 and sent["max_tokens"] == 2048
    assert r.served_by == "Groq" and r.reported_cost_usd == 0.000123 and r.cost_usd == 0.000123   # reported cost wins
    row = ledger_rows(tmp_path)[-1]
    assert row["served_by"] == "Groq" and float(row["reported_cost_usd"]) == 0.000123


def test_routing_is_not_sent_to_providers_without_routing(tmp_path, monkeypatch):
    sent = {}
    _fake_router(monkeypatch, "groq", sent)
    cfg = make_cfg(tmp_path, sut=("groq", "openai/gpt-oss-120b"))
    llm._call_openai("openai/gpt-oss-120b", "", [{"role": "user", "content": "q"}],
                     {**P, "routing": {"order": ["groq"]}}, provider="groq", compat=cfg["openai_compatible"]["groq"])
    assert "extra_body" not in sent


def test_extra_body_merges_seed_name_and_routing(tmp_path, monkeypatch):
    sent = {}
    _fake_router(monkeypatch, "openrouter", sent)
    compat = {"base_url": "x", "api_key_env": None, "max_tokens_param": "max_tokens", "seed_param": "random_seed", "supports_routing": True}
    llm._call_openai("m", "", [{"role": "user", "content": "q"}], {**P, "routing": {"require_parameters": True}}, provider="openrouter", compat=compat)
    assert sent["extra_body"] == {"random_seed": 7005, "provider": {"require_parameters": True}}


def test_cache_key_depends_on_routing(tmp_path):
    cfg = make_cfg(tmp_path, judge=("mock", "mock-model"))
    calls = []
    llm.set_mock_responder(lambda *a: calls.append(1) or "x")
    llm.complete("judge", [{"role": "user", "content": "q"}], cfg=cfg)
    cfg["models"]["judge"]["provider_routing"] = {"order": ["groq"]}
    llm.complete("judge", [{"role": "user", "content": "q"}], cfg=cfg)
    assert len(calls) == 2  # a cached answer from one routing is not reused for another


def test_provider_qualified_price_wins():
    from claimcheck.common.cost import price_for
    pricing = {"openai/gpt-oss-120b": {"input_per_m": 0, "output_per_m": 0},
               "openrouter:openai/gpt-oss-120b": {"input_per_m": 0.15, "output_per_m": 0.60}}
    assert price_for("openai/gpt-oss-120b", pricing, "openrouter")["input_per_m"] == 0.15
    assert price_for("openai/gpt-oss-120b", pricing, "groq")["input_per_m"] == 0
    with pytest.raises(PricingMissing):
        price_for("other/model", pricing, "openrouter")


def test_ledger_migrates_old_header_and_keeps_rows(tmp_path):
    from claimcheck.common.cost import LEDGER_FIELDS, append_ledger
    ledger = tmp_path / "ledger.csv"
    old = LEDGER_FIELDS[:12]
    ledger.write_text(",".join(old) + "\n" + "2026-11-09T00:00:00+00:00,r,sut,groq,m,1,0,0,2,0.5,10,False\n")
    append_ledger(ledger, {"run_id": "r2", "cost_usd": 0.25, "served_by": "Groq", "reported_cost_usd": 0.25})
    with ledger.open() as f:
        rows = list(csv.DictReader(f))
    assert list(rows[0]) == LEDGER_FIELDS and rows[0]["cost_usd"] == "0.5" and rows[0]["served_by"] == ""
    assert rows[1]["served_by"] == "Groq" and rows[1]["run_id"] == "r2"


# ---- generation pass of 19 Nov 2026: reasoning control, truncated replies, credit limit (D40) ----

def _fake_router_full(monkeypatch, provider, sent, calls, finish="stop", reasoning_tokens=None):
    def create(**kw):
        sent.update(kw)
        calls.append(1)
        return NS(model="qwen/qwen3.8-27b", provider="Host", choices=[NS(message=NS(content='{"ok": true}'), finish_reason=finish)],
                  usage=NS(prompt_tokens=100, completion_tokens=4000, prompt_tokens_details=None, cost=0.01,
                           completion_tokens_details=NS(reasoning_tokens=reasoning_tokens)))
    monkeypatch.setitem(llm._clients, provider, NS(chat=NS(completions=NS(create=create))))


def test_reasoning_setting_goes_in_extra_body_only_where_supported(tmp_path, monkeypatch):
    sent, calls = {}, []
    _fake_router_full(monkeypatch, "openrouter", sent, calls, reasoning_tokens=3500)
    cfg = make_cfg(tmp_path)
    out = llm._call_openai("m", "", [{"role": "user", "content": "q"}], {**P, "reasoning": {"effort": "none"}},
                           provider="openrouter", compat=cfg["openai_compatible"]["openrouter"])
    assert sent["extra_body"]["reasoning"] == {"effort": "none"}
    assert out["finish_reason"] == "stop" and out["reasoning_tokens"] == 3500
    sent.clear()
    _fake_router_full(monkeypatch, "groq", sent, calls)
    llm._call_openai("m", "", [{"role": "user", "content": "q"}], {**P, "reasoning": {"effort": "none"}},
                     provider="groq", compat=cfg["openai_compatible"]["groq"])
    assert "reasoning" not in sent.get("extra_body", {})
    sent.clear()  # null = host default: nothing sent
    _fake_router_full(monkeypatch, "openrouter", sent, calls)
    llm._call_openai("m", "", [{"role": "user", "content": "q"}], {**P, "reasoning": None},
                     provider="openrouter", compat=cfg["openai_compatible"]["openrouter"])
    assert "reasoning" not in sent.get("extra_body", {})


def test_reasoning_setting_changes_the_cache_key(tmp_path):
    from claimcheck.common.cache import cache_key
    base = dict(provider="openrouter", model="m", system="", messages=[], schema=None)
    assert cache_key(**base, params={"reasoning": None}) != cache_key(**base, params={"reasoning": {"effort": "none"}})


def test_truncated_reply_is_never_cached(tmp_path, monkeypatch):
    import claimcheck.common.llm as L
    monkeypatch.setattr(L, "load_pricing", lambda: {"openrouter:qwen/qwen3.8-27b": {"input_per_m": 0.45, "output_per_m": 3.20}})
    cfg = make_cfg(tmp_path, sut=("openrouter", "openai/gpt-oss-120b"), generator=("openrouter", "qwen/qwen3.8-27b"))
    sent, calls = {}, []
    _fake_router_full(monkeypatch, "openrouter", sent, calls, finish="length")
    for _ in range(2):
        r = llm.complete("generator", [{"role": "user", "content": "q"}], json_mode=True, use_cache=True, cfg=cfg)
        assert r.finish_reason == "length" and not r.cache_hit
    assert len(calls) == 2                      # the second call went to the provider again
    _fake_router_full(monkeypatch, "openrouter", sent, calls, finish="stop")
    llm.complete("generator", [{"role": "user", "content": "q2"}], json_mode=True, use_cache=True, cfg=cfg)
    assert llm.complete("generator", [{"role": "user", "content": "q2"}], json_mode=True, use_cache=True, cfg=cfg).cache_hit


def test_key_credit_limit_stops_cleanly_without_retries(tmp_path):
    cfg = make_cfg(tmp_path, judge=("mock", "mock-model"))

    class PermissionDeniedError(Exception):
        status_code = 403
    attempts = []
    msg = "Error code: 403 - Key limit exceeded (total limit). Manage it using https://example.invalid/keys/abc"
    llm.set_mock_responder(lambda *a: attempts.append(1) or (_ for _ in ()).throw(PermissionDeniedError(msg)))
    with pytest.raises(llm.CreditLimitReached) as ei:
        llm.complete("judge", [{"role": "user", "content": "q"}], use_cache=False, cfg=cfg)
    assert isinstance(ei.value, llm.ProviderUnavailable)   # every existing stop handler catches it
    assert len(attempts) == 1 and "https://" not in str(ei.value)


def test_402_insufficient_credit_is_a_credit_limit(tmp_path):
    cfg = make_cfg(tmp_path, judge=("mock", "mock-model"))

    class APIStatusError(Exception):
        status_code = 402
    llm.set_mock_responder(lambda *a: (_ for _ in ()).throw(APIStatusError("Insufficient credits")))
    with pytest.raises(llm.CreditLimitReached):
        llm.complete("judge", [{"role": "user", "content": "q"}], use_cache=False, cfg=cfg)


def test_other_403_is_not_a_credit_limit(tmp_path):
    cfg = make_cfg(tmp_path, judge=("mock", "mock-model"))

    class PermissionDeniedError(Exception):
        status_code = 403
    llm.set_mock_responder(lambda *a: (_ for _ in ()).throw(PermissionDeniedError("model not allowed for this key")))
    with pytest.raises(PermissionDeniedError):
        llm.complete("judge", [{"role": "user", "content": "q"}], use_cache=False, cfg=cfg)
