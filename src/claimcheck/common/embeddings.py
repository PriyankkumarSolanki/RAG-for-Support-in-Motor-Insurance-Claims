"""Text embeddings computed by our code (never Chroma's default model, brief 6.3), cached by text hash.

Providers (config `models.embedding`, env EMBEDDING_PROVIDER / EMBEDDING_MODEL):
  gemini : google-genai 3.0 `models.embed_content` with task types RETRIEVAL_DOCUMENT / RETRIEVAL_QUERY (D27)
  openai / openrouter : `embeddings.create` (the supervisor's text-embedding-3-small; via OpenRouter as
           "openai/text-embedding-3-small", D35)
  fake   : deterministic hashed bag-of-words vectors for offline tests (no network)
Every real request is costed and ledgered like LLM calls (role "embedding"); cached texts cost nothing.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import sqlite3
import threading
import time
from pathlib import Path

from claimcheck.common import cost as costmod
from claimcheck.common.config import load_config, load_pricing
from claimcheck.paths import ROOT

FAKE_DIM = 256
_TOKEN = re.compile(r"[a-z0-9£]+")


def fake_vector(text: str, dim: int = FAKE_DIM) -> list:
    """Hashed bag of words, L2-normalised: texts sharing words get similar vectors."""
    v = [0.0] * dim
    for tok in _TOKEN.findall(text.lower()):
        h = int(hashlib.md5(tok.encode()).hexdigest(), 16)
        v[h % dim] += 1.0 if (h >> 8) % 2 else -1.0
    n = math.sqrt(sum(x * x for x in v)) or 1.0
    return [x / n for x in v]


class _Cache:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._db = sqlite3.connect(str(path), check_same_thread=False)
        self._db.execute("CREATE TABLE IF NOT EXISTS emb (key TEXT PRIMARY KEY, vec TEXT NOT NULL)")
        self._db.commit()

    def get_many(self, keys: list) -> dict:
        out = {}
        with self._lock:
            for k in keys:
                row = self._db.execute("SELECT vec FROM emb WHERE key = ?", (k,)).fetchone()
                if row:
                    out[k] = json.loads(row[0])
        return out

    def put_many(self, items: dict) -> None:
        with self._lock:
            self._db.executemany("INSERT OR REPLACE INTO emb (key, vec) VALUES (?, ?)", [(k, json.dumps(v)) for k, v in items.items()])
            self._db.commit()


class Embedder:
    def __init__(self, cfg: dict | None = None, provider: str | None = None, model: str | None = None, use_cache: bool = True):
        self.cfg = cfg or load_config()
        ec = self.cfg["models"]["embedding"]
        self.provider = provider or ec["provider"]
        self.model = model or ec["model"]
        self.batch_size = int(ec.get("batch_size", 50))
        self.dims = ec.get("output_dimensionality")
        self.cache = _Cache(ROOT / self.cfg["runtime"].get("embedding_cache_path", ".cache/embeddings.sqlite")) if use_cache and self.provider != "fake" else None
        self._client = None

    @property
    def id(self) -> str:
        """Identifies the vector space; stored with the index so a model change forces a rebuild."""
        return f"{self.provider}:{self.model}:{self.dims or 'default'}"

    def embed_documents(self, texts: list) -> list:
        return self._embed(texts, "RETRIEVAL_DOCUMENT")

    def embed_query(self, text: str) -> list:
        return self._embed([text], "RETRIEVAL_QUERY")[0]

    def embed_queries(self, texts: list) -> list:
        """Several queries in one request (the verifier's targeted search embeds all claims of an answer at once)."""
        return self._embed(texts, "RETRIEVAL_QUERY")

    # ------------------------------------------------------------------
    def _key(self, text: str, task: str) -> str:
        return hashlib.sha256(json.dumps([self.provider, self.model, self.dims, task, text]).encode()).hexdigest()

    def _embed(self, texts: list, task: str) -> list:
        if self.provider == "fake":
            return [fake_vector(t) for t in texts]
        keys = [self._key(t, task) for t in texts]
        found = self.cache.get_many(keys) if self.cache else {}
        todo = [i for i, k in enumerate(keys) if k not in found]
        for start in range(0, len(todo), self.batch_size):
            idx = todo[start:start + self.batch_size]
            vecs = self._request([texts[i] for i in idx], task)
            new = {keys[i]: v for i, v in zip(idx, vecs)}
            found.update(new)
            if self.cache:
                self.cache.put_many(new)
        return [found[k] for k in keys]

    def _request(self, batch: list, task: str) -> list:
        from claimcheck.common.llm import CreditLimitReached, ProviderUnavailable, RateLimited, _is_credit_error, _is_transient
        pricing = load_pricing()
        price = costmod.price_for(self.model, pricing, self.provider)  # refuses unpriced models before any spend
        approx_tokens = sum(len(t) for t in batch) // 4 + 1
        ledger = ROOT / self.cfg["budget"]["ledger_path"]
        costmod.check_budget(ledger, float(self.cfg["budget"]["max_spend_usd"]), approx_tokens * price["input_per_m"] / 1_000_000)
        retry = self.cfg["runtime"]["retry"]
        t0 = time.monotonic()
        for i in range(1, retry["max_attempts"] + 1):
            try:
                vecs, tokens, reported = self._call(batch, task)
                break
            except Exception as e:
                if not _is_transient(e):
                    if _is_credit_error(e):   # a run must stop cleanly, not record the scenario as an error (Phase 4)
                        detail = re.sub(r"https?://\S+", "<url>", " ".join(str(e).split()))[:500]
                        raise CreditLimitReached(f"embedding {self.provider}/{self.model}: out of credit or key limit reached; "
                                                 f"add credit or raise the key's limit, then resume. Provider said: {detail}") from e
                    raise
                if i == retry["max_attempts"]:
                    code = getattr(e, "status_code", None) or getattr(e, "code", None)
                    detail = " ".join(str(e).split())[:1500]
                    raise (RateLimited if code == 429 else ProviderUnavailable)(f"embedding {self.provider}/{self.model}: {detail}") from e
                time.sleep(retry["base_delay_s"] * 2 ** (i - 1))
        tokens = tokens or approx_tokens
        computed = costmod.cost_usd(self.model, pricing, tokens, 0, provider=self.provider)
        costmod.append_ledger(ledger, {"run_id": "embedding", "role": "embedding", "provider": self.provider, "model": self.model,
                                       "input_tokens": tokens, "cached_input_tokens": 0, "cache_write_tokens": 0, "output_tokens": 0,
                                       "cost_usd": round(reported if reported is not None else computed, 8),
                                       "latency_ms": int((time.monotonic() - t0) * 1000), "cache_hit": False,
                                       "served_by": "", "reported_cost_usd": "" if reported is None else reported})
        return vecs

    def _call(self, batch: list, task: str) -> tuple:
        if self.provider == "gemini":
            from google.genai import types
            from claimcheck.common.llm import _client
            client = _client("gemini")
            cfg = {"task_type": task}
            if self.dims:
                cfg["output_dimensionality"] = self.dims
            r = client.models.embed_content(model=self.model, contents=batch, config=types.EmbedContentConfig(**cfg))
            return [list(e.values) for e in r.embeddings], None, None
        compat = (self.cfg.get("openai_compatible") or {}).get(self.provider)
        if self.provider == "openai" or compat is not None:
            # OpenAI itself, or an OpenAI-compatible router such as OpenRouter (model e.g. "openai/text-embedding-3-small")
            from claimcheck.common.llm import _client
            kwargs = {"model": self.model, "input": batch}
            if self.dims:
                kwargs["dimensions"] = self.dims
            r = _client(self.provider, compat).embeddings.create(**kwargs)
            usage = getattr(r, "usage", None)
            reported = getattr(usage, "cost", None) if usage is not None else None
            return ([d.embedding for d in sorted(r.data, key=lambda d: d.index)],
                    getattr(usage, "prompt_tokens", None), float(reported) if reported is not None else None)
        raise ValueError(f"unknown embedding provider {self.provider}")
