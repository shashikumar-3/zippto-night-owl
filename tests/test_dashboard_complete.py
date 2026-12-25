"""Independent dashboard regression and application checks."""
import csv,itertools,json
from pathlib import Path
import pytest
from dashboard.logic import load,filtered,kpis,exact_repeat
from src.finance import connect,load_financial_views
ROOT=Path(__file__).resolve().parents[1]

def test_independent_filters_and_repeat_unions():
 cube=load('cube.csv');cities=sorted({r['city'] for r in cube});checks=[]
 with connect() as d:
  load_financial_views(d)
  for cityset in [cities]+[[c] for c in cities]+[cities[:2],cities[1:]]:
   for weeks in [list(range(1,9)),[1],[2,4,6],[]]:
    for band in ['All','night','day']:
     for arm in ['All','control','free_delivery']:
      rows=filtered(cube,cityset,band,weeks,arm)
      params=[cityset,weeks,band,band,arm,arm]
      q="""SELECT count(*),coalesce(sum(o.gmv),0),coalesce(sum(o.refunded_gmv),0),count(*) FILTER(WHERE o.on_time),count(o.on_time),count(*) FILTER(WHERE o.hour_band='night') FROM orders o JOIN assignments a USING(customer_id) WHERE o.since_launch AND o.city IN (SELECT unnest(?)) AND o.launch_week IN (SELECT unnest(?)) AND (?='All' OR o.hour_band=?) AND (?='All' OR a.experiment_group=?)"""
      expected=d.execute(q,params).fetchone()
      for scenario in ['A','B']:
       actual=kpis(rows,scenario,[])
       for key,value in zip(['orders','gmv','refunds','ontime_orders','ontime_den','night_orders'],expected):assert abs(actual[key]-float(value))<1e-5,(key,params)
       money=d.execute("SELECT coalesce(sum(contribution_"+scenario.lower()+"),0),coalesce(sum(fixed_cost),0) FROM financial_ledger WHERE city IN (SELECT unnest(?)) AND launch_week IN (SELECT unnest(?)) AND (?='All' OR hour_band=?) AND (?='All' OR experiment_group=?)",params).fetchone()
       assert abs(actual['contribution']-float(money[0]))<1e-5
       assert abs(actual['fixed_cost']-float(money[1]))<1e-5
       if expected[0]:assert abs(actual['aov']-float(expected[1])/expected[0])<1e-7
       if expected[4]:assert abs(actual['on_time_rate']-expected[3]/expected[4])<1e-12
       checks.append(1)
  for n in range(1,5):
   for combo in itertools.combinations(cities,n):
    for arm in ['All','control','free_delivery']:
     result=exact_repeat(combo,range(1,9),'night',arm)
     expected=d.execute("SELECT count(*),count(*) FILTER(WHERE n>1) FROM (SELECT o.customer_id,count(*) n FROM orders o JOIN assignments a USING(customer_id) WHERE since_launch AND hour_band='night' AND city IN (SELECT unnest(?)) AND (?='All' OR experiment_group=?) GROUP BY 1)",[list(combo),arm,arm]).fetchone()
     assert (result['customers'],result['repeat'])==expected
 assert exact_repeat(cities,[1],'night','All') is None
 (ROOT/'outputs/validation/dashboard_reconciliation.json').write_text(json.dumps({'filter_scenario_cases':len(checks),'repeat_union_cases':45,'status':'PASS','absolute_money_tolerance':0.00001},indent=2))

def test_four_sections_filters_and_reset():
 from streamlit.testing.v1 import AppTest
 app=AppTest.from_file(str(ROOT/'streamlit_app.py'),default_timeout=30).run()
 assert not app.exception
 for section in ['Profitability Lab','Operational Diagnostics','Experiment Lab','Executive Overview']:
  next(r for r in app.radio if r.label=='Section').set_value(section).run();assert not app.exception
 app.radio(key='scenario').set_value('B').run();assert not app.exception
 app.multiselect[0].set_value(['Mumbai','Hyderabad']).run();assert not app.exception
 app.multiselect[1].set_value([1,3]).run();assert not app.exception
 app.multiselect[0].set_value([]).run();assert not app.exception
 app.button[0].click().run();assert not app.exception

def test_committed_experiment_assets_exact():
 for path in (ROOT/'dashboard/data').glob('exp_*.csv'):
  assert path.read_bytes()==(ROOT/'outputs/experiment'/path.name.removeprefix('exp_')).read_bytes()


def test_experiment_separate_filter_contract():
 from streamlit.testing.v1 import AppTest
 app=AppTest.from_file(str(ROOT/'streamlit_app.py'),default_timeout=30).run()
 next(r for r in app.radio if r.label=='Section').set_value('Experiment Lab').run()
 app.selectbox(key='exp_scope').set_value('Mumbai').run()
 app.radio(key='scenario').set_value('B').run()
 app.selectbox(key='exp_week').set_value(8).run()
 app.selectbox(key='group').set_value('free_delivery').run()
 assert not app.exception
 assert any('Both assigned arms are always retained' in x.value for x in app.info)
 app.selectbox(key='exp_scope').set_value('Global ITT').run()
 assert not app.exception
 assert any('42,000' in x.value for x in app.caption)
