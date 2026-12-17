"""Ljung-Box (residual gate) and AIC/BIC lag selection against statsmodels 0.15.0.

Question: does gate_residual_diagnostics' in-house Ljung-Box match statsmodels acorr_ljungbox,
and do select_lag_aic / select_lag_bic pick the order statsmodels ar_select_order picks?
DGP: AR(2) y_t = 0.5 y_{t-1} - 0.3 y_{t-2} + e_t (n = 300), and AR(1) phi = 0.2 residuals
(n = 200); default_rng(20261208). Deterministic given the seed.
Verdict depends on: equal statistics to ~1e-10, equal selected orders.
"""

from __future__ import annotations

import warnings

import numpy as np
from statsmodels.stats.diagnostic import acorr_ljungbox
from statsmodels.tsa.ar_model import ar_select_order

import temporalcv as t

RNG = np.random.default_rng(20261208)


def ar(coefs: list[float], n: int) -> np.ndarray:
    """Simulate a zero-mean AR(p) with 200 burn-in draws."""
    p, e = len(coefs), RNG.normal(size=n + 200)
    y = np.zeros(n + 200)
    for i in range(p, n + 200):
        y[i] = sum(c * y[i - k - 1] for k, c in enumerate(coefs)) + e[i]
    return y[200:]


def main() -> None:
    r = ar([0.2], 200)
    gate = t.gate_residual_diagnostics(r, max_lag=10)
    lb = gate.details["test_results"]["ljung_box"] if "test_results" in gate.details else gate.details
    sm = acorr_ljungbox(r, lags=[10])
    print(f"Ljung-Box lag 10: temporalcv details={lb}")
    print(f"                  statsmodels stat={float(sm['lb_stat'].iloc[0]):.10f} "
          f"p={float(sm['lb_pvalue'].iloc[0]):.10f}")
    y = ar([0.5, -0.3], 300)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        for ic, fn in (("aic", t.select_lag_aic), ("bic", t.select_lag_bic)):
            ours = fn(y, max_lag=10).optimal_lag
            ref = ar_select_order(y, maxlag=10, ic=ic, trend="c").ar_lags
            print(f"{ic.upper()} max_lag=10: temporalcv lag={ours}  statsmodels ar_select_order lags={ref}")


if __name__ == "__main__":
    main()
