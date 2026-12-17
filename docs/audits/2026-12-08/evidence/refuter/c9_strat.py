import numpy as np, warnings
warnings.simplefilter("ignore")
from temporalcv.gates import run_gates_stratified, gate_suspicious_improvement, GateStatus
rng=np.random.default_rng(9)
def ar1(phi,n,burn=200):
    e=rng.standard_normal(n+burn+1); y=np.zeros(n+burn+1)
    for t in range(1,n+burn+1): y[t]=phi*y[t-1]+e[t]
    return y[burn:]
reps=300
print("forecast = phi*y_{t-1} (true conditional mean); overall_gates=[] so only per-regime gates can HALT")
for n in (200,500):
    for phi in (0.0,0.3,0.5,0.7,0.9,0.95,0.99):
        halt=0; by={"suspicious_improvement":0,"theoretical_bounds":0}; overall_si_halt=0
        for _ in range(reps):
            y=ar1(phi,n); act=y[1:]; pred=phi*y[:-1]
            rep=run_gates_stratified([],act,pred,regimes="auto")
            halt+= rep.status=="HALT"
            hit=set(g.name for r in rep.by_regime.values() for g in r.gates if g.status==GateStatus.HALT)
            for k in hit: by[k]+=1
            # overall (non-stratified) suspicious-improvement vs persistence, as a user would compute it
            overall_si_halt+= gate_suspicious_improvement(np.mean(np.abs(act-pred)), np.mean(np.abs(act-y[:-1]))).status==GateStatus.HALT
        p=halt/reps
        print(f"n={n} phi={phi:4}: P(HALT)={p:.3f}±{np.sqrt(p*(1-p)/reps):.3f}  [by gate: suspicious_improvement={by['suspicious_improvement']/reps:.3f}, theoretical_bounds={by['theoretical_bounds']/reps:.3f}]  overall-sample SI HALT={overall_si_halt/reps:.3f}")
