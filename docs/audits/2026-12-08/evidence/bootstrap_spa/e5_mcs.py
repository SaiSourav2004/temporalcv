"""E5c: what delegating to arch 9.0.0 would add -- MCS and StepM on dataset D3.

Question
--------
C (11_external_landscape.md, EXT-03) proposes delegating to arch's SPA, StepM and MCS.
temporalcv has no MCS or StepM. What do arch's MCS (Hansen, Lunde & Nason 2011) and StepM
(Romano & Wolf 2005) report on dataset D3 of e5_spa_compare.py (benchmark, one slightly
better model and 40 poor models, n = 500, squared loss)?

Method
------
One run each, B = 10,000, stationary bootstrap with mean block length 10, seed 20261208.
MCS at size 0.10 with both elimination rules ("R" and "max"); StepM at size 0.05.
This documents the output; it is not a size or power study.

Run: cd <staging> && $PY -I e5_mcs.py > e5_mcs.out 2>&1
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from arch.bootstrap import MCS, StepM

sys.path.insert(0, str(Path(__file__).resolve().parent))
from e5_spa_compare import dataset  # noqa: E402

SEED = 20261208
REPS = 10_000
BLOCK = 10


def main() -> None:
    """Run MCS (R and max) and StepM on D3 and print what each returns.

    Example: ``main()``.
    """
    e0, em = dataset("D3 40 poor + 1 slightly better")
    names = ["better"] + [f"poor{k:02d}" for k in range(1, em.shape[1])]
    losses = pd.DataFrame(np.column_stack([e0**2, em**2]), columns=["benchmark", *names])
    print("summary of the 42 mean losses:")
    print(losses.mean().describe().round(3).to_string())
    print(losses.mean()[["benchmark", "better"]].round(4).to_string())
    for method in ("R", "max"):
        mcs = MCS(losses, size=0.10, reps=REPS, block_size=BLOCK, method=method, seed=SEED)
        mcs.compute()
        pv = mcs.pvalues
        print(f"\nMCS method={method}, size=0.10: included {mcs.included}")
        print(f"  {len(mcs.excluded)} excluded; MCS p-values of the 6 last-eliminated/retained:")
        print(pv.tail(6).round(4).to_string())
    stepm = StepM(
        losses["benchmark"], losses[names], size=0.05, block_size=BLOCK, reps=REPS, seed=SEED
    )
    stepm.compute()
    print(f"\nStepM size=0.05: superior models {stepm.superior_models}")


if __name__ == "__main__":
    main()
