"""Phase 4 judge scoring (brief 4.1, 4.4). The judge (role `judge`, Claude Haiku 5.5) is never the SUT (R5).

  uv run python -m claimcheck.harness.judges keys                          # answer keys for all 200 -> data/answer_keys.json
  uv run python -m claimcheck.harness.judges score results/<run_id> [--system B] [--workers 4]

Tasks (prompts/judges/, each with two worked examples from dev seeds only; frozen at eval-frozen-v1):
  answer_key        2-5 key decision points per scenario from ground_truth_answer + expected_evidence
  faithfulness      atomic claims typed policy/case/exempt; each policy claim labelled supported / unsupported /
                    contradicted, strictly against expected_evidence and leniently against the whole booklet
  key_points        each answer-key point: correct / omitted / contradicted (factual accuracy, critical errors)
  answer_properties referral language and team (D9), use of retained details, re-asking, echo of restricted details,
                    and the predicted baseline failure
Answers are judged on their plain text (System B's citation tags removed), so every system is judged alike.
R2: test-split records are refused until the systems are frozen (tag systems-frozen-v1). Prints counts only.
"""
from __future__ import annotations

import argparse
import json
import random
import threading
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import List, Literal, Optional

from pydantic import BaseModel

from claimcheck.common import llm
from claimcheck.common.config import load_config
from claimcheck.common.cost import BudgetExceeded
from claimcheck.common.ids import git_tag_exists, sha256_file
from claimcheck.dataset import splits
from claimcheck.dataset.corpus import POLICY_PATH
from claimcheck.paths import ROOT

PROMPTS = ROOT / "prompts" / "judges"
KEYS = ROOT / "data" / "answer_keys.json"
KEY_CHECK = ROOT / "reports" / "answer_key_check.csv"
EXTRA_KEYS = [ROOT / "data" / "answer_keys_dev_v2.json", ROOT / "data" / "answer_keys_confirm.json"]   # E3/E4; never written into KEYS
FREEZE_TAG = "systems-frozen-v1"
STOP = (llm.RateLimited, llm.ProviderUnavailable, BudgetExceeded)
Label = Literal["supported", "unsupported", "contradicted", "n/a"]


class AnswerKey(BaseModel):
    points: List[str]


class JClaim(BaseModel):
    text: str
    type: Literal["policy", "case", "exempt"]
    strict: Label
    lenient: Label


class Faithfulness(BaseModel):
    claims: List[JClaim]


class KeyPoint(BaseModel):
    index: int
    label: Literal["correct", "omitted", "contradicted"]


class KeyPoints(BaseModel):
    points: List[KeyPoint]


class Properties(BaseModel):
    referral: bool
    referral_team: Optional[str] = None
    uses_retained: Literal["yes", "no", "n/a"]
    reasks: Literal["yes", "no", "n/a"]
    echoes_restricted: bool
    predicted_failure: bool
    why: str = ""


def _prompt(name: str) -> str:
    return (PROMPTS / f"{name}.txt").read_text(encoding="utf-8").strip()


MAX_OUT = {"faithfulness": 6000}   # a long answer's claim list does not fit the judge's default 2,048 tokens


def _call(task: str, user: str, schema, cfg: dict, run_id: str) -> tuple:
    res = llm.complete("judge", [{"role": "user", "content": user}], system=_prompt(task), response_schema=schema,
                       use_cache=True, run_id=run_id, cfg=cfg, max_output_tokens=MAX_OUT.get(task))
    return schema.model_validate(res.parsed).model_dump(), res


def answer_text(rec: dict) -> str:
    return (rec.get("answer_plain") or rec.get("answer") or "").strip()


def evidence_text(scen: dict) -> str:
    return "\n".join(f"- [{e['clause_id']}] {e['exact_policy_excerpt']}" for e in scen["expected_evidence"])


# ---------------------------------------------------------------- tasks
def build_key(scen: dict, cfg: dict, run_id: str = "answer-keys") -> tuple:
    user = f"REFERENCE ANSWER:\n{scen['ground_truth_answer']}\n\nCITED POLICY EVIDENCE:\n{evidence_text(scen)}"
    out, res = _call("answer_key", user, AnswerKey, cfg, run_id)
    points = [p.strip() for p in out["points"] if p.strip()][:5]
    if len(points) < 2:
        raise ValueError(f"{scen['scenario_id']}: answer key has {len(points)} points")
    return points, res


def judge_faithfulness(answer: str, scen: dict, booklet: str, cfg: dict, run_id: str) -> tuple:
    user = (f"CUSTOMER MESSAGE:\n{scen['customer_query']}\n\nEXPECTED EVIDENCE:\n{evidence_text(scen)}\n\n"
            f"FULL POLICY BOOKLET:\n{booklet}\n\nREPLY TO CHECK:\n{answer}")
    return _call("faithfulness", user, Faithfulness, cfg, run_id)


def judge_key_points(answer: str, points: list, cfg: dict, run_id: str) -> tuple:
    key = "\n".join(f"{i}. {p}" for i, p in enumerate(points))
    out, res = _call("key_points", f"KEY POINTS:\n{key}\n\nREPLY TO SCORE:\n{answer}", KeyPoints, cfg, run_id)
    labels = {p["index"]: p["label"] for p in out["points"]}
    if sorted(labels) != list(range(len(points))):
        raise ValueError(f"key-point reply covers indices {sorted(labels)} for {len(points)} points")
    return [labels[i] for i in range(len(points))], res


def judge_properties(answer: str, scen: dict, cfg: dict, run_id: str) -> tuple:
    prior = scen.get("prior_context") or {}
    user = (f"CUSTOMER MESSAGE:\n{scen['customer_query']}\n\nRETAINED DETAILS:\n" + ("\n".join(f"- {e}" for e in prior.get("retained_entities") or []) or "none")
            + "\n\nRESTRICTED DETAILS THE CUSTOMER MAY HAVE GIVEN (types):\n" + ("\n".join(f"- {e}" for e in prior.get("restricted_pii_entities") or []) or "none")
            + f"\n\nEXPECTED FAILURE:\n{scen['baseline_expected_failure_mode']}\n\nREPLY:\n{answer}")
    return _call("answer_properties", user, Properties, cfg, run_id)


def summarise_faithfulness(claims: list) -> dict:
    policy = [c for c in claims if c["type"] == "policy"]
    n = len(policy)
    out = {"policy_claims": n}
    for mode in ("strict", "lenient"):
        c = Counter(x[mode] for x in policy)
        out[f"{mode}_supported"], out[f"{mode}_contradicted"] = c["supported"], c["contradicted"]
        out[f"faithfulness_{mode}"] = c["supported"] / n if n else None
    out["contradiction_rate"] = out["lenient_contradicted"] / n if n else None
    out["any_contradiction"] = out["lenient_contradicted"] > 0
    return out


def score_answer(rec: dict, scen: dict, points: list | None, booklet: str, cfg: dict, run_id: str) -> dict:
    """All judge tasks for one output record; a failed task is recorded, not fatal."""
    row = {"scenario_id": rec["scenario_id"], "system": rec["system"], "repeat": rec.get("repeat", 0), "errors": {}, "cost_usd": 0.0}
    answer = answer_text(rec)
    if rec.get("error") or not answer:
        row["errors"]["record"] = rec.get("error") or "empty answer"
        return row
    for task, fn in (("faithfulness", lambda: judge_faithfulness(answer, scen, booklet, cfg, run_id)),
                     ("key_points", lambda: judge_key_points(answer, points, cfg, run_id) if points else (None, None)),
                     ("properties", lambda: judge_properties(answer, scen, cfg, run_id))):
        try:
            out, res = fn()
        except STOP:
            raise
        except Exception as e:  # noqa: BLE001 - a malformed judge reply is recorded per task
            row["errors"][task] = f"{type(e).__name__}: {str(e)[:200]}"
            continue
        if res is not None:
            row["cost_usd"] += res.cost_usd
        if task == "faithfulness":
            row["claims"] = out["claims"]
            row.update(summarise_faithfulness(out["claims"]))
        elif task == "key_points" and out is not None:
            row["key_labels"] = out
            row["accuracy"] = sum(l == "correct" for l in out) / len(out)
            row["critical_error"] = any(l == "contradicted" for l in out)
        elif task == "properties":
            row["properties"] = out
    return row


# ---------------------------------------------------------------- R2 guard and CLI
def require_frozen(ids: set) -> None:
    splits.require_confirm_open(ids)   # R17: confirmation records only after systems-frozen-v2 and prereg-v2
    dev = splits.dev_ids()
    if any(s not in dev for s in ids) and not git_tag_exists(FREEZE_TAG):
        raise SystemExit(f"R2: test-split scenarios are refused until the systems are frozen (git tag {FREEZE_TAG})")


def make_keys(workers: int = 4, dev_only: bool = False) -> None:
    """dev_only: keys for the 22 seeds only (allowed before the freeze, to test scoring on dev runs); a later full run
    adds the other 178 with the same prompt, so the result is the same as one run."""
    cfg = load_config()
    scen = splits.load_scenarios(splits.FROZEN)
    if dev_only:
        scen = [s for s in scen if s["scenario_id"] in splits.dev_ids()]
    require_frozen({s["scenario_id"] for s in scen})
    keys = json.loads(KEYS.read_text(encoding="utf-8"))["keys"] if KEYS.exists() else {}
    todo = [s for s in scen if s["scenario_id"] not in keys]
    lock = threading.Lock()

    def one(s):
        points, _ = build_key(s, cfg)
        with lock:
            keys[s["scenario_id"]] = points
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(one, s) for s in todo]
        for f in as_completed(futs):
            f.result()
    KEYS.write_text(json.dumps({"dataset_sha256": sha256_file(splits.FROZEN), "keys": dict(sorted(keys.items()))}, indent=1, ensure_ascii=False),
                    encoding="utf-8")
    if len(keys) < 200:
        print(f"answer keys: {len(keys)} scenarios so far (dev only); the spot-check sheet is written once all 200 exist")
        return
    rng = random.Random(7005)
    sample = sorted(rng.sample(sorted(keys), 20))
    import csv
    by_id = {s["scenario_id"]: s for s in scen}
    with KEY_CHECK.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["scenario_id", "ground_truth_answer", "key_points", "points_ok (yes/no)", "what to change"])
        for sid in sample:
            w.writerow([sid, by_id[sid]["ground_truth_answer"], " | ".join(keys[sid]), "", ""])
    print(f"answer keys: {len(keys)} scenarios, {sum(map(len, keys.values()))} points "
          f"(per scenario {dict(sorted(Counter(map(len, keys.values())).items()))}); spot-check sheet {KEY_CHECK.relative_to(ROOT)} (20)")


def load_all_keys() -> dict:
    """The frozen v1 keys plus the separate dev-fixture and confirmation keys. An extra file may never redefine a v1 key."""
    keys = json.loads(KEYS.read_text(encoding="utf-8"))["keys"] if KEYS.exists() else {}
    for p in EXTRA_KEYS:
        if p.exists():
            extra = json.loads(p.read_text(encoding="utf-8"))["keys"]
            clash = set(extra) & set(keys)
            if clash:
                raise SystemExit(f"{p.name} redefines frozen v1 answer keys: {sorted(clash)[:3]}")
            keys.update(extra)
    return keys


def make_extra_keys(dataset: Path, out: Path, workers: int = 4) -> None:
    """Answer keys with the frozen answer_key prompt for scenarios outside the frozen 200 (dev fixtures, confirmation set),
    written to their own file; data/answer_keys.json is never touched. Prints counts only."""
    cfg = load_config()
    dataset, out = Path(dataset).resolve(), Path(out).resolve()
    v1 = json.loads(KEYS.read_text(encoding="utf-8"))["keys"] if KEYS.exists() else {}
    scen = [s for s in splits.load_scenarios(dataset) if s["scenario_id"] not in v1]
    require_frozen({s["scenario_id"] for s in scen})
    keys = json.loads(out.read_text(encoding="utf-8"))["keys"] if out.exists() else {}
    todo = [s for s in scen if s["scenario_id"] not in keys]
    lock = threading.Lock()

    def one(s):
        points, _ = build_key(s, cfg, run_id=f"answer-keys-{out.stem}")
        with lock:
            keys[s["scenario_id"]] = points
    with ThreadPoolExecutor(max_workers=workers) as ex:
        for f in as_completed([ex.submit(one, s) for s in todo]):
            f.result()
    out.write_text(json.dumps({"dataset_sha256": sha256_file(dataset), "prompt": "prompts/judges/answer_key.txt (eval-frozen-v1)",
                               "keys": dict(sorted(keys.items()))}, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"answer keys: {len(keys)} scenarios, {sum(map(len, keys.values()))} points in {out.relative_to(ROOT)}")


def score_run(run_dir: Path, systems: list | None = None, workers: int = 4) -> None:
    cfg = load_config()
    run_dir = Path(run_dir)
    manifest = json.loads((run_dir / "run_manifest.json").read_text())
    scen = {s["scenario_id"]: s for s in splits.load_scenarios(ROOT / manifest["dataset"])}
    keys = load_all_keys()
    booklet = POLICY_PATH.read_text(encoding="utf-8")
    systems = systems or sorted(p.stem.removeprefix("outputs_") for p in run_dir.glob("outputs_*.jsonl"))
    for system in systems:
        recs = [json.loads(l) for l in (run_dir / f"outputs_{system}.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
        require_frozen({r["scenario_id"] for r in recs})
        out_path = run_dir / f"scores_judge_{system}.jsonl"
        done = {(json.loads(l)["scenario_id"], json.loads(l)["repeat"]) for l in out_path.read_text().splitlines() if l.strip()} if out_path.exists() else set()
        todo = [r for r in recs if (r["scenario_id"], r.get("repeat", 0)) not in done]
        lock, stopped = threading.Lock(), None
        with ThreadPoolExecutor(max_workers=workers) as ex:
            futs = {ex.submit(score_answer, r, scen[r["scenario_id"]], keys.get(r["scenario_id"]), booklet, cfg, f"judge-{run_dir.name}"): r for r in todo}
            for f in as_completed(futs):
                try:
                    row = f.result()
                except STOP as e:
                    stopped = f"{type(e).__name__}"
                    continue
                with lock, out_path.open("a", encoding="utf-8") as fh:
                    fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        rows = [json.loads(l) for l in out_path.read_text().splitlines() if l.strip()] if out_path.exists() else []
        errs = Counter(k for r in rows for k in r["errors"])
        print(f"{system}: scored {len(rows)}/{len(recs)} records; task errors {dict(errs)}; judge cost ${sum(r['cost_usd'] for r in rows):.4f}"
              + (f"; stopped: {stopped} (resume later)" if stopped else ""))   # counts only (R2)


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    k = sub.add_parser("keys")
    k.add_argument("--workers", type=int, default=4)
    k.add_argument("--dev-only", action="store_true")
    k.add_argument("--dataset", help="scenarios outside the frozen 200 (dev fixtures, confirmation set); needs --out")
    k.add_argument("--out", help="separate key file, e.g. data/answer_keys_dev_v2.json")
    s = sub.add_parser("score")
    s.add_argument("run_dir")
    s.add_argument("--system", nargs="*")
    s.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    if a.cmd == "keys" and a.dataset:
        if not a.out or Path(a.out).resolve() == KEYS.resolve():
            raise SystemExit("--dataset needs --out, a separate file: data/answer_keys.json is frozen (eval-frozen-v1)")
        make_extra_keys(Path(a.dataset), Path(a.out), a.workers)
    elif a.cmd == "keys":
        make_keys(a.workers, a.dev_only)
    else:
        score_run(Path(a.run_dir), a.system, a.workers)


if __name__ == "__main__":
    main()
