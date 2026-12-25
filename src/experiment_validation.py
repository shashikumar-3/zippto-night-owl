"""Independent aggregate and publication checks for experiment outputs."""
import csv,json
from pathlib import Path
from .config import ROOT

def run():
 out=ROOT/'outputs/experiment';checks=[]
 def check(name,ok):checks.append({'check':name,'status':'PASS' if ok else 'FAIL'})
 with (out/'core_metrics.csv').open() as f:r={x['metric']:x for x in csv.DictReader(f)}
 with (ROOT/'outputs/answers/q12.csv').open() as f:q={x['experiment_group']:x for x in csv.DictReader(f)}
 for g,col in [('control','control'),('free_delivery','treatment')]:
  check('q12_'+g,abs(float(r['night_frequency'][col])-float(q[g]['orders_per_assigned_user']))<1e-12)
 with (out/'weekly_novelty.csv').open() as f:w=list(csv.DictReader(f))
 for col in ['control','treatment']:
  check('weekly_frequency_'+col,abs(sum(float(x[col]) for x in w if x['metric']=='night_orders')-float(r['night_frequency'][col]))<1e-12)
  check('weekly_finance_'+col,abs(sum(float(x[col]) for x in w if x['metric']=='variable_contribution_a')-float(r['variable_contribution_a'][col]))<1e-8)
 for p in out.glob('*.csv'):
  with p.open() as f:header=next(csv.reader(f))
  check('privacy_'+p.name,not set(header)&{'customer_id','order_id','signup_date'})
 result={'status':'PASS' if all(x['status']=='PASS' for x in checks) else 'FAIL','checks':checks}
 (out/'independent_validation.json').write_text(json.dumps(result,indent=2))
 if result['status']!='PASS':raise AssertionError(result)
 return result
