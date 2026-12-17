# C's tier-P preamble, copied verbatim from the audit pass's $S/D/run_blocks.py (not kept):24-42
# (an AR(1) phi=0.9 series, X = lags 1..5, y, and an unfitted Ridge model).
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.linear_model import Ridge

_rng = np.random.default_rng(0)
_n, _p = 400, 5
_s = np.zeros(_n + _p + 100)
_e = _rng.normal(size=_s.size)
for _t in range(1, _s.size):
    _s[_t] = 0.9 * _s[_t - 1] + _e[_t]
_s = _s[100:]
y = _s[_p:]
X = np.column_stack([_s[_p - 1 - k : _p - 1 - k + _n] for k in range(_p)])  # lags 1..5
model = Ridge(alpha=1.0)
