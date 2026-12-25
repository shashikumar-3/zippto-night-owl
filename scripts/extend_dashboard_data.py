"""Extend the existing public aggregates without changing canonical calculations."""
import sys,csv,json,itertools,shutil
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.finance import connect,load_financial_views
R=Path(__file__).resolve().parents[1];A=R/'dashboard/data';A.mkdir(exist_ok=True)
with connect() as d:
 load_financial_views(d)
 d.execute('CREATE VIEW joined AS SELECT f.*,o.customer_id,o.on_time FROM financial_ledger f LEFT JOIN orders o USING(order_id)')
 fields={'orders':'order_count','gmv':'gmv','refunds':'refunds','discounts':'discount','delivery_fees':'delivery_fee','rider_cost':'rider_cost','packaging_cost':'packaging_cost','goods_a':'goods_contribution_a','goods_b':'goods_contribution_b','variable_a':'variable_contribution_a','variable_b':'variable_contribution_b','fixed_cost':'fixed_cost','contribution_a':'contribution_a','contribution_b':'contribution_b'}
 sums=','.join(f'sum({v}) {k}' for k,v in fields.items())
 for name,dims in [('cube','city,hour_band,launch_week,experiment_group'),('hour_cube','city,hour_band,launch_week,experiment_group,hour_ist')]:
  d.execute(f"COPY (SELECT {dims},{sums},count(on_time) ontime_den,count(*) FILTER(WHERE on_time) ontime_orders FROM joined GROUP BY {dims} ORDER BY {dims}) TO '{(A/(name+'.csv')).as_posix()}' (HEADER)")
 cities=[x[0] for x in d.execute('SELECT DISTINCT city FROM orders ORDER BY city').fetchall()]
 overlap=d.execute('SELECT count(*) FROM (SELECT customer_id FROM orders GROUP BY 1 HAVING count(DISTINCT city)>1)').fetchone()[0]
 repeats=[]
 for size in range(1,5):
  for combo in itertools.combinations(cities,size):
   for group in ['All','control','free_delivery']:
    n,r=d.execute('''SELECT count(*),count(*) FILTER(WHERE n>=2) FROM (SELECT o.customer_id,count(*) n FROM orders o JOIN assignments a USING(customer_id) WHERE o.since_launch AND o.hour_band='night' AND o.city IN (SELECT unnest(?)) AND (?='All' OR a.experiment_group=?) GROUP BY 1)''',[list(combo),group,group]).fetchone()
    repeats.append(dict(cities='|'.join(combo),experiment_group=group,night_customers=n,repeat_customers=r))
 with (A/'repeat_combinations.csv').open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=repeats[0]);w.writeheader();w.writerows(repeats)
 # Distributions have no store or date keys; each bin contains a count of store-nights.
 d.execute('CREATE TABLE sn AS SELECT store_id,city,order_date_ist,sum(order_count) orders,sum(contribution_a) a,sum(contribution_b) b FROM financial_ledger WHERE hour_band=\'night\' GROUP BY 1,2,3')
 d.execute(f"COPY (SELECT city,count(*) store_nights,count(*) FILTER(WHERE orders=0) empty_nights,count(*) FILTER(WHERE a<0) losing_a,count(*) FILTER(WHERE b<0) losing_b,sum(a) contribution_a,sum(b) contribution_b FROM sn GROUP BY 1) TO '{(A/'store_summary.csv').as_posix()}' (HEADER)")
 for scenario in ['a','b']:
  d.execute(f"COPY (SELECT city,floor({scenario}/500)*500 bin_lower,count(*) store_nights FROM sn GROUP BY 1,2) TO '{(A/('distribution_'+scenario+'.csv')).as_posix()}' (HEADER)")
 canonical=d.execute('SELECT hour_band,count(*) orders,sum(gmv) gmv,sum(refunded_gmv) refunds,sum(discount) discounts,count(*) FILTER(WHERE on_time) ontime,count(on_time) eligible FROM orders WHERE since_launch GROUP BY 1').fetchall()
 audit={'customers_in_multiple_cities':overlap,'canonical_band_totals':canonical,'repeat_combinations':len(repeats),'fixed_cost':str(d.execute('SELECT sum(fixed_cost) FROM financial_ledger').fetchone()[0])}
(R/'outputs/validation/dashboard_canonical.json').write_text(json.dumps(audit,indent=2,default=str))
for name in ['core_metrics','weekly_novelty','city_effects','novelty_tests','heterogeneity_tests','incremental_economics','population','randomization_balance','decision_matrix']:
 shutil.copyfile(R/'outputs/experiment'/f'{name}.csv',A/f'exp_{name}.csv')
(A/'manifest.json').write_text(json.dumps({'grain':'city/band/week/arm; hourly counterpart; exact 15 city-union repeat queries per arm','privacy':'no individual identifiers or histories; city-date diagnostic only >=5 orders; store distributions have no store/date linkage','files':{p.name:p.stat().st_size for p in A.glob('*.csv')}},indent=2))
