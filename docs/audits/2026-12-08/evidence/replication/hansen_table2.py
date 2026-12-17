"""Hansen (2005) Table 2 as a replication target for spa_test and reality_check_test.

Question: with Hansen's own Monte Carlo design, does an independent implementation (arch 9.0.0
`SPA`) reproduce the published rejection frequencies, and how far is temporalcv 55b87d9?
DGP (Hansen 2005, JBES 23(4), Section 4, p. 372-373): L_{k,t} ~ iid N(lambda_k / sqrt(n),
sigma_k^2), k = 0..m, t = 1..n, with m = 100, n = 200, lambda_0 = 0, lambda_1 = Lambda_1,
lambda_k = (k-1)/(m-1) * Lambda_0 for k = 2..m, sigma_k^2 = exp(arctan(lambda_k)) / 2.
Stationary bootstrap with q = 1 (iid), as in the paper. B = 1,000 bootstrap draws per test (the
cached text of Section 4 does not state B). Losses are shifted by +20 so temporalcv's
loss="absolute" returns them unchanged (differences are invariant).
Cells: (Lambda_0, Lambda_1) = (0, 0), (2, 0), (0, -3). Published values: Table 2, p. 373.
Verdict depends on: rejection rates within ~2 Monte Carlo SE of the printed values.
"""

from __future__ import annotations

import os

os.environ["OMP_NUM_THREADS"] = "1"
os.environ["OPENBLAS_NUM_THREADS"] = "1"

from multiprocessing import Pool  # noqa: E402

import numpy as np  # noqa: E402
from arch.bootstrap import SPA  # noqa: E402

import temporalcv as t  # noqa: E402

M, N, B, REPS = 100, 200, 1000, 1000
CELLS = [(0.0, 0.0), (2.0, 0.0), (0.0, -3.0)]
# Hansen (2005) Table 2, alpha = .05 then .10: RCl RCc RCu SPAl SPAc SPAu
PUBLISHED = {
    (0.0, 0.0): ([.055, .053, .053, .062, .060, .060], [.108, .101, .101, .116, .110, .109]),
    (2.0, 0.0): ([.004, .002, .002, .018, .012, .012], [.013, .007, .006, .039, .026, .026]),
    (0.0, -3.0): ([.550, .471, .470, .848, .764, .761], [.727, .620, .618, .921, .845, .841]),
}
NAMES = ["RCl", "RCc", "RCu", "SPAl", "SPAc", "SPAu", "tcv_SPA_p", "tcv_SPA_pc", "tcv_SPA_pl",
         "tcv_RC_p"]


def one_rep(args: tuple[float, float, int]) -> list[float]:
    """Simulate one sample and return the ten p-values."""
    lam0, lam1, seed = args
    rng = np.random.default_rng(seed)
    lam = np.zeros(M + 1)
    lam[1] = lam1
    lam[2:] = np.arange(1, M) / (M - 1) * lam0
    sd = np.sqrt(np.exp(np.arctan(lam)) / 2)
    loss = lam / np.sqrt(N) + sd * rng.normal(size=(N, M + 1)) + 20.0
    bench, models = loss[:, 0], loss[:, 1:]
    out: list[float] = []
    for studentize in (False, True):
        s = SPA(bench, models, block_size=1, reps=B, studentize=studentize, seed=seed)
        s.compute()
        out += [float(s.pvalues[k]) for k in ("lower", "consistent", "upper")]
    md = {f"m{k}": models[:, k] for k in range(M)}
    r = t.spa_test(bench, md, loss="absolute", n_bootstrap=B, block_size=1, random_state=seed)
    out += [r.pvalue, r.pvalue_consistent, r.pvalue_lower]
    rc = t.reality_check_test(bench, md, loss="absolute", n_bootstrap=B, block_size=1,
                              random_state=seed)
    out.append(rc.pvalue)
    return out


def main() -> None:
    with Pool(120) as pool:
        for cell in CELLS:
            jobs = [(cell[0], cell[1], 1_000_000 * int(cell[0]) + 1000 * int(-cell[1]) + r)
                    for r in range(REPS)]
            p = np.array(pool.map(one_rep, jobs))
            print(f"Lambda0={cell[0]:g} Lambda1={cell[1]:g}  ({REPS} reps, B={B})")
            for a, pub in zip((0.05, 0.10), PUBLISHED[cell]):
                rej = (p < a).mean(axis=0)
                se = np.sqrt(rej * (1 - rej) / REPS)
                cells = "  ".join(f"{nm}={r:.3f}±{s:.3f}" for nm, r, s in zip(NAMES, rej, se))
                print(f"  alpha={a:.2f}  {cells}")
                print(f"  alpha={a:.2f}  published: " + "  ".join(
                    f"{nm}={v:.3f}" for nm, v in zip(NAMES[:6], pub)))


if __name__ == "__main__":
    main()
