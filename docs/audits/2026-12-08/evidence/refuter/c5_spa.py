import numpy as np, warnings
warnings.simplefilter("ignore")
from temporalcv.statistical_tests import spa_test
from arch.bootstrap import SPA
import arch; print("arch", arch.__version__)
rng=np.random.default_rng(5)
def run(scen, n=200, reps=300, B=499):
    out={k:0 for k in ("lib_main","lib_cons","lib_lower","arch_lower","arch_cons","arch_upper")}
    for r in range(reps):
        if scen=="null_equal":   # all models equal to benchmark
            b=rng.standard_normal(n); ms={f"m{i}":rng.standard_normal(n) for i in range(3)}
        elif scen=="null_poor":  # one equal, two much worse
            b=rng.standard_normal(n); ms={"m0":rng.standard_normal(n),"m1":2*rng.standard_normal(n),"m2":2*rng.standard_normal(n)}
        elif scen=="alt_one_better":
            b=1.25*rng.standard_normal(n); ms={"good":rng.standard_normal(n),"m1":1.25*rng.standard_normal(n),"m2":1.25*rng.standard_normal(n)}
        elif scen=="alt_one_better_plus_poor":
            b=1.15*rng.standard_normal(n); ms={"good":rng.standard_normal(n),"p1":2.5*rng.standard_normal(n),"p2":2.5*rng.standard_normal(n),"p3":2.5*rng.standard_normal(n)}
        res=spa_test(b,ms,n_bootstrap=B,random_state=int(rng.integers(1e9)))
        out["lib_main"]+=res.pvalue<0.05; out["lib_cons"]+=res.pvalue_consistent<0.05; out["lib_lower"]+=res.pvalue_lower<0.05
        L=np.column_stack([v**2 for v in ms.values()])
        s=SPA(b**2, L, block_size=int(np.floor(n**(1/3))), reps=B, bootstrap="stationary", seed=int(rng.integers(1e9))); s.compute()
        pv=s.pvalues
        out["arch_lower"]+=pv["lower"]<0.05; out["arch_cons"]+=pv["consistent"]<0.05; out["arch_upper"]+=pv["upper"]<0.05
    return {k:(v/reps, np.sqrt((v/reps)*(1-v/reps)/reps)) for k,v in out.items()}
for scen in ("null_equal","null_poor","alt_one_better","alt_one_better_plus_poor"):
    r=run(scen); print(scen, "  ".join(f"{k}={p:.3f}±{se:.3f}" for k,(p,se) in r.items()))
# one illustrative draw
b=1.25*rng.standard_normal(200); ms={"good":rng.standard_normal(200),"m1":1.25*rng.standard_normal(200)}
res=spa_test(b,ms,n_bootstrap=999,random_state=1)
print("illustrative alt draw: t_spa=%.2f main p=%.3f consistent p=%.3f lower p=%.3f"%(res.statistic,res.pvalue,res.pvalue_consistent,res.pvalue_lower))
