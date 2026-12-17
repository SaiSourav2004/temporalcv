"""E2b: why the current p-value statistic rejects at G = 5 with Rademacher weights.

Question
--------
In e2_wild_cluster.out the current statistic |draw - mean(draws)| >= |d-bar|
(wild_bootstrap.py:319-320) with Rademacher weights rejected 6.2% (DGP1) and 10.9% (DGP2)
at G = 5, although no sign-flip test on 5 clusters can reach p <= 0.05 by enumeration
(smallest enumerated p-value 2/32). Is the subtraction of mean(draws) the cause?

Data: DGP1 and DGP2 of e2_wild_cluster.py at G = 5, mu = 0. B = 999 Rademacher draws.

Measured (10,000 reps per DGP): rejection at 5% with the centring of :319, without it
(|draw| >= |d-bar|), and the share of samples whose enumerated p-value is the minimum 2/32
(the observed |d-bar| is the largest of the 16 distinct |mean(w d)| values).

Run: cd <staging> && $PY -I e2b_centring.py > e2b_centring.out 2>&1
"""

from __future__ import annotations

import itertools
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from e2_wild_cluster import draw_errors  # noqa: E402

SEED = 20261210
REPS = 10_000
B = 999
G = 5
SIGNS = np.array(list(itertools.product((-1.0, 1.0), repeat=G)))


def rates(dgp: str) -> tuple[float, float, float]:
    """Return (reject with centring, reject without centring, share at minimum p).

    Example: ``rates("equal")``.
    """
    rng = np.random.default_rng(SEED)
    centred = uncentred = at_min = 0
    for _ in range(REPS):
        d = draw_errors(dgp, G, rng)
        w = 2.0 * rng.integers(0, 2, (B, G)) - 1.0
        draws = (w * d).mean(axis=1)
        dbar = abs(d.mean())
        centred += np.mean(np.abs(draws - draws.mean()) >= dbar) <= 0.05
        uncentred += np.mean(np.abs(draws) >= dbar) <= 0.05
        at_min += np.isclose(np.max(np.abs(SIGNS @ d / G)), dbar)
    return centred / REPS, uncentred / REPS, at_min / REPS


def main() -> None:
    """Print the three rates with binomial standard errors for both DGPs.

    Example: ``main()``.
    """
    for dgp in ("equal", "unequal"):
        out = rates(dgp)
        txt = ", ".join(
            f"{lab} {r:.4f}+-{np.sqrt(r * (1 - r) / REPS):.4f}"
            for lab, r in zip(("centred (:319)", "uncentred", "enumerated p=2/32"), out)
        )
        print(f"{dgp:8s} G={G}, {REPS} reps: {txt}")


if __name__ == "__main__":
    main()
