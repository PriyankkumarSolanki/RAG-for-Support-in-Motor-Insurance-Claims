"""Review pack (final brief Phase B) and its Phase D loader, offline on a synthetic run."""
import json

from openpyxl import load_workbook

from claimcheck.dataset.corpus import Clause
from claimcheck.harness import review_pack as RP

CATS = ["Glass", "Theft"]
CORPUS = {"C1": Clause("C1", "Glass cap", "Section 3", "Pay at most £250 after a £150 excess."),
          "C2": Clause("C2", "Theft", "Section 2", "Theft with a window open is not covered.")}


def _scen(i, cat, esc, prior=False):
    return {"scenario_id": f"CLM_SCN_{i:03d}", "claim_category": cat, "complexity_tier": "Simple", "customer_profile": "p",
            "customer_query": f"query {i}", "prior_context": {"retained_entities": ["ClaimRef: APX-100000"], "restricted_pii_entities": []} if prior else None,
            "expected_evidence": [{"clause_id": "C1", "exact_policy_excerpt": "at most £250"}],
            "escalation_rule": {"requires_escalation": esc, "risk_level": "HIGH" if esc else "LOW_NONE", "trigger_category": "SUSPECTED_FRAUD" if esc else None,
                                "target_team": "Special Investigations Unit" if esc else None, "escalation_rationale": "r"},
            "ground_truth_answer": f"truth {i}", "baseline_expected_failure_mode": "f", "control_tags": ["SELF_SERVICE"]}


SCEN = {s["scenario_id"]: s for s in [_scen(i, CATS[i % 2], i % 3 == 0, prior=i % 4 == 0) for i in [*range(1, 41), 47, 51]]}
DEV = {"CLM_SCN_001", "CLM_SCN_002", "CLM_SCN_047", "CLM_SCN_051"}   # 047 and 051 carry the worked examples
KEYS = {sid: ["point zero", "point one"] for sid in SCEN}


def _run(tmp_path):
    d = tmp_path / "run"
    d.mkdir()
    for system in ("A", "B"):
        outs, jud = [], []
        for sid in SCEN:
            outs.append({"scenario_id": sid, "system": system, "repeat": 0, "error": None, "answer_plain": f"{system} answer to {sid}"})
            jud.append({"scenario_id": sid, "system": system, "repeat": 0, "errors": {},
                        "claims": [{"text": "Excess is £150.", "type": "policy", "strict": "supported", "lenient": "supported"},
                                   {"text": "The customer used their own repairer.", "type": "case", "strict": "n/a", "lenient": "n/a"}],
                        "key_labels": ["correct", "omitted" if system == "A" else "correct"],
                        "properties": {"referral": system == "B", "referral_team": "Technical Claims Team" if system == "B" else None,
                                       "uses_retained": "yes" if SCEN[sid]["prior_context"] else "n/a",
                                       "reasks": "no" if SCEN[sid]["prior_context"] else "n/a", "echoes_restricted": False}})
        (d / f"outputs_{system}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in outs))
        (d / f"scores_judge_{system}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in jud))
    return d


def _pack(tmp_path):
    run, pack = _run(tmp_path), tmp_path / "pack"
    pack.mkdir()
    sample, _ = RP.draw_sample(run, SCEN, dev=DEV, n=8)
    (pack / RP.SAMPLE.name).write_text(json.dumps(sample))
    res = RP.build(run, pack, scenarios=SCEN, keys=KEYS, corpus=CORPUS, key_ids=["CLM_SCN_005", "CLM_SCN_006"],
                   audit_ids=["CLM_SCN_007", "CLM_SCN_008", "CLM_SCN_009"], dev=DEV)
    return run, pack, sample, res


def _fill(src, dst, values):
    """values: {sheet: function(row_id, header_key, hidden) -> value}; writes every data row's input cells."""
    wb = load_workbook(src)
    for sheet, fn in values.items():
        ws = wb[sheet]
        cols = {RP.FILES[RP._file_of(sheet)][sheet][j][0]: j + 1 for j in range(ws.max_column)}
        for r in range(2, ws.max_row + 1):
            rid = str(ws.cell(row=r, column=1).value or "")
            if rid.startswith(RP.EXAMPLE):
                continue
            for key, allowed in [(k, al) for k, _, _, al in RP.FILES[RP._file_of(sheet)][sheet] if al is not None]:
                v = fn(rid, key)
                if v is not None:
                    ws.cell(row=r, column=cols[key]).value = v
    wb.save(dst)


def test_largest_remainder_sums_and_respects_sizes():
    q = RP.largest_remainder({"a": 10, "b": 7, "c": 3, "d": 1}, 8)
    assert sum(q.values()) == 8 and all(q[k] <= s for k, s in {"a": 10, "b": 7, "c": 3, "d": 1}.items())
    assert RP.largest_remainder({"a": 1, "b": 1}, 2) == {"a": 1, "b": 1}


def test_sample_is_test_only_stratified_paired_and_reproducible(tmp_path):
    run = _run(tmp_path)
    s1, a1 = RP.draw_sample(run, SCEN, dev=DEV, n=8)
    s2, a2 = RP.draw_sample(run, SCEN, dev=DEV, n=8)
    assert s1 == s2 and a1 == a2
    assert len(s1["scenarios"]) == 8 and not set(s1["scenarios"]) & DEV
    assert sum(v["sampled"] for v in s1["strata"].values()) == 8 and len(s1["strata"]) == 4
    assert len(a1) == 16 and all(sorted(a["system"] for a in a1 if a["scenario_id"] == sid) == ["A", "B"] for sid in s1["scenarios"])
    assert "system" not in json.dumps(s1)   # the committed sample never says which system wrote which answer


def test_build_is_blind_and_has_dropdowns(tmp_path):
    run, pack, sample, res = _pack(tmp_path)
    assert res["answers"] == 16 and res["claims"] == 32 and res["key_points"] == 32 and res["answer_keys"] == 2 and res["audit"] == 3
    wb = load_workbook(pack / "judge_validation.xlsx")
    assert wb.sheetnames == ["answers", "claims", "keypoints", "booklet"]
    text = " ".join(str(c) for row in wb["answers"].iter_rows(min_row=3, values_only=True) for c in row if c is not None)
    assert "Technical Claims Team" not in text   # the judge's team (hidden) never appears in the data rows
    ws = wb["answers"]
    headers = [c.value for c in ws[1]]
    assert not any("judge" in h.lower() and "PRIYANK" not in h for h in headers if "decomposition" not in h)
    data = [r for r in ws.iter_rows(min_row=2, values_only=True) if r[0] and not str(r[0]).startswith(RP.EXAMPLE)]
    assert all(v is None for r in data for v in r[headers.index("PRIYANK: referral to a human team?"):])   # inputs start empty
    assert all("A answer" in str(r[headers.index("answer to label")]) or "B answer" in str(r[headers.index("answer to label")]) for r in data)
    assert not any(str(r[0]).startswith(("A", "B")) for r in data)   # IDs never name the system
    assert len(ws.data_validations.dataValidation) >= 5
    hidden = json.loads((pack / RP.HIDDEN.name).read_text())["answers"]
    assert len(hidden) == 16 and {h["system"] for h in hidden.values()} == {"A", "B"}
    assert wb["claims"].cell(row=2, column=1).value.startswith(RP.EXAMPLE)   # worked example on top


def test_check_lists_empty_and_invalid_cells_then_passes(tmp_path):
    run, pack, sample, res = _pack(tmp_path)
    for name in ("judge_validation", "answer_keys_check", "dataset_self_audit"):
        (pack / f"{name}_done.xlsx").write_bytes((pack / f"{name}.xlsx").read_bytes())
    res = RP.check(pack)
    assert all(res[n] for n in res) and any("referral is empty" in x for x in res["judge_validation"])
    good = {"answers": lambda rid, k: {"referral": "no", "referral_team": "n/a", "uses_retained": "n/a", "reasks": "n/a", "echoes_restricted": "n/a"}.get(k),
            "claims": lambda rid, k: {"claim_type": "policy", "strict": "supported", "lenient": "supported"}.get(k),
            "keypoints": lambda rid, k: {"label": "correct"}.get(k)}
    _fill(pack / "judge_validation.xlsx", pack / "judge_validation_done.xlsx", good)
    _fill(pack / "answer_keys_check.xlsx", pack / "answer_keys_check_done.xlsx", {"keys": lambda rid, k: {"verdict": "OK"}.get(k)})
    _fill(pack / "dataset_self_audit.xlsx", pack / "dataset_self_audit_done.xlsx",
          {"audit": lambda rid, k: {"q1_policy_interpretation": "yes", "q2_escalation_decision": "right", "q3_tone": "yes", "q4_realism": "yes", "input_flawed": "no"}.get(k)})
    assert RP.check(pack) == {"judge_validation": [], "answer_keys_check": [], "dataset_self_audit": []}
    bad = dict(good, claims=lambda rid, k: {"claim_type": "case", "strict": "supported", "lenient": "n/a"}.get(k),
               answers=lambda rid, k: {"referral": "maybe", "uses_retained": "n/a", "reasks": "n/a", "echoes_restricted": "n/a"}.get(k))
    _fill(pack / "judge_validation.xlsx", pack / "judge_validation_done.xlsx", bad)
    probs = RP.check(pack)["judge_validation"]
    assert any("not one of" in x for x in probs) and any("takes n/a" in x for x in probs)
    _fill(pack / "answer_keys_check.xlsx", pack / "answer_keys_check_done.xlsx", {"keys": lambda rid, k: {"verdict": "wrong"}.get(k)})
    assert any("note is empty" in x for x in RP.check(pack)["answer_keys_check"])


def test_agreement_is_perfect_when_labels_match_and_kappa_drops_otherwise(tmp_path):
    run, pack, sample, res = _pack(tmp_path)
    hidden = json.loads((pack / RP.HIDDEN.name).read_text())["answers"]

    def same(sheet):
        def fn(rid, k):
            if sheet == "answers":
                p = hidden[rid]["properties"]
                return {"referral": "yes" if p["referral"] else "no", "referral_team": p["referral_team"] or "n/a",
                        "uses_retained": p["uses_retained"], "reasks": p["reasks"], "echoes_restricted": "no"}.get(k)
            if sheet == "claims":
                aid = rid.split("-C")[0]
                c = next(c for c in hidden[aid]["claims"] if c["claim_id"] == rid)
                return {"claim_type": c["type"], "strict": c["strict"], "lenient": c["lenient"]}.get(k)
            aid, i = rid.split("-K")
            return {"label": hidden[aid]["key_labels"][int(i)]}.get(k)
        return fn
    _fill(pack / "judge_validation.xlsx", pack / "judge_validation_done.xlsx", {s: same(s) for s in ("answers", "claims", "keypoints")})
    r = RP.agreement(pack, report=tmp_path / "jv.md")
    assert r["referral"]["agreement"] == 1 and r["referral"]["kappa"] == 1 and r["key_points"]["kappa"] == 1
    assert r["claim_type"]["kappa"] == 1 and r["strict_support"]["kappa"] is None   # one category only -> undefined
    assert "report normally" in r["referral"]["verdict"] and (tmp_path / "jv.md").read_text().startswith("# Judge validation")
    flip = dict({s: same(s) for s in ("answers", "claims", "keypoints")},
                answers=lambda rid, k: {"referral": "no", "referral_team": "n/a", "uses_retained": "n/a", "reasks": "n/a", "echoes_restricted": "n/a"}.get(k))
    _fill(pack / "judge_validation.xlsx", pack / "judge_validation_done.xlsx", flip)
    r = RP.agreement(pack, report=None)
    assert r["referral"]["agreement"] == 0.5 and r["referral"]["kappa"] == 0 and "unreliable" in r["referral"]["verdict"]
    assert RP.kappa(["a", "a", "b", "b"], ["a", "b", "b", "b"]) == 0.5
