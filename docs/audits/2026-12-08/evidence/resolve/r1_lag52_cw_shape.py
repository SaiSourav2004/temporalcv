"""Disagreement checks: issue #52 constant series; CW with absolute loss under rescale; metric input shape."""
import warnings, inspect
import numpy as np
warnings.simplefilter("ignore")
import statsmodels
from temporalcv import lag_selection as L
print("statsmodels", statsmodels.__version__)
print("--- #52: constant series ---")
print("select_lag_bic sig:", inspect.signature(L.select_lag_bic))
for label, x in [("zeros(100)", np.zeros(100)), ("ones(100)", np.ones(100)), ("full(100, 5.0)", np.full(100, 5.0)),
                 ("full(100, 1e6)", np.full(100, 1e6)), ("const + 1e-12 noise", 5.0 + 1e-12 * np.random.default_rng(0).normal(size=100))]:
    for kw in ({}, {"max_lag": 3}):
        for fn in ("select_lag_bic", "select_lag_aic"):
            try:
                out = getattr(L, fn)(x, **kw)
                print(f"{label:22s} {fn}({kw}) -> {out}")
            except Exception as e:
                print(f"{label:22s} {fn}({kw}) raises {type(e).__name__}: {str(e)[:70]}")
try:
    r = L.auto_select_lag(np.full(100, 5.0)); print("auto_select_lag(const 5.0):", getattr(r, "optimal_lag", r), "| criteria:", {k: (round(v, 2) if np.isfinite(v) else v) for k, v in list(getattr(r, "criterion_values", {}).items())[:6]})
except Exception as e:
    print("auto_select_lag(const) raises", type(e).__name__, str(e)[:80])

print("--- CW with absolute loss under a x100 rescale ---")
from temporalcv import statistical_tests as T
print("cw_test sig:", inspect.signature(T.cw_test))
rng = np.random.default_rng(7); n = 300
y = rng.normal(size=n); f_small = np.zeros(n); f_big = 0.3 * y + rng.normal(scale=0.9, size=n)
for scale in (1.0, 100.0, 0.01):
    for loss in ("squared", "absolute"):
        try:
            e1 = scale * (y - f_small); e2 = scale * (y - f_big)
            r = T.cw_test(e1, e2, scale * f_small, scale * f_big, loss=loss)
            print(f"scale={scale:<6} loss={loss:8s} stat={r.statistic:9.4f} p={r.pvalue:.4f}")
        except Exception as e:
            print(f"scale={scale} loss={loss} raises {type(e).__name__}: {str(e)[:90]}")

print("--- metric input shape ---")
from temporalcv.metrics import core as C
for name in ("compute_mae", "compute_mse", "compute_rmse"):
    f = getattr(C, name, None)
    if f is None: continue
    try:
        print(name, "([[0],[2]], [0,2]) ->", f(np.array([[0.], [2.]]), np.array([0., 2.])), "| sig:", inspect.signature(f))
    except Exception as e:
        print(name, "raises", type(e).__name__, str(e)[:80])
