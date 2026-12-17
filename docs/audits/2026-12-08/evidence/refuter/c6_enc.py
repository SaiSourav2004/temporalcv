import numpy as np, warnings
warnings.simplefilter("ignore")
from temporalcv.statistical_tests import forecast_encompassing_test
import statsmodels.api as sm
rng=np.random.default_rng(6); n=200
y=rng.standard_normal(n).cumsum()*0.1+rng.standard_normal(n)
fa=y+rng.standard_normal(n)*0.8; fb=y+rng.standard_normal(n)*0.8
for h in (1,3):
    for c in (0.01,1,100):
        r=forecast_encompassing_test(c*y,c*fa,c*fb,h=h)
        # oracle: statsmodels OLS with Newey-West HAC (maxlags=h-1) or plain OLS for h=1
        X=sm.add_constant(c*fb-c*fa); e=c*y-c*fa
        fit=sm.OLS(e,X).fit(cov_type="HAC",cov_kwds={"maxlags":h-1}) if h>1 else sm.OLS(e,X).fit()
        print(f"h={h} scale={c:>6}: lambda={r.lambda_coef:.4f} t={r.statistic:12.4f} p={r.pvalue:.4g} | statsmodels t={fit.tvalues[1]:.4f} p={fit.pvalues[1]:.4g}")
# Size check at h=3 under H0 (A encompasses B: B = A + pure noise uncorrelated with e_A), MA(2) errors
reps=2000; rej={1:0,100:0}
for _ in range(reps):
    u=rng.standard_normal(n+2); eA=u[2:]+0.6*u[1:-1]+0.3*u[:-2]   # h=3 overlapping-type errors
    fa=rng.standard_normal(n); y=fa+eA; fb=fa+rng.standard_normal(n)*0.5
    for c in (1,100):
        rej[c]+=forecast_encompassing_test(c*y,c*fa,c*fb,h=3).pvalue<0.05
for c,k in rej.items(): print(f"H0 size h=3 scale={c}: {k/reps:.4f} ± {np.sqrt(k/reps*(1-k/reps)/reps):.4f}")
