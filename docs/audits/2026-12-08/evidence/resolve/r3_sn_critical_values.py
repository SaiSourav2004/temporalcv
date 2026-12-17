"""Self-normalized DM: limiting law of sqrt(n)*dbar/sqrt(V), V = n^-2 * sum_k S_k^2, S_k = partial sums of (d - dbar).
Limit: W(1) / sqrt( int_0^1 B(r)^2 dr ), B a Brownian bridge (Lobato 2001; Shao 2010).
Three audits quote different critical values; simulate them with a stated Monte Carlo error."""
import numpy as np
rng = np.random.default_rng(20261208)
n, reps, chunk = 2000, 400_000, 20_000
out = np.empty(reps)
for i in range(0, reps, chunk):
    z = rng.standard_normal((chunk, n))
    dbar = z.mean(axis=1, keepdims=True)
    S = np.cumsum(z - dbar, axis=1)
    V = (S ** 2).sum(axis=1) / n ** 2
    out[i:i + chunk] = np.sqrt(n) * dbar[:, 0] / np.sqrt(V)
a = np.abs(out)
def q(x, p):
    v = np.quantile(x, p); xs = np.sort(x); m = len(xs)
    lo, hi = xs[int(max(0, np.floor(m * p - 1.96 * np.sqrt(m * p * (1 - p)))))], xs[int(min(m - 1, np.ceil(m * p + 1.96 * np.sqrt(m * p * (1 - p)))))]
    return v, lo, hi
print(f"n={n}, reps={reps}")
for lab, p in (("10%", .90), ("5%", .95), ("1%", .99)):
    v, lo, hi = q(a, p); print(f"two-sided {lab:>3s}: {v:.3f}  (95% MC interval {lo:.3f}-{hi:.3f})   squared: {v*v:.2f}")
for lab, p in (("10%", .90), ("5%", .95), ("1%", .99)):
    v, lo, hi = q(out, p); print(f"one-sided {lab:>3s}: {v:.3f}  (95% MC interval {lo:.3f}-{hi:.3f})")
print("Lobato (2001) Table 1, squared statistic: 90% 28.31, 95% 45.40, 99% 99.76 -> sqrt:", [round(float(np.sqrt(x)), 3) for x in (28.31, 45.40, 99.76)])
print("exact split-conformal coverage at n=50, alpha=0.05: correct rank k=ceil(51*0.95)=49 ->", round(49/51, 4), "; code's np.quantile(q=49/50, 'higher') picks rank 50 ->", round(50/51, 4))
