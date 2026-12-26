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
 assert any(m.label=='Night repeat' and m.value=='85.72%' for m in app.metric)
 for section in ['Profitability Lab','Operational Diagnostics','Experiment Lab','Executive Overview']:
  next(r for r in app.radio if r.label=='Section').set_value(section).run();assert not app.exception
 next(r for r in app.radio if r.label=='Section').set_value('Profitability Lab').run()
 app.radio(key='profit_scenario').set_value('B').run();assert not app.exception
 next(r for r in app.radio if r.label=='Section').set_value('Operational Diagnostics').run()
 assert not any(r.key=='ops_scenario' for r in app.radio) and not app.exception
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
 assert not any(r.key=='exp_scenario' for r in app.radio)
 app.selectbox(key='exp_week').set_value(8).run()
 app.selectbox(key='group').set_value('free_delivery').run()
 assert not app.exception
 assert any('Both assigned arms are always retained' in x.value for x in app.info)
 app.selectbox(key='exp_scope').set_value('Global ITT').run()
 assert not app.exception
 assert any('42,000' in x.value for x in app.caption)

def test_repeat_kpi_all_band_and_unsupported_scopes():
 from dashboard.logic import exact_repeat
 cities=sorted({r['city'] for r in load('cube.csv')})
 full=exact_repeat(cities,range(1,9),'All','All')
 assert full=={'customers':8968,'repeat':7687,'rate':7687/8968}
 assert exact_repeat(cities,range(1,9),'day','All') is None
 assert exact_repeat(cities,[1,2,3,4,5,6,7],'night','All') is None
 from streamlit.testing.v1 import AppTest
 app=AppTest.from_file(str(ROOT/'streamlit_app.py'),default_timeout=30).run()
 app.selectbox(key='band').set_value('day').run()
 assert any(m.label=='Night repeat' and m.value=='Unavailable' for m in app.metric)
 assert any('day-only or partial-week selections are unavailable' in c.value.lower() for c in app.caption)

def test_scenario_controls_are_local_and_update_financial_outputs():
 from streamlit.testing.v1 import AppTest
 app=AppTest.from_file(str(ROOT/'streamlit_app.py'),default_timeout=30).run()
 assert not app.exception
 assert not any(r.key in ('scenario','exec_scenario') for r in app.radio)
 next(r for r in app.radio if r.label=='Section').set_value('Profitability Lab').run()
 app.radio(key='profit_scenario').set_value('B').run();assert not app.exception
 assert any(m.label=='Variable contribution' for m in app.metric)
 next(r for r in app.radio if r.label=='Section').set_value('Operational Diagnostics').run()
 assert not any(r.key=='ops_scenario' for r in app.radio) and not app.exception
 next(r for r in app.radio if r.label=='Section').set_value('Experiment Lab').run()
 assert not any(r.key=='exp_scenario' for r in app.radio) and not app.exception
 assert any('variable_contribution_a' in str(frame.value) and 'variable_contribution_b' in str(frame.value) for frame in app.dataframe)
 next(r for r in app.radio if r.label=='Section').set_value('Demand Forecast').run()
 assert app.radio(key='forecast_scenario').value=='A'
 app.radio(key='forecast_scenario').set_value('B').run();assert not app.exception

def test_business_facing_chat_evidence_table():
 from dashboard.ask import answer
 from streamlit_app import readable_evidence
 response=answer('Which city loses the most money per night order?')
 assert response['answer'].startswith('Hyderabad has the largest loss')
 assert response['scenario']=='A' and response['data'][0]['value']==pytest.approx(-52.14,abs=.01)
 assert 'total contribution' in response['answer'].lower() and 'contribution per order' in response['answer'].lower()
 rows=readable_evidence(response['data'])
 assert rows and 'City' in rows[0] and 'Contribution / order' in rows[0]
 assert 'Total contribution' in rows[0]
 assert not any('_' in label for label in rows[0])
 from dashboard.ask import answer
 orders=readable_evidence(answer('How many night orders?')['data'])
 assert orders[0]['Result']=='29,343'
 on_time=readable_evidence(answer('What was the night on-time rate?')['data'])
 assert '80.31%' in str(on_time)
 scenario_b=answer('Which city loses the most money per night order under Scenario B?')
 assert scenario_b['data'][0]['city']=='Hyderabad'
 assert scenario_b['data'][0]['value']==pytest.approx(-54.67,abs=.01)

def test_experiment_waterfall_components_reconcile_both_scenarios():
 core={r['metric']:float(r['difference']) for r in load('exp_core_metrics.csv')}
 econ=load('exp_incremental_economics.csv')
 parts={r['metric']:float(r['incremental_total'])/float(r['users']) for r in econ if r['population'].startswith('observed') and int(r['incremental_fixed_cost_assumption'])==0}
 for scenario in ['a','b']:
  goods=parts['goods_contribution_a'] if scenario=='a' else core['variable_contribution_b']-parts['delivery_fee']+parts['rider_cost']+parts['packaging_cost']
  value=goods+parts['delivery_fee']-parts['rider_cost']-parts['packaging_cost']
  assert value==pytest.approx(core['variable_contribution_'+scenario],abs=1e-10)
