"""Main-thread re-verification of the audit's code-level blockers at 55b87d9 (independent of agent probes)."""
import warnings
import numpy as np
from scipy import stats
warnings.simplefilter("ignore")
from temporalcv.statistical_tests import dm_test, pt_test, gw_test, spa_test
from temporalcv.inference.wild_bootstrap import wild_cluster_bootstrap
from temporalcv.metrics.quantile import compute_crps
from temporalcv.conformal import SplitConformalPredictor
from temporalcv import gates as G

rng = np.random.default_rng(20261208)

def rate(f, reps):
    return np.mean([f() for _ in range(reps)])

# 1. Self-normalized DM: size under H0 and power under a mean shift, n=100/400
for n in (100, 400):
    size = rate(lambda: dm_test(rng.normal(size=n), rng.normal(size=n), variance_method="self_normalized").pvalue < 0.05, 1000)
    power = rate(lambda: dm_test(rng.normal(size=n) * 1.3, rng.normal(size=n), variance_method="self_normalized").pvalue < 0.05, 400)
    hac_power = rate(lambda: dm_test(rng.normal(size=n) * 1.3, rng.normal(size=n)).pvalue < 0.05, 400)
    print(f"SN-DM n={n}: size={size:.3f} power(sd 1.3 vs 1)={power:.3f}  [HAC DM power={hac_power:.3f}]")

# 2. PT: independent signs => size; compare with the PT-1992 (subtracted variance) statistic
def pt_correct(a, p):
    n = len(a); py, px = np.mean(a > 0), np.mean(p > 0)
    ph = np.mean((a > 0) == (p > 0)); ps = py * px + (1 - py) * (1 - px)
    vp = ps * (1 - ps) / n
    vps = ((2*py-1)**2*px*(1-px) + (2*px-1)**2*py*(1-py)) / n + 4*py*px*(1-py)*(1-px) / n**2
    return 1 - stats.norm.cdf((ph - ps) / np.sqrt(vp - vps))
n = 200
size_lib = rate(lambda: pt_test(rng.normal(size=n), rng.normal(size=n)).pvalue < 0.05, 2000)
size_ok = rate(lambda: pt_correct(rng.normal(size=n), rng.normal(size=n)) < 0.05, 2000)
print(f"PT n=200 one-sided 5%: library size={size_lib:.3f}  PT-1992 size={size_ok:.3f}")

# 3. GW: unconditional difference only (model 2 always better by a constant)
def gw_once(n=300):
    e1 = rng.normal(size=n) * 1.5; e2 = rng.normal(size=n)
    return gw_test(e1, e2).pvalue < 0.05
print(f"GW n=300, sd 1.5 vs 1 (pure unconditional gap): rejection={rate(gw_once, 300):.3f}  "
      f"[DM same data: {rate(lambda: dm_test(rng.normal(size=300)*1.5, rng.normal(size=300)).pvalue < 0.05, 300):.3f}]")

# 4. SPA: one model much better than the benchmark => p should be ~0
n = 300
bench = rng.normal(size=n) ** 2 * 2.0
models = {"good": rng.normal(size=n) ** 2 * 0.5, "bad": rng.normal(size=n) ** 2 * 3.0}
r = spa_test(bench, models, n_bootstrap=500, random_state=1)
print(f"SPA clearly-better model: pvalue={r.pvalue:.3f} best={r.best_model} stat={r.statistic:.2f} "
      f"other p-values: { {k: round(getattr(r, k), 3) for k in dir(r) if k.startswith('pvalue_')} }")

# 5. CRPS: Gaussian forecast N(0,1), y=0 -> closed form 2*phi(0) - 1/sqrt(pi)
samples = rng.normal(size=(1, 100_000)); exact = 2 * stats.norm.pdf(0) - 1 / np.sqrt(np.pi)
got = compute_crps(np.array([0.0]), samples)
print(f"CRPS N(0,1) at y=0: library={got:.4f} exact={exact:.4f} sqrt(2*exact)={np.sqrt(2*exact):.4f}")
y = rng.normal(size=4000)
for s in (0.5, 1.0):
    print(f"  mean CRPS over y~N(0,1), forecast N(0,{s}^2) (2000 draws/obs): "
          f"{compute_crps(y, rng.normal(scale=s, size=(4000, 2000))):.4f}")

# 6. Wild cluster bootstrap on fold statistics centred at 10
r = wild_cluster_bootstrap(np.array([9.5, 10.2, 10.4, 9.8, 10.1, 9.9, 10.3, 9.7]), random_state=0)
print(f"Wild bootstrap, folds ~10: estimate={r.estimate if hasattr(r,'estimate') else 'n/a'} "
      f"CI=({r.ci_lower:.2f}, {r.ci_upper:.2f}) se={r.se:.2f} p={r.p_value:.3f}")
w = np.array([-1.5, -1, -0.5, 0.5, 1, 1.5]); print(f"  Webb weight variance={np.mean(w**2):.4f} (should be 1)")

# 7. Split conformal order statistic
for n, a in ((50, 0.05), (10, 0.05)):
    sc = SplitConformalPredictor(alpha=a); preds = np.zeros(n); acts = np.arange(1, n + 1, dtype=float)
    sc.calibrate(preds, acts)
    k = int(np.ceil((n + 1) * (1 - a)))
    print(f"Split conformal n={n} alpha={a}: k={k} quantile_={sc.quantile_} "
          f"(k-th order stat={'inf (k>n)' if k > n else acts[k-1]}); exchangeable coverage="
          f"{min(int(sc.quantile_), n)}/{n+1}={min(int(sc.quantile_), n)/(n+1):.4f}")

# 8. Gate aggregation: every gate SKIP
skip = [G.GateResult(name=f"g{i}", status=G.GateStatus.SKIP, message="skipped") for i in range(3)]
rep = G.run_gates(skip)
print(f"run_gates(all SKIP).status={rep.status!r}; type={type(rep.status).__name__}; "
      f"status == GateStatus.HALT for a HALT report: "
      f"{G.run_gates([G.GateResult(name='h', status=G.GateStatus.HALT, message='x')]).status == G.GateStatus.HALT}")
