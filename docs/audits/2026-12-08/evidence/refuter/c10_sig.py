import numpy as np, warnings, time
warnings.simplefilter("ignore")
from sklearn.linear_model import Ridge
from temporalcv.gates import gate_signal_verification, GateStatus
rng=np.random.default_rng(10)
def ar1(phi,n,burn=200):
    e=rng.standard_normal(n+burn); y=np.zeros(n+burn)
    for t in range(1,n+burn): y[t]=phi*y[t-1]+e[t]
    return y[burn:]
reps=60; t0=time.time()
for phi in (0.0,0.2,0.5,0.7,0.9):
    for n in (300,):
        h=0; hl=0
        for _ in range(reps):
            s=ar1(phi,n+1); X=s[:-1,None]; y=s[1:]
            r=gate_signal_verification(Ridge(),X,y,random_state=int(rng.integers(1e9)))  # defaults: permutation, block, 100 shuffles
            h+= r.status==GateStatus.HALT
            # leaky model: feature = y itself + small noise
            Xl=np.column_stack([X, y+0.1*rng.standard_normal(n)])
            hl+= gate_signal_verification(Ridge(),Xl,y,random_state=int(rng.integers(1e9))).status==GateStatus.HALT
        p=h/reps; pl=hl/reps
        print(f"phi={phi} n={n}: P(HALT | legit Ridge on lag-1)={p:.3f}±{np.sqrt(p*(1-p)/reps):.3f} ; P(HALT | leaky feature)={pl:.3f}")
print("elapsed %.0fs"%(time.time()-t0))
