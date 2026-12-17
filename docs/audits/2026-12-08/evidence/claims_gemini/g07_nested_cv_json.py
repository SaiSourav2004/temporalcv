"""G7: does NestedCVResult.to_dict() crash json.dumps on a real fit?

Question: `_inner_cv` stores `best_idx = np.argmax(...)` (an np.int64, cv.py:2341-2346) in the
inner-CV details, and `NestedCVResult.to_dict()` (cv.py:594) returns `inner_cv_results` as is.
Gemini says `json.dumps(ncv.get_result().to_dict())` raises TypeError on np.int64.

DGP: the NestedWalkForwardCV docstring example (Ridge, alpha grid [0.1, 1.0], 200 rows,
seeded), fitted for real.

The verdict depends on: whether json.dumps raises, and which value it chokes on.
"""

from __future__ import annotations

import json

import numpy as np
from sklearn.linear_model import Ridge

from temporalcv import NestedWalkForwardCV


def find_non_json(obj: object, path: str = "$") -> list[str]:
    """List paths whose values the stdlib json encoder rejects."""
    bad: list[str] = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            bad += find_non_json(v, f"{path}.{k}")
    elif isinstance(obj, (list, tuple)):
        for i, v in enumerate(obj):
            bad += find_non_json(v, f"{path}[{i}]")
    else:
        try:
            json.dumps(obj)
        except TypeError:
            bad.append(f"{path} -> {type(obj).__module__}.{type(obj).__name__} = {obj!r}")
    return bad


def main() -> None:
    rng = np.random.default_rng(0)
    X = rng.standard_normal((200, 3))
    y = X[:, 0] * 0.5 + rng.standard_normal(200) * 0.1
    ncv = NestedWalkForwardCV(
        estimator=Ridge(), param_grid={"alpha": [0.1, 1.0]}, n_outer_splits=3,
        n_inner_splits=5, horizon=2,
    )
    ncv.fit(X, y)
    d = ncv.get_result().to_dict()
    print("=== G7: json.dumps(NestedWalkForwardCV(...).fit(...).get_result().to_dict()) ===")
    try:
        json.dumps(d)
        print("  json.dumps succeeded")
    except TypeError as e:
        print(f"  json.dumps raised TypeError: {e}")
    print("  values the json encoder rejects:")
    for line in find_non_json(d):
        print(f"    {line}")


if __name__ == "__main__":
    main()
