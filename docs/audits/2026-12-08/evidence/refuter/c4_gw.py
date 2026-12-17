import numpy as np, warnings
from scipy import stats
warnings.simplefilter("ignore")
from temporalcv.statistical_tests import gw_test, dm_test
def gw_paper(e1,e2,L=1):
    d=e1**2-e2**2; n=len(d)
    X=np.column_stack([np.ones(n-L)]+[d[L-l:n-l] for l in range(1,L+1)])
    Z=d[L:,None]*X                       # h_t * dL_{t+1}, NOT demeaned
    ones=np.ones(n-L); b=np.linalg.lstsq(Z,ones,rcond=None)[0]
    r2=1-np.sum((ones-Z@b)**2)/(n-L)       # uncentered R^2
    stat=(n-L)*r2; return 1-stats.chi2.cdf(stat, L+1)
rng=np.random.default_rng(4); reps=2000
for n in (200, 800):
    for s in (1.0, 1.15, 1.3, 1.6):
        rl=rp=rd=0
        for _ in range(reps):
            e1=rng.standard_normal(n)*s; e2=rng.standard_normal(n)
            rl += gw_test(e1,e2,n_lags=1).pvalue<0.05
            rp += gw_paper(e1,e2,1)<0.05
            rd += dm_test(e1,e2).pvalue<0.05
        f=lambda k: f"{k/reps:.4f}±{np.sqrt((k/reps)*(1-k/reps)/reps):.4f}"
        print(f"n={n} sd(e1)={s}: reject lib gw_test={f(rl)}  paper-GW(no demean)={f(rp)}  dm_test={f(rd)}")
# conditional-only alternative: mean-zero d with predictable sign from lag
rl=rp=0
for _ in range(reps):
    n=400; e2=rng.standard_normal(n); e1=np.empty(n); e1[0]=rng.standard_normal()
    # make variance of e1 depend on previous loss differential
    for t in range(1,n):
        prev=e1[t-1]**2-e2[t-1]**2
        e1[t]=rng.standard_normal()*(1.5 if prev>0 else 0.5)
    rl += gw_test(e1,e2,n_lags=1).pvalue<0.05; rp += gw_paper(e1,e2,1)<0.05
print(f"conditional-dependence DGP n=400: reject lib={rl/reps:.3f} paper-GW={rp/reps:.3f}")
# h_t = 1 only cannot be passed (n_lags>=1); show analytically: regress 1 on demeaned d -> R2=0
d=rng.standard_normal(300)+0.5; Z=(d-d.mean())[:,None]; b=np.linalg.lstsq(Z,np.ones(300),rcond=None)[0]
print("constant-instrument column after demeaning: beta=%.2e (R2 contribution 0)"%b[0])
