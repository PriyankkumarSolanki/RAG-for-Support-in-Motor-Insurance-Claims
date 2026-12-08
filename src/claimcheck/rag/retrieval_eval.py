"""Retrieval-only evaluation of the shared retriever (brief 1.3): recall@k (any / all) and MRR over expected clauses.

  uv run python -m claimcheck.rag.retrieval_eval --dataset data/seed_scenarios.json

The retriever is shared and fixed, so measuring it on all 200 is allowed. R2: only aggregates are written for
non-seed scenarios; per-scenario rows are written for the dev seeds only.
"""
from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path

from claimcheck.common.config import load_config
from claimcheck.common.ids import sha256_file
from claimcheck.dataset import splits
from claimcheck.paths import ROOT
from claimcheck.rag.retriever import Retriever


def score(expected: list, got: list) -> dict:
    first = next((i for i, c in enumerate(got, 1) if c in expected), None)
    return {"any": first is not None, "all": set(expected) <= set(got), "rr": 1 / first if first else 0.0}


def aggregate(rows: list) -> dict:
    n = len(rows)
    return {"n": n, "recall_any": round(sum(r["any"] for r in rows) / n, 4) if n else None,
            "recall_all": round(sum(r["all"] for r in rows) / n, 4) if n else None,
            "mrr": round(sum(r["rr"] for r in rows) / n, 4) if n else None}


def run(dataset: Path, retriever: Retriever | None = None, cfg: dict | None = None, out_dir: Path | None = None) -> dict:
    cfg = cfg or load_config()
    retriever = retriever or Retriever()
    dev = splits.dev_ids(cfg)
    rows = []
    for s in splits.load_scenarios(dataset):
        got = [c["clause_id"] for c in retriever.retrieve(s["customer_query"])]
        expected = list(dict.fromkeys(e["clause_id"] for e in s["expected_evidence"]))
        rows.append({"scenario_id": s["scenario_id"], "split": "dev" if s["scenario_id"] in dev else "test",
                     "category": s["claim_category"], "trap": "VERIFICATION_TRAP" in s["control_tags"],
                     "expected": expected, "retrieved": got, **score(expected, got)})
    groups = defaultdict(list)
    for r in rows:
        for key in ("all", f"split:{r['split']}", f"category:{r['category']}", f"trap:{r['trap']}"):
            groups[key].append(r)
    report = {"dataset": str(dataset), "dataset_sha256": sha256_file(dataset), "k": retriever.k, "embedder": retriever.index.embedder.id,
              "collection": retriever.index.name, "groups": {k: aggregate(v) for k, v in sorted(groups.items())}}
    out_dir = out_dir or ROOT / "reports"
    out_dir.mkdir(exist_ok=True)
    (out_dir / "retrieval_eval.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    (out_dir / "retrieval_eval_dev_rows.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows if r["split"] == "dev"), encoding="utf-8")
    return report


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", default=str(splits.FROZEN if splits.FROZEN.exists() else splits.SEEDS))
    print(json.dumps(run(Path(ap.parse_args().dataset)), indent=1))
