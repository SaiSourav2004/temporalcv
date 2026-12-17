import numpy as np, warnings
from scipy import stats
warnings.simplefilter("ignore")
from temporalcv.statistical_tests import pt_test
def pt_paper(a, p):
    # Pesaran-Timmermann (1992) as commonly stated: S = (P - P*)/sqrt(V(P) - V(P*)), last term 4/n^2
    n=len(a); y=(a>0); x=(p>0)
    P=np.mean(y==x); Py=y.mean(); Px=x.mean(); Ps=Py*Px+(1-Py)*(1-Px)
    VP=Ps*(1-Ps)/n
    VPs=(2*Py-1)**2*Px*(1-Px)/n+(2*Px-1)**2*Py*(1-Py)/n+4*Py*Px*(1-Py)*(1-Px)/n**2
    return (P-Ps)/np.sqrt(VP-VPs)
def pearson_signed(a,p):
    y=(a>0); x=(p>0); n=len(a)
    tab=np.array([[np.sum(y&x),np.sum(y&~x)],[np.sum(~y&x),np.sum(~y&~x)]],float)
    chi2=stats.chi2_contingency(tab,correction=False)[0]
    # sign of association
    s=np.sign(tab[0,0]*tab[1,1]-tab[0,1]*tab[1,0])
    return s*np.sqrt(chi2)
rng=np.random.default_rng(3)
# check equivalence on random draws
a=rng.standard_normal(200); p=0.3*a+rng.standard_normal(200)
print("one draw: lib stat=%.4f  paper(minus,1/n^2) stat=%.4f  signed sqrt(Pearson chi2)=%.4f"%(pt_test(a,p).statistic, pt_paper(a,p), pearson_signed(a,p)))
reps=20000
for n in (50, 200, 1000):
    for (my,mx) in ((0.0,0.0),(0.5,0.0),(0.5,0.8)):
        rej_lib=rej_pap=0
        for _ in range(reps):
            a=rng.standard_normal(n)+my; p=rng.standard_normal(n)+mx   # independent => H0 true
            r=pt_test(a,p); rej_lib += r.pvalue<0.05
            rej_pap += (1-stats.norm.cdf(pt_paper(a,p)))<0.05
        pl=rej_lib/reps; pp=rej_pap/reps
        print(f"n={n:5d} P(a>0)={stats.norm.cdf(my):.2f} P(p>0)={stats.norm.cdf(mx):.2f}: size lib={pl:.4f} (MCse {np.sqrt(pl*(1-pl)/reps):.4f})  paper-formula={pp:.4f} (MCse {np.sqrt(pp*(1-pp)/reps):.4f})")
