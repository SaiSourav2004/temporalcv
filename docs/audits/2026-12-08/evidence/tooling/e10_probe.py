"""E10 probe: does SplitConformalPredictor work at this numpy version?

Question: the declared floor is numpy>=1.21. Does split-conformal calibration run at the
interpreter's numpy? Data: Codex's call, calibrate(np.zeros(100), np.arange(100.)), which has
absolute residuals 0..99. No randomness (seed irrelevant). The verdict depends only on whether
np.quantile accepts the `method=` keyword used at src/temporalcv/conformal.py:322,481,755.
Run with a venv's python and -I; the repo copy's src is put on sys.path explicitly.
"""

import os
import sys
import warnings

SRC = os.path.join(os.environ.get("REPO55", os.path.join(os.environ["WORK"], "repo55")), "src")
sys.path.insert(0, SRC)

import numpy as np  # noqa: E402


def main() -> None:
    import scipy

    print(f"python {sys.version.split()[0]}  numpy {np.__version__}  scipy {scipy.__version__}")
    try:
        np.quantile(np.arange(5.0), 0.5, method="higher")
        print("np.quantile(method=) accepted")
    except TypeError as exc:
        print(f"np.quantile(method=) TypeError: {exc}")
    import temporalcv
    from temporalcv.conformal import SplitConformalPredictor

    print(f"temporalcv {temporalcv.__version__} from {temporalcv.__file__}")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        try:
            scp = SplitConformalPredictor(alpha=0.05)
            scp.calibrate(np.zeros(100), np.arange(100.0))
            print(f"SplitConformalPredictor.calibrate OK, quantile_={scp.quantile_}")
        except TypeError as exc:
            print(f"SplitConformalPredictor.calibrate TypeError: {exc}")


if __name__ == "__main__":
    main()
