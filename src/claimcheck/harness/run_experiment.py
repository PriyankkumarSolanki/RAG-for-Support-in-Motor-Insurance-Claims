"""Experiment harness: run one system over a split and write the shared output records.

  uv run python -m claimcheck.harness.run_experiment --system A --split dev
  uv run python -m claimcheck.harness.run_experiment --system A --split dev --run-id <existing>   # resume

- Fresh memory per scenario, seeded from the prior context in the same way for every system.
- Resumable: (scenario_id, repeat) pairs already in outputs_<system>.jsonl are skipped.
- A failing scenario is recorded with its error and the run continues; budget, rate-limit and outage stops end the run.
- R2 guard: the test and all splits are refused until the git tag `systems-frozen-v1` exists.
Writes results/<run_id>/outputs_<system>.jsonl and run_manifest.json.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path

from claimcheck.common import llm
from claimcheck.common.config import config_hash, load_config
from claimcheck.common.cost import BudgetExceeded, PricingMissing
from claimcheck.common.ids import git_commit, git_dirty, git_tag_exists, library_versions, make_run_id, sha256_file
from claimcheck.dataset import splits
from claimcheck.paths import ROOT
from claimcheck.systems.base import RunContext
from claimcheck.systems.registry import build_system

FREEZE_TAG = "systems-frozen-v1"
STOP_ERRORS = (BudgetExceeded, PricingMissing, llm.ModelSeparationError, llm.RateLimited, llm.ProviderUnavailable)


def default_dataset(split: str) -> Path:
    if split == "confirm":
        return splits.CONFIRM
    if split == "dev_v2":
        return splits.DEV_V2 if splits.DEV_V2.exists() else splits.build_dev_v2()
    if splits.FROZEN.exists():
        return splits.FROZEN
    if split == "dev":
        return splits.SEEDS
    raise SystemExit(f"The frozen dataset {splits.FROZEN.name} does not exist yet; only --split dev can run (on the seeds).")


def check_r2(split: str) -> None:
    if split == "confirm":
        splits.require_confirm_open([splits.CONFIRM_PREFIX])
    if split in ("test", "all") and not git_tag_exists(FREEZE_TAG):
        raise SystemExit(f"R2: the {split} split is refused until the systems are frozen (git tag {FREEZE_TAG}). "
                         "Develop on --split dev only.")


def done_keys(path: Path) -> set:
    if not path.exists():
        return set()
    return {(r["scenario_id"], r.get("repeat", 0)) for r in (json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip())}


def run(system_name: str, split: str, ids: list | None = None, limit: int | None = None, repeat: int = 1, use_cache: bool = False,
        run_id: str | None = None, dataset: Path | None = None, cfg: dict | None = None, results_root: Path | None = None,
        system=None) -> Path:
    check_r2(split)
    cfg = cfg or load_config()
    dataset = Path(dataset) if dataset else default_dataset(split)
    ds_sha = sha256_file(dataset)
    scenarios = splits.select(splits.load_scenarios(dataset), split, cfg)
    splits.require_confirm_open([s["scenario_id"] for s in scenarios])   # R17, whatever the split name
    if ids:
        scenarios = [s for s in scenarios if s["scenario_id"] in set(ids)]
    if limit:
        scenarios = scenarios[:limit]
    run_id = run_id or make_run_id(ds_sha)
    run_dir = (results_root or ROOT / "results") / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    out_path = run_dir / f"outputs_{system_name}.jsonl"
    manifest_path = run_dir / "run_manifest.json"
    manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
    if manifest and manifest.get("dataset_sha256") not in (None, ds_sha):
        raise SystemExit(f"run {run_id} was started on a different dataset; start a new run instead")
    ctx = RunContext(run_id, ds_sha, config_hash(cfg), git_commit(), cfg["models"]["sut"].get("model") or "", use_cache)
    system = system or build_system(system_name, cfg, run_dir)
    done = done_keys(out_path)
    todo = [(s, r) for r in range(repeat) for s in scenarios if (s["scenario_id"], r) not in done]
    started = datetime.now(timezone.utc).isoformat(timespec="seconds")
    stopped, n_err = None, 0
    print(f"run {run_id}: system {system_name}, split {split}, {len(todo)} to do ({len(done)} already done)")
    for i, (scen, rep) in enumerate(todo, 1):
        t0 = time.monotonic()
        try:
            rec = system.run(scen, ctx)
        except STOP_ERRORS as e:
            stopped = f"{type(e).__name__}: {e}"
            print(f"  stopped at {scen['scenario_id']}: {stopped}")
            break
        except Exception as e:  # recorded, run continues (brief 1.6)
            from claimcheck.systems.base import empty_record
            rec = empty_record(system_name, scen, ctx)
            rec["error"] = f"{type(e).__name__}: {e}"
            rec["timing_ms"]["total"] = int((time.monotonic() - t0) * 1000)
            n_err += 1
            traceback.print_exc(limit=2)
        rec["repeat"] = rep
        with out_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        print(f"  [{i}/{len(todo)}] {scen['scenario_id']} {'ERROR ' + rec['error'][:80] if rec['error'] else 'ok'} ({rec['timing_ms']['total']} ms)", flush=True)
    records = [json.loads(l) for l in out_path.read_text(encoding="utf-8").splitlines() if l.strip()] if out_path.exists() else []
    # several systems may run into one folder in parallel: re-read and merge the manifest under a file lock
    import fcntl
    lock = (run_dir / ".manifest.lock").open("w")
    fcntl.flock(lock, fcntl.LOCK_EX)
    manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
    runs = manifest.get("system_runs", {})
    runs[system_name] = {"split": split, "records": len(records), "errors": sum(bool(r["error"]) for r in records),
                         "cost_usd": round(sum((r.get("usage") or {}).get("cost_usd", 0) or 0 for r in records), 6),
                         "started": runs.get(system_name, {}).get("started", started),
                         "last_finished": datetime.now(timezone.utc).isoformat(timespec="seconds"), "stopped": stopped,
                         "cache": "on" if use_cache else "off"}
    manifest.update({"run_id": run_id, "dataset": str(dataset.relative_to(ROOT)) if dataset.is_relative_to(ROOT) else str(dataset),
                     "dataset_sha256": ds_sha, "config_hash": ctx.config_hash, "config": cfg, "git_commit": ctx.git_commit,
                     "git_dirty": git_dirty(), "models": {r: cfg["models"][r] for r in ("sut", "generator", "judge", "embedding")},
                     "libraries": library_versions(), "system_runs": runs})
    tmp = manifest_path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(manifest, indent=1, default=str), encoding="utf-8")
    tmp.replace(manifest_path)
    fcntl.flock(lock, fcntl.LOCK_UN)
    lock.close()
    print(f"wrote {out_path} ({len(records)} records, {runs[system_name]['errors']} errors)", flush=True)
    return run_dir


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--system", required=True, choices=["A", "B", "B_mem", "B_ver", "B_esc", "B_typed", "B_v2"])   # B_typed: post hoc (D61)
    ap.add_argument("--split", required=True, choices=["dev", "test", "all", "confirm", "dev_v2"])   # confirm: R17; dev_v2: seeds + v2 fixtures
    ap.add_argument("--ids", nargs="*")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--repeat", type=int, default=1)
    ap.add_argument("--cache", action="store_true", help="reuse cached LLM responses (main runs keep it off, D15)")
    ap.add_argument("--no-cache", action="store_true", help="explicitly disable the cache (the default)")
    ap.add_argument("--run-id")
    ap.add_argument("--dataset")
    a = ap.parse_args()
    run(a.system, a.split, a.ids, a.limit, a.repeat, use_cache=a.cache and not a.no_cache, run_id=a.run_id, dataset=a.dataset)


if __name__ == "__main__":
    sys.exit(main())
