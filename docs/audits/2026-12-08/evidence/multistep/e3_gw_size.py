"""E3: size of the Giacomini-White conditional test at h = 1 and h = 4; the demeaning defect.

Question
    (a) Under the multi-step null E[d_{t+h} | F_t] = 0, how often do the current gw_test and a
        paper-faithful prototype reject at 5%? (b) At h = 1, what does the demeaning in gw_test
        cost in size and in power against an unconditional difference?

Prototype (Giacomini & White, April 2003 working paper, section 3.3, eq. (8))
    d_s = e1_s^2 - e2_s^2 indexed by target date s; the forecast origin is s - h.
    Test function h = [1, d_{s-h}] (known at the origin); Z_s = h * d_s, NOT demeaned.
    Wald n * Zbar' Omega^-1 Zbar, Omega = Gamma_0 + sum_{j=1}^{h-1} w_j (Gamma_j + Gamma_j'),
    Gamma_j = n^-1 sum Z_s Z_{s-j}' (uncentred, as in eq. (8)); chi2(q = 2) critical values.
    Weights: "rect" w_j = 1 (the paper requires w_{n,j} -> 1); if that Omega is not positive
    definite, fall back to Bartlett (count reported). "bart" w_j = 1 - j/h (Gemini's proposal).
    Ablations at h = 4: "noHAC" (Omega = Gamma_0) and "lag1+rect" (instrument d_{s-1}, rect HAC).
    "code03": the circulated CPAtest.m (header "Raffaella Giacomini, 2003", third-party GitHub
    copies in downloads/): instruments [1, d_{s-h}], NeweyWest(Z, h-1) = Bartlett weights
    1 - j/h on the column-DEMEANED Z, for h > 1; nR^2 at h = 1.
    At h = 1 every variant reduces to Corollary 2's nR^2 (no HAC terms).

Data-generating processes
    H0  e_i,s = sum_{j<h} theta_j eps_i,s-j, i = 1, 2 independent N(0,1); theta_j = 1 ("flat")
        or 0.8**j ("decay"). Then E[d_{s} | F_{s-h}] = 0 exactly. At h = 1 both are iid N(0,1).
    H1  (h = 1 only) iid errors with sd 0.85 for model 1 and 1.0 for model 2: an unconditional
        difference, which the conditional null also excludes.

gw_test is called with n_lags=1 and defaults; it has no h argument.
"""

from __future__ import annotations

import warnings
from multiprocessing import Pool

import numpy as np
from scipy import stats

from temporalcv.statistical_tests import gw_test

SEED = 20261209
REPS = 10_000
NS = (100, 250, 500)
VARIANTS = ("tcv", "tcv_chi2_1", "proto_rect", "proto_bart", "code03", "noHAC", "lag1_rect")


def ma_errors(rng: np.random.Generator, n: int, theta: np.ndarray, sd: float) -> np.ndarray:
    """MA(len(theta)-1) errors with N(0, sd^2) innovations."""
    return sd * np.convolve(rng.standard_normal(n + theta.size - 1), theta, mode="valid")


def gw_wald(
    d: np.ndarray, h: int, lag: int, weights: str, centred: bool = False
) -> tuple[float, bool]:
    """GW Wald p-value with instruments [1, d_{s-lag}], HAC truncated at h-1; fallback flag."""
    z = d[lag:, None] * np.column_stack([np.ones(d.size - lag), d[:-lag]])
    n = z.shape[0]
    zbar = z.mean(axis=0)
    zc = z - zbar if centred else z
    gammas = [zc[j:].T @ zc[: n - j] / n for j in range(h)]

    def omega(kind: str) -> np.ndarray:
        om = gammas[0].copy()
        for j in range(1, h):
            w = 0.0 if kind == "none" else (1.0 if kind == "rect" else 1 - j / h)
            om += w * (gammas[j] + gammas[j].T)
        return om

    om = omega(weights)
    fell_back = False
    if weights == "rect" and np.linalg.eigvalsh(om).min() <= 0:
        om, fell_back = omega("bart"), True
    stat = float(n * zbar @ np.linalg.solve(om, zbar))
    return float(stats.chi2.sf(stat, df=2)), fell_back


def pvalues(e1: np.ndarray, e2: np.ndarray, h: int) -> tuple[dict[str, float], bool]:
    """p-values of all variants for one replication."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        r = gw_test(e1, e2, n_lags=1)
    d = e1**2 - e2**2
    out = {"tcv": r.pvalue, "tcv_chi2_1": float(stats.chi2.sf(r.statistic, df=1))}
    out["proto_rect"], fb = gw_wald(d, h, h, "rect")
    out["proto_bart"], _ = gw_wald(d, h, h, "bart")
    out["code03"], _ = gw_wald(d, h, h, "bart", centred=h > 1)
    out["noHAC"], _ = gw_wald(d, h, h, "none")
    out["lag1_rect"], _ = gw_wald(d, h, 1, "rect")
    return out, fb


def run_cell(args: tuple[str, int, int, int]) -> tuple[str, int, int, dict[str, float], float]:
    """Rejection rates at 5% for one (design, n, h) cell."""
    design, n, h, seed = args
    rng = np.random.default_rng(seed)
    theta = 0.8 ** np.arange(h) if design == "H0_decay" else np.ones(h)
    sd1 = 0.85 if design == "H1_uncond" else 1.0
    rej = dict.fromkeys(VARIANTS, 0)
    nfb = 0
    for _ in range(REPS):
        p, fb = pvalues(ma_errors(rng, n, theta, sd1), ma_errors(rng, n, theta, 1.0), h)
        nfb += fb
        for v in VARIANTS:
            rej[v] += p[v] < 0.05
    return design, n, h, {v: rej[v] / REPS for v in VARIANTS}, nfb / REPS


def self_check() -> None:
    """At h = 1 with no demeaning, the Wald form equals Corollary 2's uncentred nR^2."""
    rng = np.random.default_rng(3)
    d = rng.standard_normal(200) ** 2 - rng.standard_normal(200) ** 2
    z = d[1:, None] * np.column_stack([np.ones(199), d[:-1]])
    beta = np.linalg.lstsq(z, np.ones(199), rcond=None)[0]
    nr2 = 199 * (1 - np.sum((1 - z @ beta) ** 2) / 199)
    p_wald, _ = gw_wald(d, 1, 1, "rect")
    print(
        f"self-check h=1: chi2 p from nR^2 = {stats.chi2.sf(nr2, 2):.12f}, "
        f"from Wald = {p_wald:.12f}"
    )


def main() -> None:
    self_check()
    cells = [("H0_flat", n, h) for h in (1, 4) for n in NS]
    cells += [("H0_decay", n, 4) for n in NS] + [("H1_uncond", n, 1) for n in NS]
    cells += [("H0_flat", 2000, 4), ("H0_decay", 2000, 4)]  # beyond the grid: the limit
    seeds = np.random.SeedSequence(SEED).generate_state(len(cells))
    with Pool(len(cells)) as pool:
        res = pool.map(run_cell, [(*c, int(s)) for c, s in zip(cells, seeds)])
    print(
        f"Rejection rate at 5%, {REPS:,} reps per cell; MC s.e. at p=0.05 is "
        f"{np.sqrt(0.0475 / REPS):.4f}, s.e. = sqrt(p(1-p)/{REPS})"
    )
    print(
        f"{'design':>9} {'h':>2} {'n':>4} "
        + " ".join(f"{v:>11}" for v in VARIANTS)
        + "  rect_fallback"
    )
    for design, n, h, rates, fb in res:
        print(
            f"{design:>9} {h:>2} {n:>4} "
            + " ".join(f"{rates[v]:>11.4f}" for v in VARIANTS)
            + f"  {fb:.4f}"
        )
    print(
        "\ntcv = gw_test(n_lags=1) as shipped (demeaned, chi2(2)); tcv_chi2_1 = same statistic "
        "against chi2(1).\nAt h = 1, proto_rect = proto_bart = code03 = noHAC = lag1_rect "
        "(no HAC terms, instrument lag 1)."
    )


if __name__ == "__main__":
    main()
