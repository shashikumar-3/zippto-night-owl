import numpy as np
from scipy import stats
from src.experiment_stats import compare

def test_welch_matches_scipy():
 c=np.array([0,0,1,3,50.]);t=np.array([0,1,2,5,80.])
 r=compare(c,t,reps=200)
 assert abs(r['p_value']-stats.ttest_ind(t,c,equal_var=False).pvalue)<1e-12
 assert r['difference']==t.mean()-c.mean()

def test_bootstrap_direction_and_reproducibility():
 c=np.zeros(20);t=np.ones(20)*5
 a=compare(c,t,reps=100);b=compare(c,t,reps=100)
 assert a==b
 assert a['bootstrap_low']==a['bootstrap_high']==5

def test_ratio_resamples_whole_users():
 r=compare([0,10,40],[0,20,80],[0,1,2],[0,1,2],reps=200)
 assert abs(r['difference']-50/3)<1e-10
 assert np.isfinite(r['bootstrap_low'])
