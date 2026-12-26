"""KPI calculations over privacy-safe aggregate cubes."""
import csv
from pathlib import Path
import streamlit as st
DATA=Path(__file__).resolve().parent/'data'
@st.cache_data
def load(name):
 with (DATA/name).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def scenario_col(scenario,base):return base+('_b' if str(scenario).startswith('B') else '_a')
def filtered(cube,city='All',band='All',weeks=None,group='All'):
 weeks=set(range(1,9)) if weeks is None else set(weeks)
 cities=None if city=='All' else ([city] if isinstance(city,str) else city)
 return [r for r in cube if (cities is None or r['city'] in cities) and (band=='All' or r['hour_band']==band) and int(r['launch_week']) in weeks and (group=='All' or r['experiment_group']==group)]
def kpis(rows,scenario='A',repeat_cube=None):
 s='b' if str(scenario).startswith('B') else 'a'
 def total(k):return sum(float(r.get(k,0) or 0) for r in rows)
 n=total('orders');night=total('orders') if rows and all(r['hour_band']=='night' for r in rows) else sum(float(r['orders']) for r in rows if r['hour_band']=='night')
 x={'orders':n,'gmv':total('gmv'),'refunds':total('refunds'),'net_gmv':total('gmv')-total('refunds'),'aov':total('gmv')/n if n else None,'contribution':total('contribution_'+s),'contribution_per_order':total('contribution_'+s)/n if n else None,'ontime_orders':total('ontime_orders'),'ontime_den':total('ontime_den'),'on_time_rate':total('ontime_orders')/total('ontime_den') if total('ontime_den') else None,'refund_rate':total('refunds')/total('gmv') if total('gmv') else None,'night_orders':sum(float(r['orders']) for r in rows if r['hour_band']=='night'),'night_share':sum(float(r['orders']) for r in rows if r['hour_band']=='night')/n if n else None,'fixed_cost':total('fixed_cost')}
 x['city_rows']=[{'city':c,'contribution_'+s:sum(float(r['contribution_'+s]) for r in rows if r['city']==c)} for c in sorted(set(r['city'] for r in rows))]
 groups=set(r['experiment_group'] for r in rows);cities=set(r['city'] for r in rows);weeks={int(r['launch_week']) for r in rows};bands=set(r['hour_band'] for r in rows)
 rc=repeat_cube if repeat_cube is not None else load('repeat_cube.csv')
 valid=(bands=={'night'} and weeks==set(range(1,9)))
 rr=[r for r in rc if r['city'] in cities and r['experiment_group'] in groups]
 denom=sum(int(r['night_customers']) for r in rr);num=sum(int(r['repeat_customers']) for r in rr)
 x.update(repeat_customers=num if valid else None,night_customers=denom if valid else None,repeat_pct=(100*num/denom if valid and denom else None),repeat_note=('Exact distinct users in selected city/arm cells.' if valid else 'Unavailable: exact night-repeat counts support the full 8-week window and night or all-band scope. Day-only and partial-week scopes are not published.'))
 x['waterfall']=[{'component':'Goods contribution','INR':total('goods_'+s)},{'component':'Delivery fees','INR':total('delivery_fees')},{'component':'Rider expense','INR':-total('rider_cost')},{'component':'Packaging','INR':-total('packaging_cost')},{'component':'Allocated store expense','INR':-total('fixed_cost')},{'component':'Contribution','INR':x['contribution']}]
 return x


def exact_repeat(cities,weeks,band,group):
 # Repeat is specifically a night-order metric. An All-band selection still
 # supports it because the published distinct-customer cube is night-only.
 if band not in ('night','All') or set(weeks)!=set(range(1,9)) or not cities:return None
 key='|'.join(sorted(cities))
 rows=[r for r in load('repeat_combinations.csv') if r['cities']==key and r['experiment_group']==group]
 if not rows:return None
 r=rows[0];n=int(r['night_customers']);return dict(customers=n,repeat=int(r['repeat_customers']),rate=int(r['repeat_customers'])/n if n else None)

def grouped(rows,key,scenario):
 return [dict(segment=x,**kpis([r for r in rows if r[key]==x],scenario,[])) for x in sorted({r[key] for r in rows})]
