"""Does TimeSeriesCrossValidator(expanding=False) slide? Print the training window of every fold.
A sliding window keeps the training length constant and moves its start forward."""
import warnings, inspect, numpy as np
warnings.simplefilter("ignore")
import temporalcv
from temporalcv import TimeSeriesCrossValidator as T
print("temporalcv", temporalcv.__version__, "| signature:", inspect.signature(T.__init__))
X = np.arange(120).reshape(-1, 1)
def show(label, **kw):
    try:
        cv = T(**kw); rows = []
        for tr, te in cv.split(X):
            rows.append(f"train[{tr[0]:3d}..{tr[-1]:3d}] n={len(tr):3d} | test[{te[0]:3d}..{te[-1]:3d}]")
        starts = sorted({int(r.split('[')[1].split('..')[0]) for r in rows}); sizes = sorted({int(r.split('n=')[1].split('|')[0]) for r in rows})
        verdict = "SLIDES (constant length, moving start)" if len(sizes) == 1 and len(starts) > 1 else ("GROWS from a fixed start" if len(starts) == 1 and len(sizes) > 1 else "other")
        print(f"\n{label}: {verdict}"); [print("   ", r) for r in rows]
    except Exception as e:
        print(f"\n{label}: raises {type(e).__name__}: {str(e)[:110]}")
show("expanding=True,  n_splits=5", n_splits=5, expanding=True)
show("expanding=False, n_splits=5  (what dml_ts 'sliding' calls)", n_splits=5, expanding=False)
show("expanding=False, n_splits=5, gap=10", n_splits=5, expanding=False, gap=10)
for extra in ({"max_train_size": 30}, {"min_train_size": 30}, {"train_size": 30}, {"window_size": 30}):
    show(f"expanding=False, n_splits=5, {extra}", n_splits=5, expanding=False, **extra)
