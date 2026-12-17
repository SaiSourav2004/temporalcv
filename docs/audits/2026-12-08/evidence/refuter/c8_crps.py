import numpy as np, warnings, scipy
from scipy import stats, integrate
warnings.simplefilter("ignore")
from temporalcv.metrics.quantile import compute_crps
print("scipy", scipy.__version__)
def crps_gauss(sig,y):
    z=y/sig; return sig*(z*(2*stats.norm.cdf(z)-1)+2*stats.norm.pdf(z)-1/np.sqrt(np.pi))
rng=np.random.default_rng(8)
# (a) what compute_crps returns, one observation, 20000 samples
y=np.array([0.7]); S=rng.standard_normal((1,20000))
fair=np.mean(np.abs(S-y[0]))-0.5*np.mean(np.abs(S[0][:,None][:2000]-S[0][None,:2000]))
print("compute_crps=%.4f  closed-form CRPS=%.4f  sqrt(2*CRPS)=%.4f  sample CRPS=%.4f"%(compute_crps(y,S),crps_gauss(1,0.7),np.sqrt(2*crps_gauss(1,0.7)),fair))
# (b) propriety: Y~N(0,1); forecasts N(0,sig^2). Expected score by quadrature
sigs=np.round(np.arange(0.3,1.61,0.05),2)
E=lambda f: integrate.quad(lambda yy: f(yy)*stats.norm.pdf(yy),-12,12,limit=200)[0]
crps=[E(lambda yy: crps_gauss(s,yy)) for s in sigs]
sq=[E(lambda yy: np.sqrt(2*crps_gauss(s,yy))) for s in sigs]
print("argmin sigma: CRPS -> %.2f ; sqrt(2 CRPS) (what compute_crps averages) -> %.2f"%(sigs[np.argmin(crps)],sigs[np.argmin(sq)]))
for s,a,b in zip(sigs,crps,sq):
    if s in (0.5,0.6,0.7,0.8,0.9,1.0,1.2): print(f"  sigma={s}: E[CRPS]={a:.4f}  E[sqrt(2CRPS)]={b:.4f}")
# (c) same via the library itself (samples), true sigma=1 vs 0.7
n=4000; Y=rng.standard_normal(n)
for s in (0.6,0.7,0.8,1.0):
    Sm=rng.standard_normal((n,500))*s
    print(f"library compute_crps, forecast sd={s}: {compute_crps(Y,Sm):.4f}")
