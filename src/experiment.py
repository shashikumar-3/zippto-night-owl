"""Assigned-user experiment analysis; local user rows never published."""
import csv,json,time
from collections import defaultdict
import numpy as np
from scipy import stats
from .config import ROOT,DATA_DIR,TEMP_DIR
from .finance import connect,load_financial_views
from .experiment_stats import compare,SEED
OUT=ROOT/'outputs/experiment'

def write(name,rows):
 with (OUT/(name+'.csv')).open('w',newline='',encoding='utf-8') as f:
  fields=list(dict.fromkeys(k for r in rows for k in r));w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)

def run():
 start=time.perf_counter();OUT.mkdir(parents=True,exist_ok=True)
 with connect() as con:
  load_financial_views(con)
  con.execute(f"CREATE VIEW customers AS SELECT * FROM read_parquet('{(DATA_DIR/'processed/customers.parquet').as_posix()}')")
  con.execute('''CREATE TABLE user_base AS SELECT a.*,c.city,c.signup_date,
    date_diff('day',c.signup_date::DATE,a.assigned_at::DATE) signup_age,
    count(o.order_id) FILTER(WHERE NOT since_launch) pre_orders,
    coalesce(sum(gmv) FILTER(WHERE NOT since_launch),0) pre_gmv,
    count(o.order_id) FILTER(WHERE NOT since_launch AND hour_band='night') pre_night,
    count(o.order_id) FILTER(WHERE NOT since_launch AND hour_band='day') pre_day,
    count(o.order_id) FILTER(WHERE since_launch) overall_orders,
    count(o.order_id) FILTER(WHERE since_launch AND hour_band='day') day_orders
    FROM assignments a LEFT JOIN customers c USING(customer_id) LEFT JOIN orders o USING(customer_id) GROUP BY ALL''')
  fields=['gmv','refunds','discount','delivery_fee','goods_contribution_a','goods_contribution_b','rider_cost','packaging_cost','variable_contribution_a','variable_contribution_b','fixed_cost','contribution_a','contribution_b']
  sums=','.join(f'coalesce(sum(f.{f}),0)::DOUBLE {f}' for f in fields)
  con.execute(f'''CREATE TABLE user_week AS SELECT a.customer_id,a.experiment_group,w.week,
    count(f.order_id)::DOUBLE night_orders,{sums},
    coalesce(sum(o.on_time::INT),0)::DOUBLE ontime
    FROM assignments a CROSS JOIN range(1,9) w(week)
    LEFT JOIN orders o ON a.customer_id=o.customer_id AND o.since_launch AND o.hour_band='night' AND o.launch_week=w.week
    LEFT JOIN financial_ledger f ON o.order_id=f.order_id AND f.entry_type='order' GROUP BY ALL''')
  con.execute('CREATE TABLE users AS SELECT b.*,n.* EXCLUDE(customer_id,experiment_group) FROM user_base b JOIN (SELECT customer_id,experiment_group,sum(night_orders) night_orders,'+','.join(f'sum({f}) {f}' for f in fields)+',sum(ontime) ontime FROM user_week GROUP BY 1,2) n USING(customer_id)')
  for table in ['users','user_week']:
   con.execute(f"COPY (SELECT * FROM {table} ORDER BY customer_id"+(',week' if table=='user_week' else '')+f") TO '{(DATA_DIR/'processed'/('experiment_'+table+'.parquet')).as_posix()}' (FORMAT PARQUET)")
  cur=con.execute('SELECT * FROM users ORDER BY customer_id');names=[x[0] for x in cur.description];rows=cur.fetchall()
  u={k:np.array([r[i] for r in rows]) for i,k in enumerate(names)}
  for k in names:
   if k not in ['customer_id','experiment_group','assigned_at','city','signup_date']:u[k]=u[k].astype(float)
  treatment=u['experiment_group']=='free_delivery'; control=~treatment
  checks=[]
  def check(name,ok,value):checks.append(dict(check=name,status='PASS' if ok else 'FAIL',observed=str(value)))
  actual_n=con.execute('SELECT count(*),count(DISTINCT customer_id) FROM assignments').fetchone()
  check('unique_assignments_and_user_population',actual_n==(len(rows),len(rows)),actual_n)
  check('assignment_dates',con.execute("SELECT count(*) FROM assignments WHERE assigned_at::DATE<>DATE '2026-09-28'").fetchone()[0]==0,'launch date')
  check('signup_precedes_assignment',np.all(u['signup_age']>=0),float(u['signup_age'].min()))
  check('all_post_orders_partition',np.all(u['night_orders']+u['day_orders']==u['overall_orders']),sum(u['overall_orders']))
  for f in ['night_orders']+fields:
   total=con.execute(f"SELECT sum({'order_count' if f=='night_orders' else f}) FROM financial_ledger WHERE hour_band='night'").fetchone()[0]
   check('finance_'+f,abs(float(total)-u[f].sum())<1e-6,u[f].sum())
  check('zero_order_users_retained',int(sum(u['overall_orders']==0))==con.execute('SELECT count(*) FROM assignments a WHERE NOT EXISTS(SELECT 1 FROM orders o WHERE o.customer_id=a.customer_id AND o.since_launch)').fetchone()[0],sum(u['overall_orders']==0))
  specs=[('night_conversion',(u['night_orders']>0).astype(float),None,'primary'),('night_frequency',u['night_orders'],None,'primary'),('variable_contribution_a',u['variable_contribution_a'],None,'primary'),('variable_contribution_b',u['variable_contribution_b'],None,'sensitivity'),('night_aov',u['gmv'],u['night_orders'],'conditional ratio'),('night_active_frequency',u['night_orders'],(u['night_orders']>0).astype(float),'conditional ratio')]
  specs += [(k,u[k],None,'exploratory') for k in ['gmv','discount','delivery_fee','goods_contribution_a','rider_cost','packaging_cost','day_orders','overall_orders','refunds']]
  specs += [('allocated_margin_a',u['contribution_a'],u['night_orders'],'descriptive allocation'),('refund_rate',u['refunds'],u['gmv'],'conditional ratio'),('on_time_rate',u['ontime'],u['night_orders'],'conditional ratio')]
  metrics=[]
  for i,(label,x,den,family) in enumerate(specs):
   result=compare(x[control],x[treatment],None if den is None else den[control],None if den is None else den[treatment],seed=SEED+i)
   if label=='night_conversion':
    pooled=x.mean();se0=np.sqrt(pooled*(1-pooled)*(1/control.sum()+1/treatment.sum()))
    result['p_value']=2*stats.norm.sf(abs(result['difference']/se0))
   metrics.append(dict(metric=label,family=family,**result))
  primary=[r for r in metrics if r['family']=='primary'];running=0
  for rank,r in enumerate(sorted(primary,key=lambda x:x['p_value'])):
   running=max(running,min(1,(len(primary)-rank)*r['p_value']));r['holm_p_primary']=running
  write('core_metrics',metrics);write('confidence_intervals',metrics)
  balance=[]
  u['pre_aov']=np.divide(u['pre_gmv'],u['pre_orders'],out=np.zeros(len(rows)),where=u['pre_orders']>0)
  for k in ['signup_age','pre_orders','pre_gmv','pre_aov','pre_night','pre_day']:
   c=u[k][control];t=u[k][treatment];pooled=np.sqrt((c.var(ddof=1)+t.var(ddof=1))/2)
   balance.append(dict(characteristic=k,control=c.mean(),treatment=t.mean(),smd=(t.mean()-c.mean())/pooled if pooled else 0,p_value=stats.ttest_ind(t,c,equal_var=False).pvalue if pooled else 1))
  city_table=[]
  for city in sorted(set(u['city'])):
   c=(u['city'][control]==city).astype(float);t=(u['city'][treatment]==city).astype(float);pooled=np.sqrt((c.var(ddof=1)+t.var(ddof=1))/2)
   balance.append(dict(characteristic='city_'+city,control=c.mean(),treatment=t.mean(),smd=(t.mean()-c.mean())/pooled,p_value=stats.ttest_ind(t,c,equal_var=False).pvalue));city_table.append([c.sum(),t.sum()])
  srm=stats.chisquare([control.sum(),treatment.sum()]);city_p=stats.chi2_contingency(city_table)[1]
  write('randomization_balance',balance)
  subgroup=[];interactions=[]
  for seg,labels in [('city',u['city']),('history',np.where(u['pre_orders']>=np.median(u['pre_orders']),'higher_pre_activity','lower_pre_activity'))]:
   for outcome in ['night_orders','variable_contribution_a']:
    group_results=[]
    for label in sorted(set(labels)):
     mask=labels==label;r=compare(u[outcome][control&mask],u[outcome][treatment&mask],seed=SEED+37,reps=500)
     subgroup.append(dict(segment=seg,level=label,outcome=outcome,**r));group_results.append(r)
    weights=np.array([1/r['standard_error']**2 for r in group_results]);effects=np.array([r['difference'] for r in group_results]);avg=np.average(effects,weights=weights)
    q=sum(weights*(effects-avg)**2);interactions.append(dict(segment=seg,outcome=outcome,wald_chi2=q,df=len(effects)-1,p_value=stats.chi2.sf(q,len(effects)-1)))
  write('city_effects',[r for r in subgroup if r['segment']=='city']);write('history_effects',[r for r in subgroup if r['segment']=='history']);write('heterogeneity_tests',interactions)
  weekly=[];novelty=[]
  for k in ['night_orders','gmv','variable_contribution_a']:
   arr=np.array(con.execute(f'SELECT {k} FROM user_week ORDER BY customer_id,week').fetchall(),float).reshape(len(rows),8)
   for week in range(8):weekly.append(dict(week=week+1,metric=k,**compare(arr[control,week],arr[treatment,week],seed=SEED+week,reps=300)))
   x=np.arange(8)-3.5;slope=arr@x/(x@x)
   novelty.append(dict(metric=k,contrast='linear weekly slope treatment minus control; user clustered',**compare(slope[control],slope[treatment],reps=500)))
   late=arr[:,4:].mean(axis=1);early=arr[:,:4].mean(axis=1)
   novelty.append(dict(metric=k,contrast='late-minus-early within user treatment difference',**compare((late-early)[control],(late-early)[treatment],reps=500)))
  arr=np.array(con.execute('SELECT night_orders>0 FROM user_week ORDER BY customer_id,week').fetchall(),float).reshape(len(rows),8)
  for week in range(8):weekly.append(dict(week=week+1,metric='night_conversion',**compare(arr[control,week],arr[treatment,week],seed=SEED+week,reps=300)))
  write('weekly_novelty',weekly);write('novelty_tests',novelty)
  economics=[]
  for r in metrics:
   if r['metric'] in ['variable_contribution_a','variable_contribution_b','delivery_fee','goods_contribution_a','rider_cost','packaging_cost']:
    for pop,label in [(int(treatment.sum()),'observed treated population counterfactual control'),(len(rows),'all assigned population transportability scenario')]:
     for extra in ([0,50000,100000] if r['metric'].startswith('variable') else [0]):economics.append(dict(metric=r['metric'],population=label,users=pop,incremental_fixed_cost_assumption=extra,incremental_total=r['difference']*pop-extra,ci_low=r['ci_low']*pop-extra,ci_high=r['ci_high']*pop-extra))
  write('incremental_economics',economics)
  bymetric={r['metric']:r for r in metrics};vc=bymetric['variable_contribution_a'];freq=bymetric['night_frequency'];conv=bymetric['night_conversion']
  decision='Modify the offer; retain randomized validation before expansion' if vc['ci_low']<=0 else 'Maintain experiment and test capacity before expansion'
  matrix=[dict(question='Conversion',finding=f"Difference {conv['difference']:.6f}; p={conv['p_value']:.6g}",interpretation='ITT under randomization and no interference'),dict(question='Frequency',finding=f"Lift {freq['lift_pct']:.3f}%; p={freq['p_value']:.6g}",interpretation='Primary ITT; Holm correction reported'),dict(question='Variable economics',finding=f"Difference INR {vc['difference']:.4f}; CI [{vc['ci_low']:.4f},{vc['ci_high']:.4f}]",interpretation='Shared fixed costs excluded from incremental effect'),dict(question='Recommendation',finding=decision,interpretation='No universal-rollout forecast; test fee level and capacity; subgroup results exploratory')]
  write('decision_matrix',matrix)
  write('population',[dict(group=g,assigned=int(mask.sum()),night_active=int(sum(u['night_orders'][mask]>0)),zero_post_orders=int(sum(u['overall_orders'][mask]==0)),night_orders=int(sum(u['night_orders'][mask]))) for g,mask in [('control',control),('free_delivery',treatment)]])
  check('weekly_denominators',con.execute('SELECT count(*) FROM user_week').fetchone()[0]==8*len(rows),8*len(rows))
  check('pre_period_no_night',u['pre_night'].sum()==0,u['pre_night'].sum())
  write('validation',checks)
  summary=dict(status='PASS' if all(r['status']=='PASS' for r in checks) else 'FAIL',checks=len(checks),users=len(rows),control=int(control.sum()),treatment=int(treatment.sum()),srm_p=srm.pvalue,city_balance_p=city_p,seed=SEED,bootstrap_replicates_main=1000,elapsed_seconds=time.perf_counter()-start,decision=decision)
  (OUT/'summary.json').write_text(json.dumps(summary,indent=2))
  if summary['status']!='PASS':raise AssertionError(summary)
  return summary
