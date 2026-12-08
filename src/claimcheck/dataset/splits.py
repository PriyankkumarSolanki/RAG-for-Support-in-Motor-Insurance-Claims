"""Dev / test split (decision D11): dev = the 22 hand-written seeds, test = the other 178."""
from __future__ import annotations

import json
from pathlib import Path

from claimcheck.common.config import load_config
from claimcheck.paths import ROOT

FROZEN = ROOT / "data" / "motor_claims_rag_eval_200.json"
SEEDS = ROOT / "data" / "seed_scenarios.json"
CONFIRM = ROOT / "data" / "confirm_100.json"
DEV_FIXTURES = ROOT / "data" / "dev_fixtures_v2.json"
DEV_V2 = ROOT / "data" / "dev_v2.json"   # the 22 dev seeds (from the frozen dataset) plus the v2 dev fixtures (final brief E3.1)
CONFIRM_PREFIX = "CNF_SCN_"
CONFIRM_TAGS = ("systems-frozen-v2", "prereg-v2")   # R17: both must exist before any confirmation record is run or scored


def build_dev_v2() -> Path:
    """Write data/dev_v2.json: the frozen dataset's 22 dev seeds, then the hand-written v2 fixtures. Deterministic."""
    seeds = [x for x in load_scenarios(FROZEN) if x["scenario_id"] in dev_ids()]
    fixtures = json.loads(DEV_FIXTURES.read_text(encoding="utf-8"))
    DEV_V2.write_text(json.dumps(sorted(seeds, key=lambda x: x["scenario_id"]) + fixtures, indent=1, ensure_ascii=False), encoding="utf-8")
    return DEV_V2


def is_confirm(scenario_id: str) -> bool:
    return str(scenario_id).startswith(CONFIRM_PREFIX)


def require_confirm_open(ids) -> None:
    """R17 (final brief): refuse any confirmation-set record until systems-frozen-v2 and prereg-v2 both exist."""
    from claimcheck.common.ids import git_tag_exists
    if any(is_confirm(i) for i in ids) and not all(git_tag_exists(t) for t in CONFIRM_TAGS):
        raise SystemExit(f"R17: confirmation-set records are refused until both git tags {' and '.join(CONFIRM_TAGS)} exist")


def dev_ids(cfg: dict | None = None) -> set:
    return set((cfg or load_config())["split"]["dev_ids"])


def load_scenarios(path: Path) -> list:
    text = Path(path).read_text(encoding="utf-8")
    return [json.loads(l) for l in text.splitlines() if l.strip()] if str(path).endswith(".jsonl") else json.loads(text)


def select(scenarios: list, split: str, cfg: dict | None = None) -> list:
    dev = dev_ids(cfg)
    if split == "dev":
        return [s for s in scenarios if s["scenario_id"] in dev]
    if split == "test":
        return [s for s in scenarios if s["scenario_id"] not in dev]
    if split == "all":
        return list(scenarios)
    if split == "confirm":
        return [s for s in scenarios if is_confirm(s["scenario_id"])]
    if split == "dev_v2":   # seeds + v2 fixtures; only dev data, so R2 never refuses it
        return [s for s in scenarios if s["scenario_id"] in dev or str(s["scenario_id"]).startswith("DEV_V2_")]
    raise ValueError(f"unknown split {split}")
