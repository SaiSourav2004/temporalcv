"""E2: size and coverage of temporalcv's wild cluster bootstrap with few clusters.

Question
--------
`temporalcv.inference.wild_cluster_bootstrap` (commit 55b87d9) takes one statistic per
cluster (fold) and returns a p-value for H0: mean = 0, a 95% CI and an SE. Its Webb weights
are +-0.5, +-1, +-1.5 (wild_bootstrap.py:145), its CI and SE come from the uncentred draws
mean(w * d) (:304-311), and its p-value compares |draw - mean(draws)| with |d-bar| (:319-320).
How do the current p-value and CI, and the fixes proposed by audits C, X and G, behave
with G in {5, 8, 12, 20, 50} clusters?

Data-generating processes (the fold statistic d_g is the mean of cluster g's observations)
--------------------------------------------------------------------------------------
DGP1 "equal": n_g = 50 in every cluster; y_gi = mu + u_g + e_gi, u_g ~ N(0, 0.2),
    e_gi ~ N(0, 0.8), so the intra-cluster correlation is 0.2. d_g is drawn directly as
    mu + u_g + N(0, 0.8 / 50), which is exactly the distribution of the cluster mean.
DGP2 "unequal, heterogeneous, skewed": for g = 0..G-1 and f = g / (G - 1),
    n_g = round(5 * 40**f) (5 to 200 observations), sigma_u = 1.0 - 0.8 f,
    sigma_e = 2.0 - 1.5 f, u_g = sigma_u * (chi2_1 - 1) / sqrt(2) (skewness 2.83),
    e_gi = sigma_e * (exp(z) - exp(1/2)) / sd (centred lognormal, skewness 6.18).
    E[d_g] = mu for every g; Var(d_g) varies by a factor of about 44 across clusters.
mu is 0 for the size study and mu = c * sigma_d, c in {0, 0.5, 1}, for coverage, where
sigma_d = sqrt(mean_g Var(d_g)).

Procedures (B = 999 draws each; "sqrt-Webb" = +-sqrt(1/2), +-1, +-sqrt(3/2), Webb 2014 eq. 4)
-----------------------------------------------------------------------------------------
p-values: current library call (weight_type="auto"); the same statistic with Rademacher,
with the library's +-0.5/1/1.5 points and with sqrt-Webb points; the restricted wild
bootstrap-t of Cameron, Gelbach & Miller (2008) (t* = mean(w d) / (sd(w d) / sqrt(G)),
symmetric and equal-tail p-values) with Rademacher and sqrt-Webb weights; Student t.
CIs: current library CI; centred percentile d-bar + pct(mean(w (d - d-bar))) (C's option a,
and G04:145 "centre the CI" with sqrt weights); Student t over cluster means (X, C's
option b); unrestricted wild bootstrap-t (studentized companion to G's wild-t p-value).
Coverage of the CI obtained by inverting the restricted wild-t equals 1 - its size, because
testing mu = mu_true on d is testing 0 on d - mu_true.

What the verdict depends on: whether size stays near 5% and coverage near 95% at small G.

Run: cd <staging> && $PY -I e2_wild_cluster.py > e2_wild_cluster.out 2>&1
"""

from __future__ import annotations

import itertools
import os
import time
import warnings
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from scipy import stats

from temporalcv.inference.wild_bootstrap import (
    _rademacher_weights,
    _webb_weights,
    wild_cluster_bootstrap,
)

SEED = 20261208
B = 999
ALPHA = 0.05
REPS = 10_000
CHUNK = 500
G_GRID = (5, 8, 12, 20, 50)
MU_MULTS = (0.0, 0.5, 1.0)
WEBB_SQRT = np.array([-np.sqrt(1.5), -1.0, -np.sqrt(0.5), np.sqrt(0.5), 1.0, np.sqrt(1.5)])
WEBB_LIB = np.array([-1.5, -1.0, -0.5, 0.5, 1.0, 1.5])
LOGN_MEAN = np.exp(0.5)
LOGN_SD = np.sqrt((np.e - 1.0) * np.e)
WORKERS = 48


def dgp2_design(n_clusters: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return cluster sizes, cluster-effect scales and error scales for DGP2.

    Example: ``sizes, su, se = dgp2_design(5)`` gives sizes [5, 13, 32, 80, 200].
    """
    f = np.arange(n_clusters) / (n_clusters - 1)
    sizes = np.round(5 * 40.0**f).astype(int)
    return sizes, 1.0 - 0.8 * f, 2.0 - 1.5 * f


def fold_variances(dgp: str, n_clusters: int) -> np.ndarray:
    """Return Var(d_g) for each cluster (analytic).

    Example: ``fold_variances("equal", 5)`` is five copies of 0.216.
    """
    if dgp == "equal":
        return np.full(n_clusters, 0.2 + 0.8 / 50)
    sizes, s_u, s_e = dgp2_design(n_clusters)
    return s_u**2 + s_e**2 / sizes


def draw_errors(dgp: str, n_clusters: int, rng: np.random.Generator) -> np.ndarray:
    """Draw the mean-zero part d_g - mu of every fold statistic.

    Example: ``draw_errors("equal", 5, np.random.default_rng(0))`` has shape (5,).
    """
    if dgp == "equal":
        return rng.normal(0, np.sqrt(0.2), n_clusters) + rng.normal(
            0, np.sqrt(0.8 / 50), n_clusters
        )
    sizes, s_u, s_e = dgp2_design(n_clusters)
    u = s_u * (rng.chisquare(1, n_clusters) - 1.0) / np.sqrt(2.0)
    e = (np.exp(rng.standard_normal(sizes.sum())) - LOGN_MEAN) / LOGN_SD
    starts = np.concatenate(([0], np.cumsum(sizes)[:-1]))
    return u + s_e * np.add.reduceat(e, starts) / sizes


def current_stat(d: np.ndarray, w: np.ndarray) -> tuple[float, float, float, float]:
    """Library formula on a given weight matrix: (se, ci_lower, ci_upper, p_value).

    Mirrors wild_bootstrap.py:304-324. Example: ``current_stat(d, w)`` with w of shape (B, G).
    """
    draws = (w * d).mean(axis=1)
    lo, hi = np.percentile(draws, [100 * ALPHA / 2, 100 * (1 - ALPHA / 2)])
    centred = draws - draws.mean()
    p = float(np.mean(np.abs(centred) >= np.abs(d.mean())))
    if np.abs(d.mean()) < 1e-15:
        p = 1.0
    return float(np.std(draws, ddof=1)), float(lo), float(hi), p


def studentize(x: np.ndarray) -> np.ndarray:
    """Row-wise t statistic mean / (sd / sqrt(G)); raises if a row has zero spread.

    Example: ``studentize(np.array([[1.0, 2.0, 3.0]]))`` is [3.4641].
    """
    sd = x.std(axis=1, ddof=1)
    if np.any(sd <= 0):
        raise ValueError(f"{int(np.sum(sd <= 0))} bootstrap rows have zero spread")
    return x.mean(axis=1) / (sd / np.sqrt(x.shape[1]))


def wcr_t_pvalues(d: np.ndarray, w: np.ndarray) -> tuple[float, float]:
    """Restricted (H0-imposed) wild bootstrap-t p-values: (symmetric, equal-tail).

    Under H0: mu = 0 the restricted residuals are d itself, so d*_g = w_g d_g (CGM 2008).
    Example: ``wcr_t_pvalues(d, w)`` returns two floats in [0, 1].
    """
    t_obs = studentize(d[None, :])[0]
    t_star = studentize(w * d)
    p_sym = float(np.mean(np.abs(t_star) >= np.abs(t_obs)))
    p_et = 2 * min(float(np.mean(t_star <= t_obs)), float(np.mean(t_star > t_obs)))
    return p_sym, min(p_et, 1.0)


def centred_percentile(d: np.ndarray, w: np.ndarray) -> tuple[float, float, float]:
    """Centred wild percentile CI d-bar + pct(mean(w (d - d-bar))) and its SE.

    Example: ``centred_percentile(d, w)`` returns (lower, upper, se).
    """
    draws = (w * (d - d.mean())).mean(axis=1)
    lo, hi = np.percentile(draws, [100 * ALPHA / 2, 100 * (1 - ALPHA / 2)])
    return d.mean() + lo, d.mean() + hi, float(draws.std(ddof=1))


def wild_t_interval(d: np.ndarray, w: np.ndarray) -> tuple[float, float]:
    """Unrestricted wild bootstrap-t CI: d-bar - q*(t*) * s / sqrt(G).

    Example: ``wild_t_interval(d, w)`` returns (lower, upper).
    """
    t_star = studentize(w * (d - d.mean()))
    q_lo, q_hi = np.percentile(t_star, [100 * ALPHA / 2, 100 * (1 - ALPHA / 2)])
    se = d.std(ddof=1) / np.sqrt(d.size)
    return d.mean() - q_hi * se, d.mean() - q_lo * se


def student_interval(d: np.ndarray) -> tuple[float, float]:
    """One-sample Student t CI over the cluster statistics.

    Example: ``student_interval(np.array([0., 1., 2.]))`` is about (-1.48, 3.48).
    """
    half = stats.t.ppf(1 - ALPHA / 2, d.size - 1) * d.std(ddof=1) / np.sqrt(d.size)
    return d.mean() - half, d.mean() + half


def library_call(d: np.ndarray, seed: int, weight_type: str = "auto") -> tuple:
    """Call temporalcv's wild_cluster_bootstrap, silencing its G < 6 warning.

    Example: ``library_call(d, 1)`` returns (se, ci_lower, ci_upper, p_value).
    """
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", UserWarning)
        r = wild_cluster_bootstrap(d, n_bootstrap=B, weight_type=weight_type, random_state=seed)
    return r.se, r.ci_lower, r.ci_upper, r.p_value


def one_rep(dgp: str, n_clusters: int, rng: np.random.Generator) -> dict[str, float]:
    """Run every procedure on one simulated sample; return indicators and SE ratios.

    Example: ``one_rep("equal", 5, np.random.default_rng(0))["rej_t"]`` is 0.0 or 1.0.
    """
    eps = draw_errors(dgp, n_clusters, rng)
    sigma_d = np.sqrt(fold_variances(dgp, n_clusters).mean())
    sd_mean = np.sqrt(fold_variances(dgp, n_clusters).sum()) / n_clusters
    w_rad = 2.0 * rng.integers(0, 2, (B, n_clusters)) - 1.0
    idx = rng.integers(0, 6, (B, n_clusters))
    w_webb, w_wrong = WEBB_SQRT[idx], WEBB_LIB[idx]
    w_auto = w_webb if n_clusters < 13 else w_rad
    lib_seed = int(rng.integers(2**31))
    lib = {c: library_call(eps + c * sigma_d, lib_seed) for c in MU_MULTS}
    out: dict[str, float] = {}
    out["rej_lib_auto"] = lib[0.0][3] <= ALPHA
    for name, w in (("rad", w_rad), ("wrong", w_wrong), ("webb", w_webb)):
        out[f"rej_cur_{name}"] = current_stat(eps, w)[3] <= ALPHA
    for name, w in (("rad", w_rad), ("webb", w_webb)):
        p_sym, p_et = wcr_t_pvalues(eps, w)
        out[f"rej_wcr_{name}_sym"], out[f"rej_wcr_{name}_et"] = p_sym <= ALPHA, p_et <= ALPHA
    out["rej_t"] = stats.ttest_1samp(eps, 0.0).pvalue <= ALPHA
    for c in MU_MULTS:
        mu = c * sigma_d
        d = eps + mu
        se_lib, lo, hi, _ = lib[c]
        out[f"cov_lib_{c}"] = lo <= mu <= hi
        out[f"seratio_lib_{c}"] = se_lib / sd_mean
        for name, w in (("auto", w_auto), ("rad", w_rad), ("webb", w_webb)):
            lo, hi, se_c = centred_percentile(d, w)
            out[f"cov_cpct_{name}_{c}"] = lo <= mu <= hi
            out[f"seratio_cpct_{name}_{c}"] = se_c / sd_mean
        lo, hi = student_interval(d)
        out[f"cov_student_{c}"] = lo <= mu <= hi
        for name, w in (("rad", w_rad), ("webb", w_webb)):
            lo, hi = wild_t_interval(d, w)
            out[f"cov_wildt_{name}_{c}"] = lo <= mu <= hi
    return {k: float(v) for k, v in out.items()}


def run_chunk(task: tuple[str, int, int, np.random.SeedSequence]) -> tuple:
    """Run CHUNK replications of one (dgp, G) cell; return the cell key and stacked rows.

    Example: ``run_chunk(("equal", 5, 0, np.random.SeedSequence(1)))``.
    """
    dgp, n_clusters, _chunk, seq = task
    rng = np.random.default_rng(seq)
    rows = [one_rep(dgp, n_clusters, rng) for _ in range(CHUNK)]
    keys = list(rows[0])
    return (dgp, n_clusters), keys, np.array([[r[k] for k in keys] for r in rows])


def parity_check() -> None:
    """Show that current_stat reproduces the library exactly on the library's own weights.

    Example: ``parity_check()`` prints the largest absolute difference.
    """
    worst = 0.0
    for n_clusters, seed in itertools.product((5, 8, 12, 20, 50), range(5)):
        d = draw_errors("unequal", n_clusters, np.random.default_rng(seed)) + 0.3
        rng = np.random.default_rng(seed)
        fn = _webb_weights if n_clusters < 13 else _rademacher_weights
        w = np.array([fn(n_clusters, rng) for _ in range(B)])
        mine = current_stat(d, w)
        lib = library_call(d, seed)
        worst = max(worst, float(np.max(np.abs(np.array(mine) - np.array(lib)))))
    print(f"parity: max |library - reimplementation| over 25 samples = {worst:.3e}")


def distinct_draws() -> None:
    """Count distinct Rademacher draws at G=5 and the smallest enumerated sign-flip p-value.

    Example: ``distinct_draws()`` prints 32 vectors and 16 distinct |t*| values.
    """
    d = draw_errors("equal", 5, np.random.default_rng(SEED))
    signs = np.array(list(itertools.product((-1.0, 1.0), repeat=5)))
    t_all = np.abs(studentize(signs * d))
    n_unique = np.unique(np.round(t_all, 12)).size
    rng = np.random.default_rng(SEED)
    w = 2.0 * rng.integers(0, 2, (B, 5)) - 1.0
    seen = np.unique(w, axis=0).shape[0]
    t_obs = abs(studentize(d[None, :])[0])
    rank_p = np.mean(t_all >= t_obs - 1e-12)
    print(f"G=5 Rademacher: 2^5 = {signs.shape[0]} weight vectors; {n_unique} distinct |t*|;")
    print(f"  a B=999 random draw contained {seen} of the 32 vectors (each about 31 times);")
    print(f"  enumerated symmetric p-value is a multiple of 1/16; this sample's is {rank_p:.4f};")
    print(f"  the smallest attainable is 2/32 = {2 / 32:.4f} > 0.05, so with full enumeration")
    print("  neither the sign-flip t test nor the current |mean(w d)| statistic can reject at 5%.")
    print(f"G=5 sqrt-Webb: 6^5 = {6**5} weight vectors.")
    print(
        "Weight variances: library Webb points "
        f"{np.mean(WEBB_LIB**2):.4f} (7/6), sqrt-Webb {np.mean(WEBB_SQRT**2):.4f}, "
        f"sqrt-Webb fourth moment {np.mean(WEBB_SQRT**4):.4f} (7/6)."
    )


def summarise(results: dict, keys: list[str]) -> None:
    """Print rate +- Monte Carlo SE for every procedure, one table per DGP.

    Example: ``summarise(results, keys)`` prints the tables.
    """
    for dgp in ("equal", "unequal"):
        print(f"\n=== DGP: {dgp}  ({REPS} reps per cell, B = {B}) ===")
        print("key".ljust(30) + "".join(f"G={g}".rjust(17) for g in G_GRID))
        for k in keys:
            line = k.ljust(30)
            for g in G_GRID:
                col = results[(dgp, g)][:, keys.index(k)]
                if k.startswith("seratio"):
                    line += f"{col.mean():9.3f}        "
                else:
                    m = col.mean()
                    line += f"{m:7.4f}+-{np.sqrt(m * (1 - m) / col.size):.4f}".rjust(17)
            print(line)


def main() -> None:
    """Run the parity check, the distinct-draw note and the Monte Carlo.

    Example: ``main()``.
    """
    t0 = time.time()
    parity_check()
    distinct_draws()
    cells = [(dgp, g) for dgp in ("equal", "unequal") for g in G_GRID]
    seqs = np.random.SeedSequence(SEED).spawn(len(cells) * (REPS // CHUNK))
    tasks = [
        (dgp, g, c, seqs[i * (REPS // CHUNK) + c])
        for i, (dgp, g) in enumerate(cells)
        for c in range(REPS // CHUNK)
    ]
    parts: dict = {}
    with ProcessPoolExecutor(max_workers=min(WORKERS, os.cpu_count() or 1)) as pool:
        for key, keys, arr in pool.map(run_chunk, tasks):
            parts.setdefault(key, []).append(arr)
    results = {k: np.vstack(v) for k, v in parts.items()}
    print(
        f"\nsigma_d: equal {np.sqrt(fold_variances('equal', 5).mean()):.4f}; unequal by G:",
        {g: round(float(np.sqrt(fold_variances("unequal", g).mean())), 4) for g in G_GRID},
    )
    summarise(results, keys)
    print(f"\nelapsed {time.time() - t0:.0f} s")


if __name__ == "__main__":
    main()
