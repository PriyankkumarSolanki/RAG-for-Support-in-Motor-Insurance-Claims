"""Progress of dataset generation, for watching a run from a second terminal.

  uv run python -m claimcheck.dataset.progress            # one snapshot
  uv run python -m claimcheck.dataset.progress --watch 30 # refresh every 30 s (Ctrl+C to stop)
"""
import argparse
import csv
import json
import time
from collections import Counter

from claimcheck.common.config import load_config
from claimcheck.dataset.generate import GEN_LOG, SEEDS, WORKING
from claimcheck.dataset.validate import load_plan
from claimcheck.paths import ROOT


def snapshot() -> str:
    plan = load_plan()
    seeds = {s["scenario_id"] for s in json.loads(SEEDS.read_text(encoding="utf-8"))}
    done = [json.loads(l)["scenario_id"] for l in WORKING.read_text(encoding="utf-8").splitlines() if l.strip()] if WORKING.exists() else []
    done_set = set(done)
    log = [json.loads(l) for l in GEN_LOG.read_text(encoding="utf-8").splitlines() if l.strip()] if GEN_LOG.exists() else []
    failing = sorted({r["scenario_id"] for r in log if not r["ok"]} - done_set)
    left = Counter(s["claim_category"] for sid, s in plan.items() if sid not in done_set)
    cfg = load_config()
    ledger = ROOT / cfg["budget"]["ledger_path"]
    spent = 0.0
    if ledger.exists():
        with ledger.open(encoding="utf-8") as f:
            spent = sum(float(r["cost_usd"] or 0) for r in csv.DictReader(f))
    gen_ok = [r for r in log if r["ok"]]
    lines = [f"ClaimCheck generation progress  ({time.strftime('%H:%M:%S')})",
             f"  generator: {cfg['models']['generator'].get('provider')} / {cfg['models']['generator'].get('model')}",
             f"  filled:    {len(done_set)} / {len(plan)}   (seeds {len(seeds & done_set)}, generated {len(done_set - seeds)}, remaining {len(plan) - len(done_set)})",
             f"  attempts:  first-try passes {sum(r['attempts'] == 1 for r in gen_ok)} / {len(gen_ok)} generated"
             + (f", mean attempts {sum(r['attempts'] for r in gen_ok) / len(gen_ok):.2f}" if gen_ok else ""),
             f"  tokens:    in {sum(r['input_tokens'] for r in log):,}  out {sum(r['output_tokens'] for r in log):,}   spend so far: ${spent:.4f} of ${cfg['budget']['max_spend_usd']}",
             f"  remaining by category: {dict(left) or 'none'}"]
    if failing:
        lines.append(f"  failed and not yet filled ({len(failing)}): {', '.join(failing)}  -> re-run the generate command to retry")
    lines.append("  last 5 slots:")
    for r in log[-5:]:
        status = f"ok (attempt {r['attempts']})" if r["ok"] else "FAILED: " + "; ".join(r["errors"])[:110]
        lines.append(f"    {r['time']}  {r['scenario_id']}  {status}")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--watch", type=int, metavar="SECONDS")
    args = ap.parse_args()
    if not args.watch:
        print(snapshot())
        return
    try:
        while True:
            print("\033[2J\033[H" + snapshot(), flush=True)
            time.sleep(args.watch)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
