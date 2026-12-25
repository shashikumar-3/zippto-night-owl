"""Public dashboard aggregate export; no person or transaction identifiers."""
import json,shutil
from pathlib import Path
import duckdb
R=Path(__file__).resolve().parents[1]; A=R/'dashboard/data'; A.mkdir(parents=True,exist_ok=True); P=R/'data/processed'
d=duckdb.connect();d.execute("SET memory_limit='512MB'");d.execute('SET threads=1')
def path(n):return (P/n).as_posix()
o=path('cleaned_delivered_orders.parquet');f=path('financial_ledger.parquet');u=path('experiment_users.parquet');w=path('experiment_user_week.parquet')
# Cube is additive at all supported dashboard filter dimensions.
d.execute(f"COPY (SELECT o.city,o.hour_band,o.launch_week,a.experiment_group,count(*) orders,sum(o.gmv) gmv,sum(o.refunded_gmv) refunds,sum(o.discount) discounts,sum(o.delivery_fee) delivery_fees,count(o.on_time) ontime_den,count(*) FILTER(WHERE o.on_time) ontime_orders,sum(f.rider_cost) rider_cost,sum(f.packaging_cost) packaging_cost,sum(f.goods_contribution_a) goods_a,sum(f.goods_contribution_b) goods_b,sum(f.variable_contribution_a) variable_a,sum(f.variable_contribution_b) variable_b,sum(f.fixed_cost) fixed_cost,sum(f.contribution_a) contribution_a,sum(f.contribution_b) contribution_b FROM read_parquet('{o}') o JOIN read_parquet('{f}') f ON f.order_id=o.order_id AND f.entry_type='order' JOIN read_parquet('{P/'experiment_assignment.parquet'}') a USING(customer_id) WHERE o.since_launch GROUP BY ALL ORDER BY 1,2,3,4) TO '{(A/'cube.csv').as_posix()}' (HEADER)")
# Exact unique-user counts from assigned-user aggregate, disjoint by city and group.
d.execute(f"COPY (SELECT city,experiment_group,count(*) FILTER(WHERE night_orders>0) night_customers,count(*) FILTER(WHERE night_orders>=2) repeat_customers FROM read_parquet('{u}') GROUP BY 1,2) TO '{(A/'repeat_cube.csv').as_posix()}' (HEADER)")
d.execute(f"COPY (SELECT city,experiment_group,week,count(DISTINCT b.customer_id) assigned_users,sum(x.night_orders) night_orders,sum(x.gmv) night_gmv,sum(x.variable_contribution_a) variable_a,sum(x.variable_contribution_b) variable_b FROM read_parquet('{w}') x JOIN read_parquet('{u}') b USING(customer_id,experiment_group) GROUP BY 1,2,3) TO '{(A/'experiment_weekly.csv').as_posix()}' (HEADER)")
# Store-level ids are withheld; publish only city/day totals with >=5 night orders.
d.execute(f"COPY (SELECT city,order_date_ist,sum(contribution_a) contribution_a,sum(contribution_b) contribution_b,sum(order_count) orders FROM read_parquet('{f}') WHERE hour_band='night' AND entry_type='order' GROUP BY 1,2 HAVING sum(order_count)>=5) TO '{(A/'store_nights.csv').as_posix()}' (HEADER)")
for n in ['break_even','waterfall_hour']:shutil.copyfile(R/'outputs/finance'/f'{n}.csv',A/f'{n}.csv')
(A/'manifest.json').write_text(json.dumps({'privacy':'aggregates only, no customer/order ids','grain':'city x band x week x assignment; repeat cube city x assignment','suppression':'city-night-date only where at least 5 orders','files':{p.name:p.stat().st_size for p in A.glob('*.csv')}},indent=2))


# Complete the hourly, exact-union repeat and frozen experiment assets.
import runpy
runpy.run_path(str(R/"scripts/extend_dashboard_data.py"))
