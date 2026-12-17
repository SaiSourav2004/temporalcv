import numpy as np, warnings
warnings.simplefilter("ignore")
from temporalcv.statistical_tests import dm_test
# 1) Limit distributions by simulation (discretised Brownian motion, m=2000 steps)
rng = np.random.default_rng(1)
m, R = 2000, 20000
W1 = np.empty(R); intB2 = np.empty(R); intW2 = np.empty(R)
for i in range(R):
    e = rng.standard_normal(m)/np.sqrt(m); W = np.cumsum(e); r = np.arange(1,m+1)/m
    B = W - r*W[-1]
    W1[i]=W[-1]; intB2[i]=np.mean(B**2); intW2[i]=np.mean(W**2)
t_sn = W1/np.sqrt(intB2)              # Shao/Lobato t-form limit
U = W1**2/intB2                         # Lobato's U (squared form)
alt = W1**2/intW2                       # what the code comment states
q = lambda x,p: np.quantile(x,p)
print("Lobato U quantiles 90/95/99:", [round(q(U,p),2) for p in (.9,.95,.99)])
print("|t_SN| two-sided 10/5/1% cv:", [round(q(np.abs(t_sn),p),2) for p in (.9,.95,.99)])
print("t_SN one-sided 10/5/1% cv:", [round(q(t_sn,p),2) for p in (.9,.95,.99)])
print("W(1)^2/intW^2 quantiles 90/95/99:", [round(q(alt,p),2) for p in (.9,.95,.99)])
print("sqrt of those:", [round(np.sqrt(q(alt,p)),2) for p in (.9,.95,.99)])
print("code table two-sided (10/5/1%): 1.82 2.22 3.24 ; one-sided: 1.60 1.95 2.70")
# 2) Size and power of dm_test(variance_method='self_normalized'), MC
def sim(n, scale1, reps, seed):
    rr = np.random.default_rng(seed); rej=0; rej_fixed=0; stats=[]
    for _ in range(reps):
        e1 = rr.standard_normal(n)*scale1; e2 = rr.standard_normal(n)
        res = dm_test(e1, e2, variance_method="self_normalized", alternative="two-sided")
        rej += res.pvalue < 0.05
        rej_fixed += abs(np.sqrt(n)*res.statistic) > q(np.abs(t_sn),.95)
        stats.append(res.statistic)
    p = rej/reps; pf = rej_fixed/reps
    return p, np.sqrt(p*(1-p)/reps), pf, np.sqrt(pf*(1-pf)/reps), np.median(np.abs(stats))
reps=2000
for n in (100, 400, 1600):
    for s in (1.0, 1.2, 1.5):
        p,se,pf,sef,med = sim(n,s,reps,seed=n+int(10*s))
        print(f"n={n:5d} sd(e1)={s}: reject(lib, p<.05)={p:.4f} (MCse {se:.4f}) | reject(sqrt(n)*stat vs simulated SN cv)={pf:.4f} (MCse {sef:.4f}) | median|stat|={med:.3f}")
