import csv,json,re
from pathlib import Path
import duckdb
from dashboard.logic import filtered,kpis
from scripts.export_dashboard_data import R,A

def read(n):
 with (A/n).open(newline='',encoding='utf-8-sig') as f:return list(csv.DictReader(f))

def test_export_reconciles_canonical():
 cube=read('cube.csv');k=kpis(cube,'A')
 with duckdb.connect() as d:
  d.execute("SET memory_limit='512MB'");d.execute('SET threads=1')
  p=(R/'data/processed/cleaned_delivered_orders.parquet').as_posix()
  expected=d.execute(f"select count(*),sum(gmv),sum(refunded_gmv),sum(on_time::int),count(on_time) from read_parquet('{p}') where since_launch").fetchone()
 assert k['orders']==expected[0] and abs(k['gmv']-expected[1])<1e-6 and abs(k['refunds']-expected[2])<1e-6
 assert k['ontime_orders']==expected[3] and k['ontime_den']==expected[4]
 assert abs(kpis(cube,'B')['contribution']-sum(float(r['contribution_b']) for r in cube))<1e-7

def test_filter_kpis_are_weighted_and_empty_safe():
 cube=read('cube.csv')
 for city in ['All','Bengaluru']:
  for band in ['All','night','day']:
   rows=filtered(cube,city,band,[1,2,3],'free_delivery');k=kpis(rows,'A')
   assert k['orders']==sum(float(r['orders']) for r in rows)
   assert k['aov']==(sum(float(r['gmv']) for r in rows)/k['orders'] if k['orders'] else None)
 assert kpis([])['orders']==0 and kpis([])['aov'] is None

def test_repeat_exact_supported_filters():
 cube=read('cube.csv');rep=read('repeat_cube.csv')
 allnight=filtered(cube,'All','night',range(1,9),'All');k=kpis(allnight,'A',rep)
 assert (k['night_customers'],k['repeat_customers'])==(8968,7687)
 city=kpis(filtered(cube,'Mumbai','night',range(1,9),'All'),'A',rep)
 assert city['repeat_customers']==sum(int(r['repeat_customers']) for r in rep if r['city']=='Mumbai')
 assert kpis(filtered(cube,'All','night',[1],'All'),'A',rep)['repeat_pct'] is None
 assert kpis(filtered(cube,'All','day',range(1,9),'All'),'A',rep)['repeat_pct'] is None

def test_cube_no_identifiers_and_privacy_scan():
 for p in A.iterdir():
  if p.suffix.lower() not in ['.csv','.json']:continue
  text=p.read_text(encoding='utf-8-sig')
  assert not re.search(r'\b(?:C|O)\d{6}\b|customer_id|order_id|BEGIN PRIVATE KEY|gh[pousr]_',text,re.I),p
