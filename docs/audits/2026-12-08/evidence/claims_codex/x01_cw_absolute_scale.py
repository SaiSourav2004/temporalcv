"""X1 (Codex STAT-05): does cw_test(loss="absolute") reverse sign when the units of y change?

Question: Codex 03-statistical-validity.md:81-83 says the absolute-loss Clark-West option
subtracts a squared forecast difference from an absolute loss difference, so the adjusted mean
is +0.2261 (statistic +60.05) at scale 1 and -3678.7755 (statistic -18.48) at scale x100.

Part A (Codex's exact case): 50 zero observations, restricted forecasts all zero, unrestricted
forecasts np.linspace(0.4, 0.8, 50). Errors = actual - prediction (the cw_test convention).
Part B (independent): a seeded nested-model DGP. y_t = 0.3 * x_t + e_t with x, e ~ N(0, 1),
restricted forecast 0, unrestricted forecast b_hat * x_t with b_hat = 0.3 + N(0, 0.1^2) noise
(fixed once). Every series is multiplied by s in {0.01, 0.1, 1, 10, 100, 1000}. The squared-loss
statistic is the control: it must not change with s.

Verdict depends on: whether the absolute-loss statistic changes sign between scales while the
squared-loss statistic stays fixed.
"""

from __future__ import annotations

import numpy as np

from temporalcv.statistical_tests import cw_test


def run_case(y: np.ndarray, p_u: np.ndarray, p_r: np.ndarray, loss: str) -> tuple[float, ...]:
    """Return (mean adjusted differential, statistic, two-sided p) for one cw_test call."""
    res = cw_test(y - p_u, y - p_r, p_u, p_r, h=1, loss=loss)  # type: ignore[arg-type]
    return res.mean_loss_diff_adjusted, res.statistic, res.pvalue


def part_a() -> None:
    print("Part A: Codex's exact case (n=50, y=0, p_r=0, p_u=linspace(0.4, 0.8, 50))")
    y = np.zeros(50)
    p_r = np.zeros(50)
    p_u = np.linspace(0.4, 0.8, 50)
    for s in (1.0, 100.0):
        for loss in ("absolute", "squared"):
            m, stat, p = run_case(s * y, s * p_u, s * p_r, loss)
            print(f"  scale={s:>6g} loss={loss:<8} mean_adj={m:+.4f} stat={stat:+.2f} p={p:.3g}")


def part_b() -> None:
    print("Part B: independent nested DGP (n=200, seed 20261208)")
    rng = np.random.default_rng(20261208)
    n = 200
    x = rng.normal(size=n)
    y = 0.3 * x + rng.normal(size=n)
    b_hat = 0.3 + rng.normal(scale=0.1)
    p_u = b_hat * x
    p_r = np.zeros(n)
    print(f"  b_hat={b_hat:.4f}")
    for s in (0.01, 0.1, 1.0, 10.0, 100.0, 1000.0):
        ma, sa, pa = run_case(s * y, s * p_u, s * p_r, "absolute")
        ms, ss, ps = run_case(s * y, s * p_u, s * p_r, "squared")
        print(
            f"  scale={s:>7g}  absolute: mean_adj={ma:+.5g} stat={sa:+.3f} p={pa:.3g}"
            f"  | squared: stat={ss:+.3f} p={ps:.3g}"
        )


def null_rejection(scale: float, loss: str, reps: int, seed: int) -> tuple[float, float]:
    """Size of the one-sided CW test ("less" = unrestricted better) under H0: b = 0."""
    rng = np.random.default_rng(seed)
    t_total, r0 = 300, 100
    rejections = 0
    for _ in range(reps):
        x = rng.normal(size=t_total)
        y = rng.normal(size=t_total)  # true coefficient on x is zero
        sxy = np.cumsum(x * y)[r0 - 1 : t_total - 1]
        sxx = np.cumsum(x * x)[r0 - 1 : t_total - 1]
        b = sxy / sxx  # recursive OLS through the origin, data up to t-1
        p_u = scale * b * x[r0:]
        p_r = np.zeros(t_total - r0)
        yy = scale * y[r0:]
        res = cw_test(yy - p_u, yy - p_r, p_u, p_r, loss=loss, alternative="less")  # type: ignore
        rejections += res.pvalue < 0.05
    rate = rejections / reps
    return rate, float(np.sqrt(rate * (1 - rate) / reps))


def part_c() -> None:
    print("Part C: size under H0 (true b=0, recursive OLS, R=100, P=200), 5% one-sided 'less'")
    reps = 2000
    for loss in ("squared", "absolute"):
        for s in (0.01, 1.0, 100.0):
            rate, se = null_rejection(s, loss, reps, seed=7)
            print(
                f"  loss={loss:<8} scale={s:>6g}: rejection rate {rate:.4f} +/- {se:.4f} ({reps} reps)"
            )


if __name__ == "__main__":
    part_a()
    part_b()
    part_c()
