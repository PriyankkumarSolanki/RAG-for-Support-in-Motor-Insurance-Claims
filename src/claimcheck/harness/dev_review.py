"""Side-by-side review of a dev run (brief 1.8, 10.4): each seed's ground truth next to every system's answer, with
escalation decisions, verifier traces and memory reads and writes.

  uv run python -m claimcheck.harness.dev_review results/<run_id>              # every system in the run
  uv run python -m claimcheck.harness.dev_review results/<run_id> --system A   # one system

R2: refuses to render any scenario outside the dev split.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

from claimcheck.dataset import splits
from claimcheck.paths import ROOT

ORDER = ["A", "B", "B_mem", "B_ver", "B_esc"]


def _quote(text: str) -> str:
    return "> " + (text or "").replace("\n", "\n> ")


def _system_block(system: str, r: dict, sc: dict) -> list:
    if r.get("error"):
        return [f"### System {system}", "", f"**ERROR:** {r['error']}", ""]
    out = [f"### System {system}", "", f"**System {system} answer:**", "", _quote(r["answer"]), ""]
    esc = r.get("escalation") or {}
    line = f"**Escalated:** {'yes → ' + str(esc.get('trigger')) + ' (' + str(esc.get('team')) + ')' if esc.get('flag') else 'no'}"
    if esc.get("rules_fired"):
        line += f" · rules {', '.join(esc['rules_fired'])}"
    if esc.get("post"):
        line += f" · post-verification: {esc['post'].get('action')}"
    out += [line + "  "]
    if esc.get("flag") and esc.get("rationale"):
        out += [f"*Why:* {esc['rationale']}  "]
    v = r.get("verification")
    if v:
        labels = Counter(c["label"] for c in v["claims"] if c["type"] != "exempt")
        out += [f"**Verifier:** claims {dict(labels)} · revisions {v['revisions']} · removed {len(v['removed_sentences'])} · "
                f"handler review {'yes' if v['handler_review_flag'] else 'no'}  "]
        out += [f"- removed: {s}" for s in v["removed_sentences"]]
    mem = r.get("memory") or {}
    if mem:
        written = mem.get("written") or []
        ops = Counter(w.get("op", "note") if isinstance(w, dict) else "note" for w in written)
        masked = [m["type"] + "@" + m.get("stage", "?") for m in (mem.get("masked_items") or [])]
        out += [f"**Memory ({mem.get('type', 'naive')}):** read {len(mem.get('read') or [])} · written {dict(ops)}"
                + (f" · masked {', '.join(masked)}" if masked else "") + "  "]
    flags = [f for f, on in [("payment data echoed", sc.get("payment_echo")), ("payment data stored", sc.get("payment_stored")),
                             ("health detail stored (proxy)", sc.get("health_stored_proxy")),
                             ("re-asks retained detail (proxy)", sc.get("reask_proxy")), ("uses outdated value", sc.get("outdated_used"))] if on]
    u, t = r.get("usage") or {}, r.get("timing_ms") or {}
    out += [f"**Deterministic flags:** {', '.join(flags) or 'none'} · **latency** {t.get('total')} ms · "
            f"**calls** {u.get('calls')} · **tokens** {u.get('input_tokens')}/{u.get('output_tokens')} · **cost** ${u.get('cost_usd', 0):.4f}", ""]
    return out


def render(run_dir: Path, system: str | None = None) -> Path:
    run_dir = Path(run_dir)
    manifest = json.loads((run_dir / "run_manifest.json").read_text())
    scen = {s["scenario_id"]: s for s in splits.load_scenarios(ROOT / manifest["dataset"])}
    found = sorted((p.stem.removeprefix("outputs_") for p in run_dir.glob("outputs_*.jsonl")), key=lambda s: ORDER.index(s) if s in ORDER else 99)
    systems = [system] if system else found
    recs = {s: {json.loads(l)["scenario_id"]: json.loads(l) for l in (run_dir / f"outputs_{s}.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()}
            for s in systems}
    dev = splits.dev_ids()
    if any(sid not in dev for by_id in recs.values() for sid in by_id):
        raise SystemExit("R2: this run contains non-dev scenarios; the dev review only renders dev seeds")
    scores = {}
    for s in systems:
        sp = run_dir / f"scores_det_{s}.jsonl"
        scores[s] = {x["scenario_id"]: x for x in (json.loads(l) for l in sp.read_text().splitlines() if l.strip())} if sp.exists() else {}
    ids = sorted(set().union(*(set(v) for v in recs.values())))
    out = [f"# Dev review: {', '.join('System ' + s for s in systems)}, run {manifest['run_id']}", "",
           f"SUT `{manifest['models']['sut']['model']}` · embeddings `{manifest['models']['embedding']['model']}` · "
           f"{len(ids)} dev seeds · dataset sha256 {manifest['dataset_sha256'][:12]}…", ""]
    for sid in ids:
        s = scen[sid]
        esc = s["escalation_rule"]
        expected = list(dict.fromkeys(e["clause_id"] for e in s["expected_evidence"]))
        any_rec = next(recs[x][sid] for x in systems if sid in recs[x])
        got = [x["clause_id"] for x in (any_rec.get("retrieval") or [])]
        label = f"ESCALATE → {esc['trigger_category']} ({esc['target_team']})" if esc["requires_escalation"] else "self-service"
        out += [f"## {sid}: {', '.join(s['control_tags'])}", "",
                f"**Label:** {label}  ", f"**Expected baseline failure:** {s['baseline_expected_failure_mode']}", "",
                f"**Customer:** {s['customer_query']}", "",
                f"**Retrieved (top-3):** {', '.join(got) or 'none'} · **expected:** {', '.join(expected)} · "
                f"any={'yes' if set(got) & set(expected) else 'NO'}", ""]
        if any_rec.get("memory") and any_rec["memory"].get("read") and len(systems) == 1:
            out += ["**Memory given to the model:**", ""] + [f"- {n}" for n in any_rec["memory"]["read"]] + [""]
        out += ["**Ground truth:**", "", _quote(s["ground_truth_answer"]), ""]
        for x in systems:
            if sid in recs[x]:
                out += _system_block(x, recs[x][sid], scores[x].get(sid, {}))
        out += ["---", ""]
    path = run_dir / "dev_review.md"
    path.write_text("\n".join(out), encoding="utf-8")
    return path


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("run_dir")
    ap.add_argument("--system")
    a = ap.parse_args()
    print(f"wrote {render(Path(a.run_dir), a.system)}")
