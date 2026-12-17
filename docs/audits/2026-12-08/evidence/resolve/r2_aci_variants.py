"""Issue #55: compare the three candidate adaptive-conformal updates on the same paths.

V0  current temporalcv rule: q += gamma*(err - alpha), gamma in y-units (mirrors conformal.py:516-526; checked against the class).
V1  scaled quantile tracking (Angelopoulos, Candes & Tibshirani 2023, "Conformal PID control", P-term):
    q += eta_t*(err - alpha), eta_t = lr * max(score over trailing window).
V2  alpha-space ACI (Gibbs & Candes 2021): alpha_t += gamma*(alpha - err); q_t = empirical (1-alpha_t) quantile of a
    trailing score window; alpha_t<=0 -> widest finite interval (max score seen), alpha_t>=1 -> zero width.
DGP: scores |e_t|, e_t ~ N(0, sigma_t^2), sigma=1 for t<500 and 3 afterwards; 200 calibration scores at sigma=1.
Each path is evaluated at three unit scales (x0.01, x1, x100) with the SAME random numbers.
"""
import warnings
import numpy as np
warnings.simplefilter("ignore")
from temporalcv.conformal import AdaptiveConformalPredictor

ALPHA, T, BREAK, NCAL, REPS = 0.10, 1000, 500, 200, 300

def v0(cal, sc, gamma=0.1):
    n = len(cal); lvl = min(np.ceil((n + 1) * (1 - ALPHA)) / n, 1.0)
    q = float(np.quantile(cal, lvl, method="higher")); qs = np.empty(len(sc))
    for t, s in enumerate(sc):
        qs[t] = q; err = float(s > q); q = max(0.0, q + gamma * (err - ALPHA))
    return qs

def v1(cal, sc, lr=0.1, window=100):
    n = len(cal); lvl = min(np.ceil((n + 1) * (1 - ALPHA)) / n, 1.0)
    q = float(np.quantile(cal, lvl, method="higher")); hist = list(cal); qs = np.empty(len(sc))
    for t, s in enumerate(sc):
        qs[t] = q; err = float(s > q); eta = lr * max(hist[-window:]); q = max(0.0, q + eta * (err - ALPHA)); hist.append(s)
    return qs

def v2(cal, sc, gamma=0.005, window=200):
    a = ALPHA; hist = list(cal); qs = np.empty(len(sc)); n_inf = 0
    for t, s in enumerate(sc):
        w = np.asarray(hist[-window:])
        if a <= 0: q = float(max(hist)); n_inf += 1
        elif a >= 1: q = 0.0
        else:
            k = int(np.ceil((len(w) + 1) * (1 - a)))
            q = float(np.sort(w)[min(k, len(w)) - 1])
        qs[t] = q; err = float(s > q); a = a + gamma * (ALPHA - err); hist.append(s)
    return qs, n_inf

# mirror check for V0 against the real class
rng = np.random.default_rng(0); cal = np.abs(rng.normal(size=NCAL)); sc = np.abs(rng.normal(size=50))
acp = AdaptiveConformalPredictor(alpha=ALPHA, gamma=0.1).initialize(np.zeros(NCAL), cal)
for s in sc: acp.update(0.0, s)
assert np.allclose(acp.quantile_history[:-1], v0(cal, sc)), "V0 mirror differs from the class"
print("V0 mirror equals AdaptiveConformalPredictor on a test path: True")

def metrics(qs, sc):
    cov = sc <= qs
    post = cov[BREAK:BREAK + 100].mean(); late = cov[-200:].mean(); pre = cov[:BREAK].mean()
    roll = np.convolve(cov[BREAK:].astype(float), np.ones(50) / 50, mode="valid")
    rec = int(np.argmax(roll >= 0.85)) + 50 if (roll >= 0.85).any() else T - BREAK
    return pre, post, late, rec

names = ["V0 current (gamma=0.1, y-units)", "V1 scaled quantile tracking (lr=0.1)", "V2 alpha-space ACI (gamma=0.005)", "V2 alpha-space ACI (gamma=0.05)"]
res = {(nm, sc_): [] for nm in names for sc_ in (0.01, 1.0, 100.0)}
inv = {nm: 0.0 for nm in names}; ninf = {nm: 0 for nm in names}
for r in range(REPS):
    g = np.random.default_rng(1000 + r)
    cal0 = np.abs(g.normal(size=NCAL)); sig = np.where(np.arange(T) < BREAK, 1.0, 3.0); sc0 = np.abs(g.normal(size=T) * sig)
    base = {}
    for scale in (0.01, 1.0, 100.0):
        cal, sc = cal0 * scale, sc0 * scale
        outs = {names[0]: v0(cal, sc), names[1]: v1(cal, sc)}
        q2, i2 = v2(cal, sc, 0.005); q3, i3 = v2(cal, sc, 0.05); outs[names[2]] = q2; outs[names[3]] = q3
        if scale == 1.0: ninf[names[2]] += i2; ninf[names[3]] += i3
        for nm, qs in outs.items():
            res[(nm, scale)].append(metrics(qs, sc))
            if scale == 1.0: base[nm] = qs
            else: pass
        if scale != 1.0:
            for nm, qs in outs.items():
                if nm in base: inv[nm] = max(inv[nm], float(np.max(np.abs(qs / scale - base[nm]))))
print(f"\nalpha={ALPHA} (target coverage 0.90), {REPS} paths, break at t={BREAK} (sigma 1 -> 3)")
print(f"{'variant':40s} {'scale':>6s} {'cov pre':>8s} {'cov first100 post':>18s} {'cov last200':>12s} {'steps to recover':>17s}")
for nm in names:
    for scale in (0.01, 1.0, 100.0):
        m = np.mean(res[(nm, scale)], axis=0)
        print(f"{nm:40s} {scale:6g} {m[0]:8.3f} {m[1]:18.3f} {m[2]:12.3f} {m[3]:17.1f}")
print("\nmax |q(scale)/scale - q(1)| over scales 0.01 and 100 (0 = exactly unit-invariant); scale 100 evaluated after scale 1 only:")
for nm in names: print(f"  {nm:40s} {inv[nm]:.3e}")
print("steps with alpha_t <= 0 (widest-interval fallback), total over all paths at scale 1:", {k: v for k, v in ninf.items() if 'alpha-space' in k})
