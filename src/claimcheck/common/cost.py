"""Cost accounting and the budget guard (R8).

Every API call appends one row to results/cost_ledger.csv: time, run_id, role, provider, model,
token counts, cost and latency. No prompt or response content is ever written to the ledger.
"""
from __future__ import annotations

import csv
import threading
from datetime import datetime, timezone
from pathlib import Path

LEDGER_FIELDS = ["time_utc", "run_id", "role", "provider", "model", "input_tokens", "cached_input_tokens",
                 "cache_write_tokens", "output_tokens", "cost_usd", "latency_ms", "cache_hit",
                 "served_by", "reported_cost_usd"]  # added 19 Nov 2026 (D34); older rows are migrated with these blank
_lock = threading.Lock()


class BudgetExceeded(RuntimeError):
    """Raised before a call that could take total spend above MAX_SPEND_USD."""


class PricingMissing(RuntimeError):
    """Raised when a real API call is attempted for a model with no entry in config/pricing.yaml."""


def price_for(model: str, pricing: dict, provider: str | None = None) -> dict:
    """A provider-qualified entry ('openrouter:openai/gpt-oss-120b') wins over the bare model ID, so the same model on a
    free tier and on a paid router is never priced the same by accident."""
    p = (pricing.get(f"{provider}:{model}") if provider else None) or pricing.get(model)
    if not p or p.get("input_per_m") is None or p.get("output_per_m") is None:
        where = f"'{provider}:{model}' or '{model}'" if provider else f"'{model}'"
        raise PricingMissing(f"No price for {where} in config/pricing.yaml; add it before calling the API.")
    return p


def cost_usd(model: str, pricing: dict, input_tokens: int, output_tokens: int,
             cached_input_tokens: int = 0, cache_write_tokens: int = 0, provider: str | None = None) -> float:
    """`input_tokens` = uncached input only; cached reads and cache writes are passed separately."""
    p = price_for(model, pricing, provider)
    pin = p["input_per_m"]
    cached = p.get("cached_input_per_m", pin)
    write = p.get("cache_write_per_m", 1.25 * pin)
    return (input_tokens * pin + cached_input_tokens * cached + cache_write_tokens * write
            + output_tokens * p["output_per_m"]) / 1_000_000


def spent_usd(ledger: Path) -> float:
    if not ledger.exists():
        return 0.0
    with ledger.open(encoding="utf-8") as f:
        return sum(float(r["cost_usd"] or 0) for r in csv.DictReader(f))


def check_budget(ledger: Path, max_spend: float, worst_case_cost: float) -> None:
    spent = spent_usd(ledger)
    if spent + worst_case_cost > max_spend:
        raise BudgetExceeded(f"Budget guard: spent ${spent:.4f}; this call could cost up to ${worst_case_cost:.4f}; "
                             f"limit ${max_spend:.2f}. Raise MAX_SPEND_USD only with Priyank's agreement.")


def _migrate_header(ledger: Path) -> None:
    """Rewrite an older ledger whose header lacks newer columns; existing rows are kept, new columns blank."""
    with ledger.open(encoding="utf-8") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames == LEDGER_FIELDS:
            return
        rows = list(reader)
    with ledger.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=LEDGER_FIELDS)
        w.writeheader()
        w.writerows({k: r.get(k, "") for k in LEDGER_FIELDS} for r in rows)


def append_ledger(ledger: Path, row: dict) -> None:
    ledger.parent.mkdir(parents=True, exist_ok=True)
    with _lock:
        if ledger.exists():
            _migrate_header(ledger)
        new = not ledger.exists()
        with ledger.open("a", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=LEDGER_FIELDS)
            if new:
                w.writeheader()
            w.writerow({"time_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), **{k: row.get(k, "") for k in LEDGER_FIELDS[1:]}})
