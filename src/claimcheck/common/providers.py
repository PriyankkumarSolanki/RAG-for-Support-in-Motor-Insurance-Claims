"""Pre-flight check of the three model roles before any real run.

  uv run python -m claimcheck.common.providers          # keys present? prices present? R5? model IDs live?
  uv run python -m claimcheck.common.providers --ping   # also send one tiny request per role (ledgered)
  uv run python -m claimcheck.common.providers --list groq   # model IDs available to your key

API keys are only tested for presence: their values are never printed or logged.
"""
from __future__ import annotations

import argparse
import os
import sys

from claimcheck.common import llm
from claimcheck.common.config import ROLES, load_config, load_pricing

KEY_ENV = {"openai": "OPENAI_API_KEY", "anthropic": "ANTHROPIC_API_KEY", "gemini": "GOOGLE_API_KEY"}


def key_env_for(provider: str, cfg: dict) -> str | None:
    compat = (cfg.get("openai_compatible") or {}).get(provider)
    if compat is not None:
        return compat.get("api_key_env")
    return KEY_ENV.get(provider)


def key_present(provider: str, cfg: dict) -> bool:
    env = key_env_for(provider, cfg)
    if provider == "gemini":
        return bool(os.environ.get("GOOGLE_API_KEY") or os.environ.get("GEMINI_API_KEY"))
    return env is None or bool(os.environ.get(env))


def live_models(provider: str, cfg: dict) -> set:
    compat = (cfg.get("openai_compatible") or {}).get(provider)
    client = llm._client(provider, compat)
    if provider == "gemini":
        return {m.name.removeprefix("models/") for m in client.models.list()}
    return {m.id for m in client.models.list()}


def _priced(model: str, pricing: dict, provider: str) -> bool:
    entry = pricing.get(f"{provider}:{model}") or pricing.get(model)
    return bool(entry) and entry.get("input_per_m") is not None


def check_embedding(cfg: dict, pricing: dict, ping: bool) -> int:
    from claimcheck.common.embeddings import Embedder
    ec = cfg["models"]["embedding"]
    prov, model = ec.get("provider"), ec.get("model")
    print(f"\n[embedding] provider={prov} model={model}")
    problems = 0
    if prov == "fake":
        print("  fake embedder (offline tests only)")
        return 0
    ok_key = key_present(prov, cfg)
    print(f"  api key ({key_env_for(prov, cfg) or 'none needed'}): {'present' if ok_key else 'MISSING'}")
    priced = _priced(model, pricing, prov)
    print(f"  price in config/pricing.yaml: {'yes' if priced else 'MISSING'}")
    problems += (not ok_key) + (not priced)
    if ping and ok_key and priced:
        try:
            vec = Embedder(cfg, use_cache=False).embed_query("windscreen excess with Apex GlassCare")
            print(f"  ping: ok, dimensions={len(vec)}")
        except Exception as e:
            print(f"  ping FAILED: {type(e).__name__}: {str(e)[:200]}")
            problems += 1
    return problems


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--ping", action="store_true", help="send one tiny request per role through the ledgered client")
    ap.add_argument("--role", choices=ROLES, action="append", help="check only these roles (repeatable)")
    ap.add_argument("--list", metavar="PROVIDER", help="print the model IDs a provider offers to your key (no generation calls)")
    args = ap.parse_args()
    cfg, pricing = load_config(), load_pricing()
    if args.list:
        for mid in sorted(live_models(args.list, cfg)):
            print(mid)
        return 0
    problems = 0
    print(f"budget: MAX_SPEND_USD = {cfg['budget']['max_spend_usd']}")
    for role in (args.role or ROLES):
        rc = cfg["models"][role]
        prov, model = rc.get("provider"), rc.get("model")
        print(f"\n[{role}] provider={prov} model={model}")
        if not prov or not model:
            print("  MISSING: set the provider and model in .env")
            problems += 1
            continue
        ok_key = key_present(prov, cfg)
        print(f"  api key ({key_env_for(prov, cfg) or 'none needed'}): {'present' if ok_key else 'MISSING'}")
        problems += not ok_key
        priced = _priced(model, pricing, prov)
        print(f"  price in config/pricing.yaml: {'yes' if priced else 'MISSING'}")
        problems += not priced
        try:
            llm.check_separation(cfg, role, prov, model)
            print("  R5 model separation: ok")
        except llm.ModelSeparationError as e:
            print(f"  R5: {e}")
            problems += 1
        if not ok_key:
            continue
        try:
            ids = live_models(prov, cfg)
            found = model in ids
            print(f"  model listed by provider: {'yes' if found else 'NO'} ({len(ids)} models available)")
            if not found:
                close = sorted(i for i in ids if any(part in i for part in model.split("-")[:2]))[:12]
                print(f"  similar IDs: {close}")
                problems += 1
        except Exception as e:  # listing is a convenience; report and carry on
            print(f"  could not list models: {type(e).__name__}: {str(e)[:160]}")
        if args.ping and priced:
            try:
                r = llm.complete(role, [{"role": "user", "content": 'Reply with the JSON object {"ok": true} and nothing else.'}],
                                 json_mode=True, use_cache=False, max_output_tokens=600, run_id="provider-check", cfg=cfg)
                print(f"  ping: ok, model_returned={r.model_returned}, served_by={r.served_by}, tokens in/out={r.input_tokens + r.cached_input_tokens}/{r.output_tokens}, "
                      f"latency={r.latency_ms} ms, cost=${r.cost_usd:.6f}{' (provider-reported)' if r.reported_cost_usd is not None else ''}, parsed={r.parsed}")
            except Exception as e:
                print(f"  ping FAILED: {type(e).__name__}: {str(e)[:200]}")
                problems += 1
    if not args.role:
        problems += check_embedding(cfg, pricing, args.ping)
    print(f"\n{'ALL CHECKS PASSED' if not problems else f'{problems} problem(s) to fix'}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
