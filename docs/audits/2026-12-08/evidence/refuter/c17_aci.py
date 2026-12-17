import numpy as np, warnings
warnings.simplefilter("ignore")
from temporalcv.conformal import AdaptiveConformalPredictor
def gc_aci(init_scores, stream_scores, alpha, gamma):
    # Gibbs & Candes (2021): alpha_{t+1} = alpha_t + gamma*(alpha - err_t); q_t = Quantile_{1-alpha_t} of past scores
    at=alpha; past=list(init_scores); errs=[]
    for s in stream_scores:
        if at<=0: q=np.inf
        elif at>=1: q=-np.inf
        else:
            m=len(past); kk=int(np.ceil((m+1)*(1-at)))
            q=np.inf if kk>m else np.sort(past)[kk-1]
        err=float(s>q); errs.append(err); at=at+gamma*(alpha-err); past.append(s)
    return 1-np.mean(errs)
rng=np.random.default_rng(17); alpha=0.1; gamma=0.1; reps=200; T=500
for scen in ("iid","shift x3 at t=100"):
    res={}
    for c in (0.01,1.0,100.0):
        cov=[]; cov_gc=[]
        for _ in range(reps):
            init=rng.standard_normal(100); sd=np.ones(T)
            if scen!="iid": sd[100:]=3.0
            e=rng.standard_normal(T)*sd
            p0=rng.standard_normal(100); ps=rng.standard_normal(T)
            acp=AdaptiveConformalPredictor(alpha=alpha,gamma=gamma).initialize(c*p0, c*(p0+init))
            hits=0
            for pr,ac in zip(c*ps, c*(ps+e)):
                lo,hi=acp.predict_interval(pr); hits+= lo<=ac<=hi; acp.update(pr,ac)
            cov.append(hits/T)
            if c!=0.01: cov_gc.append(gc_aci(np.abs(c*init), np.abs(c*e), alpha, 0.005))
        m=np.mean(cov); s=np.std(cov)/np.sqrt(reps)
        extra=f"; Gibbs-Candes ACI (gamma=.005) coverage={np.mean(cov_gc):.3f}" if cov_gc else ""
        print(f"{scen:20s} scale={c:>6}: library ACI realised coverage={m:.3f}±{s:.3f} (target {1-alpha}){extra}")
