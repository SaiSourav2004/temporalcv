"""Two HAC implementations: do statistical_tests.compute_hac_variance and hac.py agree at the same bandwidth?
This decides whether routing dm_test through hac.py (all three audits want one HAC) changes DM statistics."""
import warnings, inspect, numpy as np
warnings.simplefilter("ignore")
from temporalcv import statistical_tests as T, hac as H
print("compute_hac_variance:", inspect.signature(T.compute_hac_variance))
for name in ("long_run_variance", "long_run_covariance", "newey_west_se", "newey_west_covariance", "optimal_bandwidth"):
    if hasattr(H, name): print(f"hac.{name}:", inspect.signature(getattr(H, name)))
rng = np.random.default_rng(5)
for n in (30, 100, 500):
    e = rng.normal(size=n + 3); d = e[3:] + 0.6 * e[2:-1] + 0.3 * e[1:-2]
    for b in (0, 1, 3, 8):
        v_old = float(T.compute_hac_variance(d, bandwidth=b))
        dm = d - d.mean()
        # textbook Bartlett long-run variance of the mean's numerator, two divisor conventions
        g = lambda j, div: float(np.sum(dm[j:] * dm[:n - j]) / div(j))
        lrv_n = g(0, lambda j: n) + 2 * sum((1 - j / (b + 1)) * g(j, lambda j: n) for j in range(1, b + 1))
        lrv_nj = g(0, lambda j: n) + 2 * sum((1 - j / (b + 1)) * g(j, lambda j: n - j) for j in range(1, b + 1))
        try:
            r = H.long_run_covariance(d.reshape(-1, 1), bandwidth=b); v_new = float(np.asarray(getattr(r, "covariance", r)).ravel()[0])
        except Exception as ex:
            v_new = float("nan"); err = f"{type(ex).__name__}: {str(ex)[:60]}"
        print(f"n={n:4d} b={b}: compute_hac_variance={v_old:.6f} | Bartlett 1/n: lrv={lrv_n:.6f} lrv/n={lrv_n/n:.6f} | Bartlett 1/(n-j): lrv={lrv_nj:.6f} | hac.long_run_covariance={v_new:.6f}")
