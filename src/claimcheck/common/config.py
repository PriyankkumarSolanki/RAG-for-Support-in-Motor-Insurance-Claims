"""Experiment configuration: config/default.yaml, overridden by environment variables (.env).

Model roles (R5): `sut` (inside Systems A/B), `generator` (writes scenarios), `judge` (scores outputs).
Environment overrides: SUT_PROVIDER / SUT_MODEL, GENERATOR_PROVIDER / GENERATOR_MODEL,
JUDGE_PROVIDER / JUDGE_MODEL, EMBEDDING_PROVIDER / EMBEDDING_MODEL, MAX_SPEND_USD. SYSTEM_UNDER_TEST_MODEL is kept as an
alias for SUT_MODEL (used by the M2 generate.py instructions).
API keys are never read here: each provider SDK reads its own key from the environment.
"""
from __future__ import annotations

import copy
import hashlib
import json
import os
from functools import lru_cache

import yaml

from claimcheck.paths import ROOT

CONFIG_PATH = ROOT / "config" / "default.yaml"
PRICING_PATH = ROOT / "config" / "pricing.yaml"
ROLES = ("sut", "generator", "judge")


def _load_dotenv() -> None:
    try:
        from dotenv import load_dotenv
    except ImportError:  # optional dependency
        return
    load_dotenv(ROOT / ".env", override=False)


@lru_cache(maxsize=None)
def _yaml(path: str) -> dict:
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def load_config(env: dict | None = None) -> dict:
    """Return the merged configuration. `env` lets tests pass an explicit environment."""
    if env is None:
        _load_dotenv()
        env = dict(os.environ)
    cfg = copy.deepcopy(_yaml(str(CONFIG_PATH)))
    models = cfg["models"]
    for role in ROLES:
        up = role.upper()
        if env.get(f"{up}_PROVIDER"):
            models[role]["provider"] = env[f"{up}_PROVIDER"]
        if env.get(f"{up}_MODEL"):
            models[role]["model"] = env[f"{up}_MODEL"]
    if not models["sut"].get("model") and env.get("SYSTEM_UNDER_TEST_MODEL"):
        models["sut"]["model"] = env["SYSTEM_UNDER_TEST_MODEL"]
    if env.get("EMBEDDING_PROVIDER"):
        models["embedding"]["provider"] = env["EMBEDDING_PROVIDER"]
    if env.get("EMBEDDING_MODEL"):
        models["embedding"]["model"] = env["EMBEDDING_MODEL"]
    if env.get("MAX_SPEND_USD"):
        cfg["budget"]["max_spend_usd"] = float(env["MAX_SPEND_USD"])
    return cfg


def load_pricing() -> dict:
    return (_yaml(str(PRICING_PATH)).get("models") or {})


def config_hash(cfg: dict) -> str:
    return hashlib.sha256(json.dumps(cfg, sort_keys=True, default=str).encode()).hexdigest()[:16]
