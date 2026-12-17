import numpy as np, warnings
warnings.simplefilter("ignore")
from temporalcv.conformal import SplitConformalPredictor
# which order statistic is chosen
for n,a in ((100,0.1),(50,0.05),(200,0.1),(19,0.05),(10,0.05),(10,0.1)):
    scores=np.arange(1,n+1,dtype=float)   # score value == its rank
    k=int(np.ceil((n+1)*(1-a)))
    scp=SplitConformalPredictor(alpha=a).calibrate(np.zeros(n),scores)
    print(f"n={n:3d} alpha={a}: k=ceil((n+1)(1-a))={k:3d}  library picks order stat #{int(scp.quantile_)}  (correct: {'#'+str(k) if k<=n else 'inf (k>n)'})")
# exact coverage by simulation (exchangeable N(0,1) residuals)
rng=np.random.default_rng(16); reps=200000
for n,a in ((100,0.1),(20,0.1),(10,0.05),(15,0.05)):
    cal=np.abs(rng.standard_normal((reps,n))); test=np.abs(rng.standard_normal(reps))
    srt=np.sort(cal,axis=1); k=int(np.ceil((n+1)*(1-a)))
    lib_q=np.quantile(cal, min(k/n,1.0), axis=1, method="higher")
    cov_lib=np.mean(test<=lib_q); cov_k=np.mean(test<=srt[:,k-1]) if k<=n else 1.0
    se=np.sqrt(cov_lib*(1-cov_lib)/reps)
    print(f"n={n} alpha={a}: coverage lib={cov_lib:.4f}±{se:.4f} (theory {(min(k+1,n))/(n+1):.4f}); k-th order stat={cov_k:.4f} (theory {min(k,n+1)/(n+1):.4f}); target>= {1-a}")
