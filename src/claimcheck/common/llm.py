"""One LLM client for every component: complete(role, messages, ...) -> LLMResult.

- Roles: `sut` | `generator` | `judge`. Provider and model come from the config (common/config.py).
- R5 is enforced here: the generator and the judge may never be the SUT model; judge == generator warns.
- Providers: openai, anthropic, gemini, mock, plus OpenAI-compatible providers configured under
  `openai_compatible` in config/default.yaml (groq, mistral, openrouter, ollama: free tiers / local).
  Checked against the installed SDKs (9 Nov 2026):
  openai 3.46 (chat.completions: max_completion_tokens, temperature, seed, response_format),
  anthropic 2.6 (messages.create: max_tokens, system, cache_control blocks; NO temperature parameter),
  google-genai 3.0 (models.generate_content with GenerateContentConfig).
- Structured output: JSON mode plus Pydantic validation and retry with the error (D21). Native JSON-schema
  output will be enabled per provider only after it has been verified against the live API.
- Every call is cached (SQLite, optional), costed from config/pricing.yaml, appended to
  results/cost_ledger.csv (no content) and refused in advance if it could exceed MAX_SPEND_USD.

Message format (provider-neutral):
  {"role": "user" | "assistant", "content": "text" | [{"text": "...", "cache": True}, {"text": "..."}]}
A block marked "cache": True is a stable prefix: Anthropic gets a cache_control marker on it; OpenAI and
Gemini cache long identical prefixes automatically, so for them blocks are simply concatenated.
"""
from __future__ import annotations

import json
import os
import re
import time
import warnings
from dataclasses import asdict, dataclass, field
from typing import Callable, Optional

from pydantic import BaseModel, ValidationError

from claimcheck.common import cost as costmod
from claimcheck.common.cache import ResponseCache, cache_key
from claimcheck.common.config import load_config, load_pricing
from claimcheck.paths import ROOT

TRANSIENT_STATUS = {408, 409, 429, 500, 502, 503, 504, 529}
TRANSIENT_NAMES = {"APITimeoutError", "APIConnectionError", "RateLimitError", "InternalServerError", "OverloadedError", "ServiceUnavailableError",
                   # transport-level failures (httpx), seen on overloaded free tiers: connection dropped or timed out
                   "RemoteProtocolError", "ConnectError", "ConnectTimeout", "ReadTimeout", "ReadError", "WriteError", "PoolTimeout"}
MAX_SCHEMA_ATTEMPTS = 3


class ModelSeparationError(RuntimeError):
    """R5 violated: generator or judge configured as the system-under-test model."""


class RateLimited(RuntimeError):
    """The provider kept answering 429 after every retry: usually a free-tier daily cap. Stop and resume later."""


class ProviderUnavailable(RuntimeError):
    """The provider kept failing (5xx, dropped connections) after every retry. Stop the run instead of burning slots."""


class CreditLimitReached(ProviderUnavailable):
    """The provider refused for lack of credit (OpenRouter: HTTP 402, or 403 "Key limit exceeded"). Not retried:
    the run stops cleanly (a ProviderUnavailable, so every existing stop handler catches it) until credit is added."""


TRUNCATED_FINISH = {"length"}  # finish_reason of a reply cut off at the output-token limit: never cached


@dataclass
class LLMResult:
    text: str
    parsed: Optional[dict]
    role: str
    provider: str
    model_requested: str
    model_returned: str
    input_tokens: int = 0          # uncached input tokens
    cached_input_tokens: int = 0   # read from the provider's prompt cache
    cache_write_tokens: int = 0    # Anthropic cache writes
    output_tokens: int = 0         # includes reasoning / thinking tokens
    cost_usd: float = 0.0
    latency_ms: int = 0
    cache_hit: bool = False
    params: dict = field(default_factory=dict)
    served_by: Optional[str] = None           # host that actually served the request (OpenRouter's `provider` field)
    reported_cost_usd: Optional[float] = None # cost reported by the provider (OpenRouter `usage.cost`), when available
    finish_reason: Optional[str] = None       # "length" = cut off at the output-token limit
    reasoning_tokens: Optional[int] = None    # part of output_tokens spent on hidden reasoning, when reported

    def to_dict(self) -> dict:
        return asdict(self)


# ---------------------------------------------------------------- helpers

def flatten(content) -> str:
    if isinstance(content, str):
        return content
    return "\n\n".join(b["text"] for b in content)


def parse_json(text: str) -> dict:
    text = text.strip()
    if text.startswith("<think>") and "</think>" in text:  # reasoning models (e.g. Qwen 3) may prefix their reasoning
        text = text.split("</think>", 1)[1].strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[1].rsplit("```", 1)[0]
    return json.loads(text)


def _approx_tokens(text: str) -> int:
    try:
        import tiktoken
        return len(tiktoken.get_encoding("cl100k_base").encode(text))
    except Exception:
        return len(text) // 3


def _is_json_validation_error(e: Exception) -> bool:
    code = getattr(e, "status_code", None) or getattr(e, "code", None)
    text = str(e).lower()
    return code == 400 and ("validate json" in text or "json_validate_failed" in text)


def _failed_generation(e: Exception) -> str:
    body = getattr(e, "body", None)
    err = body.get("error", body) if isinstance(body, dict) else None
    return (err.get("failed_generation") or "")[:4000] if isinstance(err, dict) else ""


def check_separation(cfg: dict, role: str, provider: str, model: str) -> None:
    """R5. Raises ModelSeparationError; warns when the judge equals the generator."""
    if provider == "mock" or role == "sut":
        return
    sut = cfg["models"]["sut"].get("model")
    if not sut:
        raise ModelSeparationError(f"Set SUT_MODEL (or SYSTEM_UNDER_TEST_MODEL) so the {role} model can be checked against it (R5).")
    if model == sut:
        raise ModelSeparationError(f"R5: the {role} model '{model}' must differ from the system-under-test model.")
    if role == "judge" and model == cfg["models"]["generator"].get("model"):
        warnings.warn("R5: judge model equals generator model; allowed but recorded as a limitation.")


def _is_credit_error(e: Exception) -> bool:
    code = getattr(e, "status_code", None) or getattr(e, "code", None)
    msg = str(e).lower()
    return code == 402 or (code == 403 and ("limit exceeded" in msg or "credit" in msg))


def _is_transient(e: Exception) -> bool:
    code = getattr(e, "status_code", None) or getattr(e, "code", None)
    return type(e).__name__ in TRANSIENT_NAMES or (isinstance(code, int) and code in TRANSIENT_STATUS)


# ---------------------------------------------------------------- providers

_clients: dict = {}
_mock_responder: Callable[[str, str, list], str] = lambda role, system, messages: "{}"


def set_mock_responder(fn: Callable[[str, str, list], str]) -> None:
    """Tests script the mock provider: fn(role, system, messages) -> response text."""
    global _mock_responder
    _mock_responder = fn


def _client(provider: str, compat: dict | None = None):
    if provider not in _clients:
        if compat is not None:
            from openai import OpenAI
            env = compat.get("api_key_env")
            key = os.environ.get(env, "") if env else "not-needed"  # local servers such as Ollama need no key
            if not key:
                raise ValueError(f"Set {env} in .env for provider '{provider}'.")
            _clients[provider] = OpenAI(base_url=compat["base_url"], api_key=key)
        elif provider == "openai":
            from openai import OpenAI
            _clients[provider] = OpenAI()
        elif provider == "anthropic":
            import anthropic
            _clients[provider] = anthropic.Anthropic()
        elif provider == "gemini":
            warnings.filterwarnings("ignore", message="invalid escape sequence", category=SyntaxWarning)  # noisy docstrings in google-genai 3.0
            from google import genai
            _clients[provider] = genai.Client()
        else:
            raise ValueError(f"unknown provider {provider}")
    return _clients[provider]


def _call_openai(model, system, messages, p, provider="openai", compat=None):
    """OpenAI itself, or any OpenAI-compatible provider (`compat` = its config entry)."""
    max_param = (compat or {}).get("max_tokens_param", "max_completion_tokens")
    seed_param = (compat or {}).get("seed_param", "seed")
    kwargs = {"model": model, max_param: p["max_output_tokens"],
              "messages": ([{"role": "system", "content": system}] if system else []) + [{"role": m["role"], "content": flatten(m["content"])} for m in messages]}
    if p["temperature"] is not None:
        kwargs["temperature"] = p["temperature"]
    extra = {}
    if p["seed"] is not None and seed_param:
        if seed_param == "seed":
            kwargs["seed"] = p["seed"]
        else:  # non-OpenAI parameter names (e.g. Mistral's random_seed) must go in extra_body: SDK 3.x rejects unknown kwargs
            extra[seed_param] = p["seed"]
    if p.get("routing") and (compat or {}).get("supports_routing"):
        extra["provider"] = p["routing"]  # OpenRouter provider routing (order, allow_fallbacks, require_parameters)
    if p.get("reasoning") is not None and (compat or {}).get("supports_reasoning"):
        extra["reasoning"] = p["reasoning"]  # OpenRouter reasoning control, e.g. {"effort": "none"}; reasoning tokens are output tokens
    if extra:
        kwargs["extra_body"] = extra
    if p["json_mode"]:
        kwargs["response_format"] = {"type": "json_object"}
    r = _client(provider, compat).chat.completions.create(**kwargs)
    u = r.usage
    cached = getattr(getattr(u, "prompt_tokens_details", None), "cached_tokens", 0) or 0
    reported = getattr(u, "cost", None)
    reasoning = getattr(getattr(u, "completion_tokens_details", None), "reasoning_tokens", None)
    return {"text": r.choices[0].message.content or "", "model_returned": r.model or model, "input_tokens": u.prompt_tokens - cached,
            "cached_input_tokens": cached, "cache_write_tokens": 0, "output_tokens": u.completion_tokens,
            "served_by": getattr(r, "provider", None), "reported_cost_usd": float(reported) if reported is not None else None,
            "finish_reason": getattr(r.choices[0], "finish_reason", None),
            "reasoning_tokens": int(reasoning) if isinstance(reasoning, (int, float)) else None,
            "params_sent": sorted(k for k in kwargs if k not in ("model", "messages")) + (sorted(f"extra_body.{k}" for k in extra) if extra else [])}


def _call_anthropic(model, system, messages, p):
    def blocks(content):
        if isinstance(content, str):
            return content
        out = []
        for b in content:
            blk = {"type": "text", "text": b["text"]}
            if b.get("cache") and p["prompt_caching"]:
                blk["cache_control"] = {"type": "ephemeral"}
            out.append(blk)
        return out
    kwargs = {"model": model, "max_tokens": p["max_output_tokens"],
              "messages": [{"role": m["role"], "content": blocks(m["content"])} for m in messages]}
    if system:
        kwargs["system"] = system
    r = _client("anthropic").messages.create(**kwargs)
    u = r.usage
    return {"text": "".join(b.text for b in r.content if getattr(b, "type", "") == "text"), "model_returned": r.model,
            "input_tokens": u.input_tokens, "cached_input_tokens": u.cache_read_input_tokens or 0,
            "cache_write_tokens": u.cache_creation_input_tokens or 0, "output_tokens": u.output_tokens,
            "params_sent": sorted(k for k in kwargs if k not in ("model", "messages")) + ["temperature=provider default (not a parameter in this SDK)"]}


def _call_gemini(model, system, messages, p):
    from google.genai import types
    cfg = {"max_output_tokens": p["max_output_tokens"]}
    if system:
        cfg["system_instruction"] = system
    if p["temperature"] is not None:
        cfg["temperature"] = p["temperature"]
    if p["seed"] is not None:
        cfg["seed"] = p["seed"]
    if p["json_mode"]:
        cfg["response_mime_type"] = "application/json"
    contents = [types.Content(role="model" if m["role"] == "assistant" else "user", parts=[types.Part(text=flatten(m["content"]))]) for m in messages]
    r = _client("gemini").models.generate_content(model=model, contents=contents, config=types.GenerateContentConfig(**cfg))
    u = r.usage_metadata
    prompt = u.prompt_token_count or 0
    cached = u.cached_content_token_count or 0
    return {"text": r.text or "", "model_returned": getattr(r, "model_version", None) or model, "input_tokens": prompt - cached,
            "cached_input_tokens": cached, "cache_write_tokens": 0,
            "output_tokens": (u.candidates_token_count or 0) + (u.thoughts_token_count or 0),
            "params_sent": sorted(cfg)}


def _call_mock(role, system, messages, p):
    text = _mock_responder(role, system, messages)
    return {"text": text, "model_returned": "mock-model", "input_tokens": _approx_tokens(system + "".join(flatten(m["content"]) for m in messages)),
            "cached_input_tokens": 0, "cache_write_tokens": 0, "output_tokens": _approx_tokens(text), "params_sent": []}


# ---------------------------------------------------------------- public API

def complete(role: str, messages: list, system: str = "", response_schema: type[BaseModel] | None = None,
             json_mode: bool = False, use_cache: bool | None = None, run_id: str = "",
             provider: str | None = None, model: str | None = None, max_output_tokens: int | None = None,
             cfg: dict | None = None) -> LLMResult:
    cfg = cfg or load_config()
    rc = cfg["models"][role]
    provider = provider or rc.get("provider")
    model = model or rc.get("model") or ("mock-model" if provider == "mock" else None)
    if not provider or not model:
        raise ValueError(f"Set {role.upper()}_PROVIDER and {role.upper()}_MODEL in .env.")
    check_separation(cfg, role, provider, model)
    if response_schema is not None:
        json_mode = True
    p = {"temperature": rc.get("temperature"), "seed": rc.get("seed"), "json_mode": json_mode, "routing": rc.get("provider_routing"),
         "reasoning": rc.get("reasoning"),
         "max_output_tokens": max_output_tokens or rc.get("max_output_tokens") or 1024,
         "prompt_caching": cfg["runtime"].get("prompt_caching", True)}
    use_cache = cfg["runtime"].get("cache_enabled", True) if use_cache is None else use_cache
    schema_json = response_schema.model_json_schema() if response_schema else None
    msgs = list(messages)
    for attempt in range(1, MAX_SCHEMA_ATTEMPTS + 1):
        try:
            res = _complete_once(role, provider, model, system, msgs, p, schema_json, use_cache, run_id, cfg)
        except Exception as e:
            # Some providers (Groq) validate JSON-mode output server-side and answer HTTP 400 instead of returning
            # broken JSON (often a reply cut off at the token limit). That is a bad output, not a bad request: retry.
            if not (json_mode and _is_json_validation_error(e)) or attempt == MAX_SCHEMA_ATTEMPTS:
                raise
            failed = _failed_generation(e)
            msgs = msgs + ([{"role": "assistant", "content": failed}] if failed else []) + [
                {"role": "user", "content": "Your previous output was not valid JSON (it may have been cut off). "
                                            "Return one complete, valid JSON object only, and keep every text field short."}]
            continue
        if response_schema is None:
            if json_mode:
                try:
                    res.parsed = parse_json(res.text)
                except ValueError:
                    res.parsed = None
            return res
        try:
            res.parsed = response_schema.model_validate(parse_json(res.text)).model_dump()
            return res
        except (ValueError, ValidationError) as e:
            if attempt == MAX_SCHEMA_ATTEMPTS:
                raise
            msgs = msgs + [{"role": "assistant", "content": res.text},
                           {"role": "user", "content": f"That output did not match the required JSON schema: {e}\nReturn the corrected JSON object only."}]
    raise AssertionError("unreachable")


def _complete_once(role, provider, model, system, messages, p, schema_json, use_cache, run_id, cfg) -> LLMResult:
    key = cache_key(provider=provider, model=model, system=system, messages=messages, schema=schema_json,
                    params={k: p.get(k) for k in ("temperature", "seed", "json_mode", "max_output_tokens", "routing", "reasoning")})
    ledger = ROOT / cfg["budget"]["ledger_path"]
    cache = ResponseCache(ROOT / cfg["runtime"]["cache_path"]) if use_cache else None
    if cache and (hit := cache.get(key)):
        res = LLMResult(**{**hit, "cost_usd": 0.0, "latency_ms": 0, "cache_hit": True})
        costmod.append_ledger(ledger, {"run_id": run_id, "role": role, "provider": provider, "model": model, "input_tokens": 0,
                                       "cached_input_tokens": 0, "cache_write_tokens": 0, "output_tokens": 0, "cost_usd": 0, "latency_ms": 0, "cache_hit": True})
        return res
    pricing = load_pricing()
    if provider != "mock":
        price = costmod.price_for(model, pricing, provider)  # raises PricingMissing before any spend
        est_in = _approx_tokens(system + "".join(flatten(m["content"]) for m in messages))
        worst = (est_in * max(price["input_per_m"], price.get("cache_write_per_m", 1.25 * price["input_per_m"]))
                 + p["max_output_tokens"] * price["output_per_m"]) / 1_000_000
        costmod.check_budget(ledger, float(cfg["budget"]["max_spend_usd"]), worst)
    compat = (cfg.get("openai_compatible") or {}).get(provider)
    if compat is not None:
        def call(model, system, messages, p):
            return _call_openai(model, system, messages, p, provider=provider, compat=compat)
    elif provider in ("openai", "anthropic", "gemini", "mock"):
        call = {"openai": _call_openai, "anthropic": _call_anthropic, "gemini": _call_gemini}.get(provider)
    else:
        raise ValueError(f"unknown provider '{provider}' (add it under openai_compatible in config/default.yaml)")
    retry = cfg["runtime"]["retry"]
    t0 = time.monotonic()
    for i in range(1, retry["max_attempts"] + 1):
        try:
            out = _call_mock(role, system, messages, p) if provider == "mock" else call(model, system, messages, p)
            break
        except Exception as e:
            if not _is_transient(e):
                if _is_credit_error(e):
                    detail = re.sub(r"https?://\S+", "<url>", " ".join(str(e).split()))[:500]  # no account links in logs
                    raise CreditLimitReached(f"{provider}/{model}: out of credit or key limit reached; "
                                             f"add credit or raise the key's limit, then resume. Provider said: {detail}") from e
                raise
            if i == retry["max_attempts"]:
                code = getattr(e, "status_code", None) or getattr(e, "code", None)
                detail = " ".join(str(e).split())[:1500]
                if code == 429 or type(e).__name__ == "RateLimitError":
                    raise RateLimited(f"{provider}/{model} still rate-limited after {i} attempts "
                                      f"(free-tier cap or capacity limit). Provider said: {detail}") from e
                raise ProviderUnavailable(f"{provider}/{model} still failing after {i} attempts "
                                          f"({type(e).__name__}). Provider said: {detail}") from e
            time.sleep(retry["base_delay_s"] * 2 ** (i - 1))
    latency = int((time.monotonic() - t0) * 1000)
    computed = 0.0 if provider == "mock" else costmod.cost_usd(model, pricing, out["input_tokens"], out["output_tokens"],
                                                               out["cached_input_tokens"], out["cache_write_tokens"], provider=provider)
    reported = out.get("reported_cost_usd")
    c = reported if reported is not None else computed  # the provider's own figure wins when it reports one
    res = LLMResult(text=out["text"], parsed=None, role=role, provider=provider, model_requested=model, model_returned=out["model_returned"],
                    input_tokens=out["input_tokens"], cached_input_tokens=out["cached_input_tokens"], cache_write_tokens=out["cache_write_tokens"],
                    output_tokens=out["output_tokens"], cost_usd=round(c, 6), latency_ms=latency, cache_hit=False,
                    params={**{k: p.get(k) for k in ("temperature", "seed", "json_mode", "max_output_tokens", "routing", "reasoning")}, "sent": out["params_sent"]},
                    served_by=out.get("served_by"), reported_cost_usd=reported,
                    finish_reason=out.get("finish_reason"), reasoning_tokens=out.get("reasoning_tokens"))
    costmod.append_ledger(ledger, {"run_id": run_id, "role": role, "provider": provider, "model": res.model_returned,
                                   "input_tokens": res.input_tokens, "cached_input_tokens": res.cached_input_tokens,
                                   "cache_write_tokens": res.cache_write_tokens, "output_tokens": res.output_tokens,
                                   "cost_usd": res.cost_usd, "latency_ms": latency, "cache_hit": False,
                                   "served_by": res.served_by or "", "reported_cost_usd": "" if reported is None else reported})
    if cache and res.finish_reason not in TRUNCATED_FINISH:  # a cut-off reply replayed from the cache could never succeed
        cache.put(key, res.to_dict())
    return res
