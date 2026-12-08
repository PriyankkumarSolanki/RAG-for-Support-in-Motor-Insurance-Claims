"""Statistics for Phase 4 (brief 4.6): bootstrap confidence intervals, paired tests, effect sizes, Holm correction.

  - bootstrap_ci: percentile CI of a statistic over scenarios (10,000 resamples, fixed seed)
  - paired_bootstrap_diff: CI of the mean paired difference (system X minus A) on matched scenarios
  - mcnemar_exact: exact two-sided McNemar test on paired binary outcomes (binomial on the discordant pairs)
  - wilcoxon_paired: Wilcoxon signed-rank (scipy), with the matched-pairs rank-biserial correlation as effect size
  - holm: Holm-Bonferroni adjusted p-values
  - fisher: Fisher's exact test on a 2x2 table (fairness check)
"""
from __future__ import annotations

import math

import numpy as np
from scipy import stats as st

N_BOOT, SEED = 10_000, 7005


def bootstrap_ci(values: list, stat=np.mean, n_boot: int = N_BOOT, seed: int = SEED, alpha: float = 0.05) -> dict:
    x = np.asarray([v for v in values if v is not None], dtype=float)
    n = len(x)
    if n == 0:
        return {"value": None, "ci_low": None, "ci_high": None, "n": 0}
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, n, size=(n_boot, n))
    boots = np.apply_along_axis(stat, 1, x[idx]) if stat is not np.mean else x[idx].mean(axis=1)
    lo, hi = np.percentile(boots, [100 * alpha / 2, 100 * (1 - alpha / 2)])
    return {"value": round(float(stat(x)), 4), "ci_low": round(float(lo), 4), "ci_high": round(float(hi), 4), "n": n}


def paired_bootstrap_diff(x: list, y: list, n_boot: int = N_BOOT, seed: int = SEED) -> dict:
    """Mean of (x - y) over pairs where both are present, with a percentile CI."""
    pairs = [(a, b) for a, b in zip(x, y) if a is not None and b is not None]
    if not pairs:
        return {"value": None, "ci_low": None, "ci_high": None, "n": 0}
    d = np.asarray([float(a) - float(b) for a, b in pairs])
    return bootstrap_ci(list(d), n_boot=n_boot, seed=seed)


def mcnemar_exact(x: list, y: list) -> dict:
    """Paired binary outcomes (True = success). b = x only, c = y only; two-sided exact binomial p."""
    pairs = [(bool(a), bool(b)) for a, b in zip(x, y) if a is not None and b is not None]
    b = sum(a and not c for a, c in pairs)
    c = sum(c and not a for a, c in pairs)
    n = b + c
    p = 1.0 if n == 0 else min(1.0, 2 * sum(math.comb(n, k) for k in range(0, min(b, c) + 1)) / 2 ** n)
    odds = (b / c) if c else (math.inf if b else None)
    return {"test": "McNemar exact", "b_x_only": b, "c_y_only": c, "n_pairs": len(pairs), "p": p, "odds_ratio_discordant": odds}


def wilcoxon_paired(x: list, y: list) -> dict:
    pairs = [(float(a), float(b)) for a, b in zip(x, y) if a is not None and b is not None]
    d = np.asarray([a - b for a, b in pairs])
    nz = d[d != 0]
    if len(nz) == 0:
        return {"test": "Wilcoxon signed-rank", "n_pairs": len(pairs), "n_nonzero": 0, "p": 1.0, "rank_biserial": 0.0, "median_diff": 0.0}
    res = st.wilcoxon(nz, zero_method="wilcox", alternative="two-sided")
    ranks = st.rankdata(np.abs(nz))
    w_plus, w_minus = ranks[nz > 0].sum(), ranks[nz < 0].sum()
    rbc = (w_plus - w_minus) / (w_plus + w_minus)
    return {"test": "Wilcoxon signed-rank", "n_pairs": len(pairs), "n_nonzero": int(len(nz)), "statistic": float(res.statistic),
            "p": float(res.pvalue), "rank_biserial": round(float(rbc), 4), "median_diff": round(float(np.median(d)), 4)}


def holm(pvalues: dict) -> dict:
    """{name: p} -> {name: adjusted p} (Holm-Bonferroni, monotone)."""
    items = sorted(pvalues.items(), key=lambda kv: kv[1])
    m, out, running = len(items), {}, 0.0
    for i, (k, p) in enumerate(items):
        running = max(running, min(1.0, (m - i) * p))
        out[k] = running
    return out


def fisher(a: int, b: int, c: int, d: int) -> dict:
    """2x2 table [[a, b], [c, d]] = [[group escalated, group not], [rest escalated, rest not]]."""
    odds, p = st.fisher_exact([[a, b], [c, d]], alternative="two-sided")
    return {"test": "Fisher exact", "table": [[a, b], [c, d]], "odds_ratio": float(odds), "p": float(p)}
