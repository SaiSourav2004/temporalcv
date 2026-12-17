import numpy as np, warnings
warnings.simplefilter("ignore")
from sklearn.linear_model import Ridge
rng=np.random.default_rng(13)
s=np.zeros(301)
for t in range(1,301): s[t]=0.7*s[t-1]+rng.standard_normal()
X=s[:-1,None]; y=s[1:]; model=Ridge()
# README.md:34-48 verbatim (model, X, y supplied as a plain AR(1) Ridge setup)
from temporalcv import run_gates
from temporalcv.gates import gate_signal_verification
report = run_gates([gate_signal_verification(model, X, y, n_shuffles=100)])
print("README quick start ->", report.status)
# README.md:118-123 verbatim
y_train=y[:200]; actual=y[200:]; predicted=Ridge().fit(X[:200],y_train).predict(X[200:])
from temporalcv.metrics import mase, mc_skill_score
try:
    print(f"MASE: {mase(actual, predicted, y_train):.3f}")
except Exception as e:
    print("README mase line raises:", type(e).__name__, "-", e)
try:
    print(f"MC-SS: {mc_skill_score(actual, predicted):.3f}")
except Exception as e:
    print("README mc_skill_score line raises:", type(e).__name__, "-", e)
