import numpy as np, warnings
warnings.simplefilter("ignore")
from temporalcv.inference.wild_bootstrap import wild_cluster_bootstrap, _webb_weights
rng=np.random.default_rng(7)
x=np.array([1.0,1.1,0.9,1.2,0.8,1.05,0.95,1.0])
for wt in ("webb","rademacher"):
    r=wild_cluster_bootstrap(x,n_bootstrap=9999,weight_type=wt,random_state=0)
    print(f"{wt}: estimate={r.estimate:.3f} CI=[{r.ci_lower:.3f},{r.ci_upper:.3f}] mean(boot)={r.bootstrap_distribution.mean():.4f} se={r.se:.3f} p={r.p_value:.4f}")
w=_webb_weights(2_000_000,rng); print("library Webb weights: support", np.unique(w), "var=%.4f (7/6=%.4f)"%(w.var(),7/6))
v=np.array([-np.sqrt(1.5),-1,-np.sqrt(.5),np.sqrt(.5),1,np.sqrt(1.5)]); print("Webb sqrt-support variance:", np.mean(v**2))
# coverage of the reported CI for the true mean mu (K=8 folds, iid N(mu, 0.5^2))
reps=2000
for mu in (0.0, 0.3, 1.0):
    cov=0; rej=0
    for _ in range(reps):
        s=rng.normal(mu,0.5,8); r=wild_cluster_bootstrap(s,n_bootstrap=999,random_state=int(rng.integers(1e9)))
        cov+= r.ci_lower<=mu<=r.ci_upper; rej+= r.p_value<0.05
    print(f"mu={mu}: CI coverage of mu={cov/reps:.3f}±{np.sqrt(cov/reps*(1-cov/reps)/reps):.3f}; reject H0 mu=0 at 5%: {rej/reps:.3f}")
