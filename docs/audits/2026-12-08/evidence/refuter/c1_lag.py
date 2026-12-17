import warnings, numpy as np, sys
warnings.simplefilter("always")
import statsmodels, temporalcv
from statsmodels.tsa.ar_model import AutoReg
print("temporalcv", temporalcv.__version__, "statsmodels", statsmodels.__version__)
try:
    AutoReg(np.random.default_rng(0).standard_normal(100), lags=2, old_names=False)
    print("AutoReg(old_names=False) OK")
except Exception as e:
    print("AutoReg(old_names=False) raises:", type(e).__name__, e)
from temporalcv.lag_selection import select_lag_aic, select_lag_bic, auto_select_lag, suggest_cv_gap
rng = np.random.default_rng(42)
def ar(coefs, n=1000):
    p=len(coefs); x=np.zeros(n+200); e=rng.standard_normal(n+200)
    for t in range(p, n+200): x[t]=sum(c*x[t-i-1] for i,c in enumerate(coefs))+e[t]
    return x[200:]
series = {"AR(1)":ar([0.7]), "AR(2) .5,.3":ar([0.5,0.3]), "AR(5) .3,0,0,0,.4":ar([0.3,0,0,0,0.4]), "AR(8)":ar([0.2]*3+[0]*4+[0.35])}
with warnings.catch_warnings(record=True) as w:
    warnings.simplefilter("always")
    for k,s in series.items():
        a=select_lag_aic(s); b=select_lag_bic(s)
        print(f"{k:22s} aic={a.optimal_lag} bic={b.optimal_lag} auto(bic)={auto_select_lag(s)} auto(aic)={auto_select_lag(s,method='aic')} auto(pacf)={auto_select_lag(s,method='pacf')} gap(h=1)={suggest_cv_gap(s)} gap(h=3)={suggest_cv_gap(s,horizon=3)} gap(pacf)={suggest_cv_gap(s,method='pacf')}  crit_finite={np.isfinite(list(b.criterion_values.values())).any()}")
    print("warnings raised:", len(w), set(str(x.category.__name__) for x in w))
