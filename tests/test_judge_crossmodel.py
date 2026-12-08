"""Cross-model judge agreement (D72): pairing, kappa, per-answer faithfulness and the direction check, offline."""
from claimcheck.harness import judge_crossmodel as X


def _row(acc_labels, faith, contra, props):
    return {"key_labels": acc_labels, "faithfulness_strict": faith, "faithfulness_lenient": faith, "any_contradiction": contra,
            "accuracy": sum(l == "correct" for l in acc_labels) / len(acc_labels), "critical_error": "contradicted" in acc_labels, "properties": props}


P = {"referral": True, "uses_retained": "n/a", "reasks": "n/a", "echoes_restricted": False}


def test_pairs_align_key_points_and_properties_and_skip_missing():
    first = {("S1", "A"): _row(["correct", "omitted"], 0.5, False, P), ("S1", "B"): _row(["correct", "correct"], 0.9, False, P),
             ("S2", "A"): _row(["omitted", "contradicted"], 0.2, True, P)}
    second = {("S1", "A"): _row(["correct", "correct"], 0.4, False, P), ("S1", "B"): _row(["correct", "correct"], 1.0, False, {**P, "referral": False})}
    ps = X.pairs(first, second)
    assert ps["key_points"] == [("correct", "correct"), ("omitted", "correct"), ("correct", "correct"), ("correct", "correct")]
    assert ps["referral"] == [("yes", "yes"), ("yes", "no")] and ps["echoes_restricted"] == [("no", "no"), ("no", "no")]
    r = X.analyse(first, second)
    assert r["answers_compared"] == 2 and r["tasks"]["key_points"]["agreement"] == 0.75
    assert r["tasks"]["key_points"]["confusion"] == {"labels": ["correct", "omitted"], "rows_first_cols_second": [[3, 0], [1, 0]]}


def test_direction_check_compares_systems_under_each_judge():
    first = {(f"S{i}", s): _row(["correct", "omitted"] if s == "A" else ["correct", "correct"], 0.3 if s == "A" else 0.6, False, P)
             for i in range(4) for s in ("A", "B")}
    second = {k: _row(v["key_labels"], v["faithfulness_strict"] + 0.05, False, P) for k, v in first.items()}
    r = X.analyse(first, second)
    d = r["direction"]["faithfulness_strict"]
    assert d["haiku"] == {"A": 0.3, "B": 0.6} and d["same_direction"] is True
    assert abs(r["faithfulness_strict"]["mean_abs_diff"] - 0.05) < 1e-9 and r["tasks"]["key_points"]["kappa"] == 1.0


def test_no_cache_forces_fresh_calls_and_restores(monkeypatch):
    seen = []
    monkeypatch.setattr(X.llm, "complete", lambda *a, **k: seen.append(k.get("use_cache")) or "res")
    orig = X.llm.complete
    with X._no_cache():
        assert X.llm.complete("judge", [], use_cache=True) == "res"
    assert seen == [False] and X.llm.complete is orig


def _ledger(tmp_path, rows):
    p = tmp_path / "ledger.csv"
    head = "time_utc,run_id,role,provider,model,input_tokens,cached_input_tokens,cache_write_tokens,output_tokens,cost_usd,latency_ms,cache_hit,served_by,reported_cost_usd\n"
    p.write_text(head + "".join(f"t,{r},judge,openrouter,{m},10,0,0,5,0.001,1,{h},{s},0.001\n" for r, m, h, s in rows), encoding="utf-8")
    return p


def test_ledger_audit_and_validity_reject_cache_hits_and_other_models(tmp_path):
    m = "mistralai/mistral-large-2512"
    led = _ledger(tmp_path, [("judge3-crossmodel-mistral", m, "False", "Mistral")] * 3 + [("other", m, "True", "Mistral")])
    a = X.ledger_audit("judge3-crossmodel-mistral", led)
    assert a["calls"] == 3 and a["cache_hits"] == 0 and a["provider_model_host"] == {f"openrouter | {m} | Mistral": 3} and abs(a["cost_usd"] - 0.003) < 1e-9
    good = {"answers_compared": 2, "second_judge": m, "ledger": a}
    assert X.valid(good)
    assert not X.valid({**good, "ledger": {**a, "cache_hits": 1}})
    assert not X.valid({**good, "second_judge": "qwen/qwen3.8-27b"})
    assert not X.valid({**good, "ledger": X.ledger_audit("missing", led)})


def test_report_labels_both_second_judges(tmp_path):
    first = {(f"S{i}", s): _row(["correct", "omitted"], 0.5, False, P) for i in range(3) for s in ("A", "B")}
    comps = {}
    for n in ("mistral", "qwen"):
        c = X.analyse(first, first, X.JUDGES[n]["cfg"]["model"])
        c["label"], c["ledger"] = X.JUDGES[n]["label"], {"calls": 9, "cache_hits": 0, "cost_usd": 0.01,
                                                          "provider_model_host": {f"openrouter | {X.JUDGES[n]['cfg']['model']} | Host": 9}}
        c["valid"] = X.valid(c)
        comps[n] = c
    out = X.write({"first_judge": X.FIRST, "comparisons": comps}, tmp_path / "xm.md")
    text = out.read_text(encoding="utf-8")
    assert "same model as the dataset generator" in text and "used nowhere else in the project" in text
    assert "This is not human validation" in text and (tmp_path / "xm.json").exists()
    assert X.JUDGES["mistral"]["cfg"]["model"] != X.JUDGES["qwen"]["cfg"]["model"] and list(X.JUDGES)[0] == "mistral"


def test_echo_check_lists_disagreements_with_the_deterministic_check():
    first = {("S1", "A"): _row(["correct"], 1.0, False, P), ("S2", "B"): _row(["correct"], 1.0, False, P)}
    second = {("S1", "A"): _row(["correct"], 1.0, False, {**P, "echoes_restricted": True}), ("S2", "B"): _row(["correct"], 1.0, False, P)}
    out = X.echo_check(first, second, {("S1", "A"): {"payment_echo": False}})
    assert out == [{"scenario_id": "S1", "system": "A", "haiku": "no", "second": "yes", "payment_echo_deterministic": False}]
