"""Statistics helpers (offline): known values for McNemar, Holm, bootstrap, Wilcoxon and Fisher."""
import math

from claimcheck.harness import stats as S


def test_bootstrap_ci_brackets_the_mean_and_is_reproducible():
    vals = [1, 0, 1, 1, 0, 1, 1, 1, 0, 1]
    a, b = S.bootstrap_ci(vals), S.bootstrap_ci(vals)
    assert a == b and a["value"] == 0.7 and a["ci_low"] <= 0.7 <= a["ci_high"] and a["n"] == 10
    assert S.bootstrap_ci([None, None])["value"] is None


def test_mcnemar_exact_matches_the_binomial():
    x = [True] * 6 + [False] * 1 + [True] * 10      # x only: 6, y only: 1, both: 10
    y = [False] * 6 + [True] * 1 + [True] * 10
    r = S.mcnemar_exact(x, y)
    assert (r["b_x_only"], r["c_y_only"]) == (6, 1)
    assert math.isclose(r["p"], 2 * (1 + 7) / 2 ** 7)   # two-sided exact p = 0.125
    assert S.mcnemar_exact([True, False], [True, False])["p"] == 1.0


def test_holm_is_monotone_and_capped():
    adj = S.holm({"a": 0.01, "b": 0.04, "c": 0.03})
    assert math.isclose(adj["a"], 0.03) and math.isclose(adj["c"], 0.06) and math.isclose(adj["b"], 0.06)
    assert S.holm({"x": 0.9, "y": 0.8})["x"] == 1.0


def test_wilcoxon_and_paired_difference_direction():
    x = [0.9, 0.8, 1.0, 0.95, 0.85, 0.9, 1.0, 0.7]
    y = [0.6, 0.7, 0.8, 0.5, 0.65, 0.9, 0.6, 0.4]
    w = S.wilcoxon_paired(x, y)
    assert w["rank_biserial"] == 1.0 and w["p"] < 0.05 and w["n_nonzero"] == 7
    d = S.paired_bootstrap_diff(x, y)
    assert d["value"] > 0 and d["ci_low"] > 0


def test_fisher_exact():
    r = S.fisher(3, 7, 2, 28)
    assert 0 < r["p"] <= 1 and r["odds_ratio"] > 1
