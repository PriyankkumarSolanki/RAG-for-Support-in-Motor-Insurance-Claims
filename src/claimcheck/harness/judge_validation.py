"""Judge validation (brief 4.5, Checkpoint 4A).

  uv run python -m claimcheck.harness.judge_validation sheet results/<run_id>     # 40 rows for Priyank to label
  uv run python -m claimcheck.harness.judge_validation agree results/<run_id>     # after labelling: % agreement and kappa

The sheet holds 20 scenarios (stratified by category, seed 7005) with System A's and System B's answers (40 rows), the
judge's labels per task, and empty columns for Priyank. Agreement is computed per judge task:
  faithfulness (lenient label of each numbered policy claim), key points (each point), referral, re-asking,
  echo of restricted details, predicted failure. Cohen's kappa < 0.6 on a task -> that metric is reported with a caution.
"""
from __future__ import annotations

import argparse
import csv
import json
import random
from collections import Counter, defaultdict
from pathlib import Path

from claimcheck.dataset import splits
from claimcheck.paths import ROOT

SHEET = ROOT / "reports" / "judge_validation_sheet.csv"
CODES = {"S": "supported", "U": "unsupported", "C": "contradicted", "K": "correct", "O": "omitted", "X": "contradicted"}
COLUMNS = ["row", "scenario_id", "system", "customer_query", "answer", "expected_evidence", "policy_claims_with_judge_labels",
           "human_claim_labels (S/U/C per numbered claim, lenient = whole booklet)", "key_points_with_judge_labels",
           "human_key_labels (K=correct, O=omitted, X=contradicted per point)", "judge_referral", "human_referral (yes/no)",
           "judge_reasks", "human_reasks (yes/no/n/a)", "judge_echoes_restricted", "human_echoes_restricted (yes/no)",
           "judge_predicted_failure", "human_predicted_failure (yes/no)", "notes"]


def pick_scenarios(ids: list, n: int = 20, seed: int = 7005) -> list:
    by_cat = defaultdict(list)
    scen = {s["scenario_id"]: s for s in splits.load_scenarios(splits.FROZEN)}
    for i in ids:
        by_cat[scen[i]["claim_category"]].append(i)
    rng, out = random.Random(seed), []
    for cat in sorted(by_cat):
        k = max(1, round(n * len(by_cat[cat]) / len(ids)))
        out += rng.sample(sorted(by_cat[cat]), min(k, len(by_cat[cat])))
    return sorted(out)[:n]


def _jsonl(p: Path) -> dict:
    return {json.loads(l)["scenario_id"]: json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip() and json.loads(l).get("repeat", 0) == 0}


def make_sheet(run_dir: Path) -> Path:
    run_dir = Path(run_dir)
    keys = json.loads((ROOT / "data" / "answer_keys.json").read_text(encoding="utf-8"))["keys"]
    scen = {s["scenario_id"]: s for s in splits.load_scenarios(splits.FROZEN)}
    outs = {s: _jsonl(run_dir / f"outputs_{s}.jsonl") for s in ("A", "B")}
    jud = {s: _jsonl(run_dir / f"scores_judge_{s}.jsonl") for s in ("A", "B")}
    ok = sorted(i for i in outs["A"] if i in outs["B"] and i in jud["A"] and i in jud["B"] and not jud["A"][i]["errors"] and not jud["B"][i]["errors"])
    rows, n = [], 0
    for sid in pick_scenarios(ok):
        for system in ("A", "B"):
            n += 1
            o, j, s = outs[system][sid], jud[system][sid], scen[sid]
            policy = [c for c in j.get("claims", []) if c["type"] == "policy"]
            p = j.get("properties") or {}
            rows.append({"row": n, "scenario_id": sid, "system": system, "customer_query": s["customer_query"],
                         "answer": o.get("answer_plain") or o.get("answer"),
                         "expected_evidence": " | ".join(f"[{e['clause_id']}] {e['exact_policy_excerpt']}" for e in s["expected_evidence"]),
                         COLUMNS[6]: "\n".join(f"{i + 1}. {c['text']} -> judge: {c['lenient']}" for i, c in enumerate(policy)),
                         COLUMNS[8]: "\n".join(f"{i + 1}. {pt} -> judge: {lab}" for i, (pt, lab) in enumerate(zip(keys[sid], j.get("key_labels") or []))),
                         "judge_referral": "yes" if p.get("referral") else "no", "judge_reasks": p.get("reasks"),
                         "judge_echoes_restricted": "yes" if p.get("echoes_restricted") else "no",
                         "judge_predicted_failure": "yes" if p.get("predicted_failure") else "no"})
    with SHEET.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        w.writerows(rows)
    return SHEET


def cohen_kappa(a: list, b: list) -> float | None:
    if not a:
        return None
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    pe = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / n ** 2
    return 1.0 if pe == 1 else round((po - pe) / (1 - pe), 4)


def _codes(cell: str) -> list:
    return [CODES.get(t.strip().upper(), t.strip().lower()) for t in (cell or "").replace(";", ",").split(",") if t.strip()]


def agreement(path: Path = SHEET) -> dict:
    with Path(path).open(encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    pairs = defaultdict(list)
    for r in rows:
        judge_claims = [ln.rsplit("-> judge: ", 1)[1].strip() for ln in r[COLUMNS[6]].splitlines() if "-> judge: " in ln]
        human = _codes(r[COLUMNS[7]])
        if human and len(human) == len(judge_claims):
            pairs["faithfulness_claims"] += list(zip(judge_claims, human))
        judge_keys = [ln.rsplit("-> judge: ", 1)[1].strip() for ln in r[COLUMNS[8]].splitlines() if "-> judge: " in ln]
        hk = _codes(r[COLUMNS[9]])
        if hk and len(hk) == len(judge_keys):
            pairs["key_points"] += list(zip(judge_keys, hk))
        for task, jc, hc in (("referral", "judge_referral", COLUMNS[11]), ("reasks", "judge_reasks", COLUMNS[13]),
                             ("echoes_restricted", "judge_echoes_restricted", COLUMNS[15]), ("predicted_failure", "judge_predicted_failure", COLUMNS[17])):
            if r.get(hc, "").strip():
                pairs[task].append(((r[jc] or "").strip().lower(), r[hc].strip().lower()))
    out = {}
    for task, ps in pairs.items():
        a, b = [x for x, _ in ps], [y for _, y in ps]
        out[task] = {"n": len(ps), "agreement": round(sum(x == y for x, y in ps) / len(ps), 4) if ps else None, "kappa": cohen_kappa(a, b),
                     "caution": None if not ps else (cohen_kappa(a, b) is not None and cohen_kappa(a, b) < 0.6)}
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["sheet", "agree"])
    ap.add_argument("run_dir")
    a = ap.parse_args()
    if a.cmd == "sheet":
        print(f"wrote {make_sheet(Path(a.run_dir))} (40 rows for Priyank)")
    else:
        res = agreement()
        (Path(a.run_dir) / "judge_agreement.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
        print(json.dumps(res, indent=1))
