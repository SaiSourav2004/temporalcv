"""Second batch: CRPS propriety (closed form), encompassing scale invariance, stratified-gate oracle."""
import warnings
import numpy as np
from scipy import stats, integrate
warnings.simplefilter("ignore")
from temporalcv.statistical_tests import forecast_encompassing_test
from temporalcv import gates as G

def crps_gauss(s, y):
    z = y / s
    return s * (z * (2 * stats.norm.cdf(z) - 1) + 2 * stats.norm.pdf(z) - 1 / np.sqrt(np.pi))

print("E_y~N(0,1) of score for forecast N(0,s^2):  s | true CRPS | library sqrt(2*CRPS)")
for s in (0.3, 0.5, 0.7, 0.85, 1.0, 1.2):
    true = integrate.quad(lambda y: crps_gauss(s, y) * stats.norm.pdf(y), -12, 12)[0]
    lib = integrate.quad(lambda y: np.sqrt(2 * crps_gauss(s, y)) * stats.norm.pdf(y), -12, 12)[0]
    print(f"  {s:4.2f} | {true:.4f} | {lib:.4f}")

rng = np.random.default_rng(7)
n = 400
y = np.cumsum(rng.normal(size=n)) * 0.1 + rng.normal(size=n)
fa = y + rng.normal(size=n) * 0.8
fb = y + rng.normal(size=n) * 1.0
for h in (1, 3):
    out = []
    for c in (1.0, 10.0, 1000.0):
        r = forecast_encompassing_test(c * y, c * fa, c * fb, h=h)
        out.append(f"scale {c:g}: lambda={r.lambda_coef if hasattr(r,'lambda_coef') else getattr(r,'coefficient',float('nan')):.4f} p={r.pvalue:.4g}")
    print(f"encompassing h={h}: " + " | ".join(out))

# Stratified gates with regimes="auto" and the oracle forecast (true conditional mean of an AR(1))
halts = 0; reps = 50
for seed in range(reps):
    r = np.random.default_rng(seed); phi = 0.5; n = 600
    x = np.zeros(n)
    for t in range(1, n):
        x[t] = phi * x[t - 1] + r.normal()
    actual, pred = x[1:], phi * x[:-1]
    rep = G.run_gates_stratified([], actual, pred, regimes="auto")
    halts += rep.status == "HALT"
print(f"run_gates_stratified(regimes='auto'), oracle AR(1) phi=0.5 forecast: HALT in {halts}/{reps} seeds")
