"""spa_test, reality_check_test and pp_test on fixed data: run once per installed release.

Usage: ``python compare_releases.py > compare_<release>.out``

The three designs are those of E5 (see ``e5_design.py``), with 500 observations, a mean block
length of 10 and 10,000 bootstrap draws. The Phillips-Perron series is a unit root whose
differences are AR(1) with coefficient 0.8 (the design of finding 04 STAT-20), 200 values.
"""

from __future__ import annotations

import warnings

import numpy as np
from e5_design import DESIGNS, SEEDS, make_errors

import temporalcv
from temporalcv import pp_test, reality_check_test, spa_test


def main() -> None:
    """Print one line per design and one for the Phillips-Perron series."""
    print(f"temporalcv {temporalcv.__version__}; has pvalue_upper: {_has_upper()}")
    for design, scales in DESIGNS.items():
        benchmark, models = make_errors(scales, 500, SEEDS[design])
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            spa = spa_test(benchmark, models, block_size=10, n_bootstrap=10_000, random_state=1)
            rc = reality_check_test(
                benchmark, models, block_size=10, n_bootstrap=10_000, random_state=2
            )
        upper = getattr(spa, "pvalue_upper", float("nan"))
        print(
            f"{design}: spa statistic {spa.statistic:8.3f}  pvalue {spa.pvalue:.4f}  "
            f"consistent {spa.pvalue_consistent:.4f}  lower {spa.pvalue_lower:.4f}  "
            f"upper {upper:.4f} | rc statistic {rc.statistic:8.3f}  pvalue {rc.pvalue:.4f}"
        )
    rng = np.random.default_rng(2)
    shocks = rng.standard_normal(300)
    differences = np.empty(300)
    differences[0] = shocks[0]
    for t in range(1, 300):
        differences[t] = 0.8 * differences[t - 1] + shocks[t]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        pp = pp_test(np.cumsum(differences[100:]))
    print(
        f"pp_test: statistic {pp.statistic:.4f}  pvalue {pp.pvalue:.4f}  lags_used {pp.lags_used}"
    )


def _has_upper() -> bool:
    """Whether this release's SPATestResult has the field ``pvalue_upper`` (2.6.0 and later)."""
    return "pvalue_upper" in temporalcv.SPATestResult.__dataclass_fields__


if __name__ == "__main__":
    main()
