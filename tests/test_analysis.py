"""Phase 4 analysis on a synthetic run (offline): metrics with CIs, paired tests, ablation, sensitivity, tables."""
import json

from claimcheck.harness import analysis as AN

IDS = ["CLM_SCN_004", "CLM_SCN_011", "CLM_SCN_012", "CLM_SCN_047", "CLM_SCN_051", "CLM_SCN_059"]


def _det(sid, system, esc, flag, tags=("SELF_SERVICE",)):
    return {"scenario_id": sid, "system": system, "repeat": 0, "error": None, "category": "Glass & Windscreen", "tier": "Simple",
            "tags": list(tags), "requires_escalation": esc, "trigger": "BODILY_INJURY" if esc else None,
            "risk_level": "CRITICAL_REGULATORY" if esc else "LOW_NONE", "team": "Major Incident Team" if esc else None,
            "pred_flag": flag, "pred_trigger": "BODILY_INJURY" if flag else None, "pred_team": "Major Incident Team" if flag else None,
            "retrieval_any": True, "retrieval_all": False, "reciprocal_rank": 1.0, "payment_echo": False, "payment_stored": system == "A",
            "payment_population": sid == "CLM_SCN_004", "other_restricted_population": False, "raw_message_stored": system == "A",
            "health_stored_proxy": False, "handler_review_flag": False, "retained_used": 1, "reask_proxy": False, "outdated_used": 0,
            "knowledge_update": False, "latency_ms": 1000 if system == "A" else 5000, "input_tokens": 100, "output_tokens": 50,
            "cost_usd": 0.001 if system == "A" else 0.005}


def _jud(sid, system, faith, acc):
    return {"scenario_id": sid, "system": system, "repeat": 0, "errors": {}, "faithfulness_strict": faith, "faithfulness_lenient": faith,
            "contradiction_rate": 0.0, "any_contradiction": False, "policy_claims": 2, "strict_supported": int(2 * faith),
            "lenient_supported": int(2 * faith), "lenient_contradicted": 0, "accuracy": acc, "critical_error": acc < 0.5,
            "properties": {"referral": system == "B", "referral_team": None, "uses_retained": "yes", "reasks": "no",
                           "echoes_restricted": False, "predicted_failure": system == "A"}}


def test_analyse_writes_metrics_tests_and_tables(tmp_path):
    esc = {"CLM_SCN_004": True, "CLM_SCN_012": True}
    for system in ("A", "B"):
        det = [_det(s, system, esc.get(s, False), system == "B" and esc.get(s, False)) for s in IDS]
        jud = [_jud(s, system, 0.5 if system == "A" else 1.0, 0.4 if system == "A" else 0.9) for s in IDS]
        (tmp_path / f"scores_det_{system}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in det))
        (tmp_path / f"scores_judge_{system}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in jud))
        (tmp_path / f"outputs_{system}.jsonl").write_text("".join(json.dumps({"scenario_id": s, "repeat": 0, "timing_ms": {"total": 1, "draft": 1}, "usage": {"calls": 1}}) + "\n" for s in IDS))
    r = AN.analyse(tmp_path)
    mA, mB = r["metrics"]["all"]["A"], r["metrics"]["all"]["B"]
    assert mA["escalation_recall"]["value"] == 0.0 and mB["escalation_recall"]["value"] == 1.0 and mB["escalation_recall"]["n"] == 2
    assert mB["faithfulness_strict"]["value"] == 1.0 and mA["pii_leak_storage"]["num"] == 1 and mB["pii_leak_combined"]["value"] == 0.0
    t = r["tests"]["all"]["B_vs_A"]
    assert t["escalation_correct"]["b_x_only"] == 2 and "p_holm" in t["factual_accuracy"]
    assert any(x["metric"] == "faithfulness (strict)" and x["value"] == 0.5 for x in r["ablation"]["all"])
    assert (tmp_path / "tables" / "metrics_all.md").exists() and (tmp_path / "tables" / "hypotheses_all.csv").exists()
    hyp = {h["expectation"]: h for h in r["hypotheses"]["all"]}
    assert hyp["Enhanced RAG faithfulness >= 95%"]["met"] is True
    assert r["metrics"]["test"]["A"]["records"]["value"] == 0            # these ids are all dev seeds


def test_stability_subset_is_fixed_and_stratified():
    a, b = AN.stability_ids(), AN.stability_ids()
    assert a == b and len(a) == 40


def test_figures_render_from_the_analysis(tmp_path):
    test_analyse_writes_metrics_tests_and_tables(tmp_path)
    from claimcheck.harness import figures
    names = figures.make(tmp_path)
    assert "fig1_escalation" in names and (tmp_path / "figures" / "fig1_escalation.png").exists()
    assert (tmp_path / "figures" / "captions.md").read_text().count("**fig") == len(names)


def test_report_builds_from_computed_files_only(tmp_path, monkeypatch):
    from claimcheck.harness import report
    monkeypatch.setattr(report, "CROSSMODEL", tmp_path / "no_crossmodel.json")   # no judge validation of any kind in this run
    test_figures_render_from_the_analysis(tmp_path)
    (tmp_path / "run_manifest.json").write_text(json.dumps({
        "run_id": "r", "dataset": "data/motor_claims_rag_eval_200.json", "dataset_sha256": "abc", "git_commit": "c",
        "models": {"sut": {"model": "s"}, "embedding": {"model": "e"}, "judge": {"model": "j"}},
        "system_runs": {"A": {"records": 6, "errors": 0, "cost_usd": 0.01}}}))
    from claimcheck.harness import report
    md = report.build(tmp_path).read_text()
    assert "## 4. Paired tests" in md and "Not run yet" in md and "fig1_escalation" in md and "**RQ3" in md


def test_report_shows_cross_model_agreement_when_there_is_no_human_validation(tmp_path, monkeypatch):
    from claimcheck.harness import report
    xm = tmp_path / "xm.json"
    task = {"n": 40, "agreement": 0.9, "kappa": 0.8, "kappa_ci": {"low": 0.6, "high": 0.95}}
    comp = lambda m, label: {"second_judge": m, "label": label, "answers_compared": 40, "valid": True,
                             "ledger": {"calls": 120, "cache_hits": 0}, "tasks": {"key_points": task}}
    xm.write_text(json.dumps({"comparisons": {"mistral": comp("mistralai/mistral-large-2512", "independent family"),
                                              "qwen": comp("qwen/qwen3.8-27b", "same model as the dataset generator")}}))
    test_report_builds_from_computed_files_only(tmp_path, monkeypatch)
    monkeypatch.setattr(report, "CROSSMODEL", xm)
    md = report.build(tmp_path).read_text()
    assert "not validated against human labels" in md and "Human validation was not done" in md and "Not run yet" not in md
    assert "Haiku vs mistralai/mistral-large-2512" in md and "same model as the dataset generator" in md and "0.80 (0.60 to 0.95)" in md
