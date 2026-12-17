import numpy as np, warnings
warnings.simplefilter("ignore")
from sklearn.linear_model import Ridge
from temporalcv.gates import gate_signal_verification, GateStatus
print("1/(1+19) < 0.05 ->", 1/(1+19) < 0.05, "; 1/(1+5) =", 1/6)
rng=np.random.default_rng(15); n=300
y=rng.standard_normal(n); X=np.column_stack([y+0.01*rng.standard_normal(n)])  # blatant leakage: feature ~ target
for ns,kw in ((5,{}),(5,{"threshold":0.05}),(19,{}),(20,{}),(5,{"method":"effect_size"})):
    st=[]; pmin=[]
    for s in range(20):
        r=gate_signal_verification(Ridge(),X,y,n_shuffles=ns,random_state=s,**kw)
        st.append(r.status.name); pmin.append(r.details["pvalue"])
    print(f"n_shuffles={ns} {kw}: statuses={sorted(set(st))} HALT count={st.count('HALT')}/20 min p={min(pmin):.4f}")
