"""What the units of the data do to arch alone, and what ties do to the p-values.

Usage: ``python units_and_ties.py > units_and_ties.out``

Three measurements:

1. ``arch.bootstrap.SPA`` on squared errors of the order of 1 and of the order of 1e-9, and
   ``spa_test`` on the same data.
2. ``arch.unitroot.PhillipsPerron`` on a random walk of the order of 1 and of 1e-16, and
   ``pp_test`` on the same series.
3. Ties. The loss differential is -1 in ``j / 2`` observations, +1 in ``j / 2`` and 0 in the
   other ``500 - j``, so its mean is exactly 0 and many bootstrap draws equal the observed
   statistic. Multiplying the errors by 0.1 is not exact in floating point: the mean is then
   not exactly 0, and the tied draws fall on one side.
"""

from __future__ import annotations

import warnings

import numpy as np
from arch.bootstrap import SPA
from arch.unitroot import PhillipsPerron

from temporalcv import pp_test, spa_test


def spa_and_units() -> None:
    """Print arch's statistic and p-value, and ``spa_test``'s, for two units of the errors."""
    rng = np.random.default_rng(5)
    benchmark = rng.standard_normal(200)
    models = {"a": 0.8 * rng.standard_normal(200), "c": rng.standard_normal(200)}
    print("1. SPA, two models, 200 observations, block 10, 300 draws, seed 1")
    for factor in (1.0, 2.0**-30):
        losses = np.column_stack([(factor * errors) ** 2 for errors in models.values()])
        alone = SPA((factor * benchmark) ** 2, losses, block_size=10, reps=300, seed=1)
        alone.compute()
        ours = spa_test(
            factor * benchmark,
            {name: factor * errors for name, errors in models.items()},
            block_size=10,
            n_bootstrap=300,
            random_state=1,
        )
        print(
            f"   errors x {factor:.3g}: arch statistic {alone._studentized_mean().max():.6g}, "
            f"consistent p {alone.pvalues['consistent']:.4f} | "
            f"spa_test statistic {ours.statistic:.6g}, p {ours.pvalue:.4f}"
        )


def phillips_perron_and_units() -> None:
    """Print arch's Phillips-Perron statistic, and ``pp_test``'s, for two units of a series."""
    series = np.cumsum(np.random.default_rng(0).standard_normal(30))
    print("2. Phillips-Perron, a random walk of 30 values")
    for factor in (1.0, 2.0**-52):
        alone = PhillipsPerron(factor * series)
        ours = pp_test(factor * series)
        print(
            f"   series x {factor:.3g}: arch statistic {alone.stat:.6g}, p {alone.pvalue:.4f} | "
            f"pp_test statistic {ours.statistic:.6g}, p {ours.pvalue:.4f}"
        )


def ties() -> None:
    """Print the SPA p-value for errors in two units, by the number of informative rows."""
    print("3. Ties: absolute loss, 500 observations, 2,000 draws, seed 0")
    print("   observations that are not zero | p, errors x 1 | p, errors x 0.1 | difference")
    for informative in (2, 4, 6, 10, 20, 50, 100, 250):
        benchmark, model = np.zeros(500), np.zeros(500)
        benchmark[:informative] = np.tile([0.0, 4.0], informative // 2)
        model[:informative] = np.tile([1.0, 3.0], informative // 2)
        order = np.random.default_rng(informative).permutation(500)
        benchmark, model = benchmark[order], model[order]
        pvalues = [
            spa_test(
                factor * benchmark,
                {"m": factor * model},
                loss="absolute",
                n_bootstrap=2000,
                random_state=0,
            ).pvalue
            for factor in (1.0, 0.1)
        ]
        print(
            f"   {informative:4d} | {pvalues[0]:.4f} | {pvalues[1]:.4f} | "
            f"{pvalues[1] - pvalues[0]:.4f}"
        )


if __name__ == "__main__":
    # Only the warning about ties that the third measurement is about; any other is shown.
    warnings.filterwarnings("ignore", message="Bootstrap draws can equal", category=UserWarning)
    spa_and_units()
    phillips_perron_and_units()
    ties()
