"""Sampling-plan reproducibility and the D10 knowledge-update column."""
import csv
import hashlib
import io
import json

from claimcheck.dataset import build_plan
from claimcheck.paths import ROOT

ORIGINAL_MD5 = "a28d69fcffae8c632e714add5a69c426"  # data/sampling_plan.csv as delivered in M2 (14 columns)
SEED_IDS = {s["scenario_id"] for s in json.loads((ROOT / "data" / "seed_scenarios.json").read_text())}


def _csv(rows, fields):
    buf = io.StringIO(newline="")
    w = csv.DictWriter(buf, fieldnames=fields, extrasaction="ignore")
    w.writeheader()
    w.writerows(rows)
    return buf.getvalue()


def test_original_14_columns_reproduce_m2_plan_byte_for_byte():
    rows = build_plan.build()
    assert hashlib.md5(_csv(rows, build_plan.ORIGINAL_COLUMNS).encode()).hexdigest() == ORIGINAL_MD5


def test_committed_plan_matches_build():
    rows = build_plan.build()
    fields = ["scenario_id"] + [k for k in rows[0] if k != "scenario_id"]
    assert fields[-1] == "knowledge_update" and fields[:14] == build_plan.ORIGINAL_COLUMNS
    assert (ROOT / "data" / "sampling_plan.csv").read_bytes() == _csv(rows, fields).encode("utf-8")


def test_twelve_knowledge_update_slots_non_seed_utilisation():
    rows = build_plan.build()
    ku = [r for r in rows if r["knowledge_update"]]
    assert len(ku) == 12
    assert all(r["memory_requirement"] == "MEMORY_UTILISATION" for r in ku)
    assert not {r["scenario_id"] for r in ku} & SEED_IDS
    assert {r["scenario_id"] for r in ku} == {r["scenario_id"] for r in build_plan.build() if r["knowledge_update"]}  # deterministic
