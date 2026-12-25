"""User-randomized difference and ratio inference; memory bounded arm bootstrap."""
import numpy as np
from scipy import stats
SEED=5102026

def compare(c,t,dc=None,dt=None,seed=SEED,reps=1000):
 c=np.asarray(c,dtype=float);t=np.asarray(t,dtype=float)
 dc=np.ones(len(c)) if dc is None else np.asarray(dc,float)
 dt=np.ones(len(t)) if dt is None else np.asarray(dt,float)
 def arm(x,d):
  r=x.sum()/d.sum(); influence=(x-r*d)/d.mean()
  return r,influence.var(ddof=1)/len(x)
 mc,vc=arm(c,dc);mt,vt=arm(t,dt);se=np.sqrt(vc+vt);diff=mt-mc
 df=(vc+vt)**2/(vc*vc/(len(c)-1)+vt*vt/(len(t)-1)) if vc+vt else np.inf
 p=2*stats.t.sf(abs(diff/se),df) if se else float(diff==0)
 crit=stats.t.ppf(.975,df);rng=np.random.default_rng(seed);samples=[]
 for _ in range(reps):
  ic=rng.integers(len(c),size=len(c));it=rng.integers(len(t),size=len(t))
  if dc[ic].sum() and dt[it].sum():samples.append(t[it].sum()/dt[it].sum()-c[ic].sum()/dc[ic].sum())
 low,high=np.quantile(samples,[.025,.975]) if samples else (np.nan,np.nan)
 return dict(control=mc,treatment=mt,difference=diff,lift_pct=100*diff/mc if mc else None,ci_low=diff-crit*se,ci_high=diff+crit*se,p_value=p,bootstrap_low=low,bootstrap_high=high,n_control=len(c),n_treatment=len(t),standard_error=se)
