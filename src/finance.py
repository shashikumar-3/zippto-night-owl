"""Canonical financial ledger: delivered orders plus explicit empty store-night costs.

All money is Decimal in DuckDB. Shared fixed-cost allocations reconcile to the
calendar but are reporting conventions, never causal experiment costs.
"""
import csv
import json
import time
from decimal import Decimal
from pathlib import Path
import duckdb
from .config import ROOT, SOURCE_DIR, DATA_DIR, TEMP_DIR, AUDIT_DIR

OUT = ROOT / 'outputs' / 'finance'
PROCESSED = DATA_DIR / 'processed'


def connect():
    con = duckdb.connect()
    con.execute("SET memory_limit='512MB'")
    con.execute('SET threads=1')
    con.execute(f"SET temp_directory='{TEMP_DIR.as_posix()}'")
    for name, filename in [('orders','cleaned_delivered_orders'),('stores','stores'),
                           ('assignments','experiment_assignment'),('rider_costs','cost_rider_by_hour')]:
        con.execute(f"CREATE VIEW {name} AS SELECT * FROM read_parquet('{(PROCESSED / (filename+'.parquet')).as_posix()}')")
    return con


def export(con, query, path):
    con.execute(f"COPY ({query}) TO '{path.as_posix()}' (HEADER)")


def load_financial_views(con):
    for name in ['financial_ledger','store_nights']:
        con.execute(f"CREATE VIEW {name} AS SELECT * FROM read_parquet('{(PROCESSED / (name+'.parquet')).as_posix()}')")
    con.execute(f"CREATE VIEW cleaning_audit AS SELECT * FROM read_json('{(AUDIT_DIR/'cleaning_summary.json').as_posix()}', columns={{'duplicate_order_rows_removed':'BIGINT','raw_utc_timestamp_rows':'BIGINT'}})")


def allocate_ledger(con, rate):
    """Allocate every store-night exactly, including explicit empty-night rows."""
    # Round each share to 12 decimals; last order absorbs the residual exactly.
    con.execute(f"""CREATE TABLE ledger_base AS
      WITH shares AS (SELECT *, CASE WHEN store_night_orders>0 THEN
        (store_night_cost/store_night_orders)::DECIMAL(24,12) ELSE 0::DECIMAL(24,12) END share FROM priced)
      SELECT 'order' entry_type,order_id,store_id,city,order_date_ist,hour_ist,hour_band,launch_week,experiment_group,
        1::BIGINT order_count,gmv,refunds,discount,delivery_fee,rider_cost,packaging_cost,
        CASE WHEN allocation_position=store_night_orders AND store_night_orders>0
          THEN store_night_cost-share*(store_night_orders-1) ELSE share END fixed_cost
      FROM shares
      UNION ALL
      SELECT 'zero_order_fixed_cost',NULL,s.store_id,s.city,s.night_date,h.hour,'night',s.launch_week,
        'unattributed',0,0,0,0,0,0,0,(s.fixed_cost/4)::DECIMAL(24,12)
      FROM store_nights s CROSS JOIN range(4) h(hour) WHERE s.order_count=0""")
    con.execute(f"""CREATE TABLE financial_ledger AS
      SELECT *,gmv-refunds net_gmv,
        {rate}*(gmv-discount) goods_contribution_a,
        {rate}*(gmv-discount-refunds) goods_contribution_b,
        {rate}*(gmv-discount)+delivery_fee-rider_cost-packaging_cost variable_contribution_a,
        {rate}*(gmv-discount-refunds)+delivery_fee-rider_cost-packaging_cost variable_contribution_b,
        {rate}*(gmv-discount)+delivery_fee-rider_cost-packaging_cost-fixed_cost contribution_a,
        {rate}*(gmv-discount-refunds)+delivery_fee-rider_cost-packaging_cost-fixed_cost contribution_b
      FROM ledger_base""")


def run():
    start=time.perf_counter(); OUT.mkdir(parents=True,exist_ok=True)
    cost=json.loads((SOURCE_DIR/'cost_sheet.json').read_text(),parse_float=Decimal)
    rate=cost['gross_margin_on_goods']; packaging=cost['packaging_cost_per_order']; fixed=cost['night_store_cost_per_store_per_night_inr']
    with connect() as con:
        # README defines 16 weeks starting August 3: final calendar date November 22.
        # Check observed cleaned dates against that inclusive, complete-week horizon.
        first,last=con.execute('SELECT min(order_date_ist), max(order_date_ist) FROM orders').fetchone()
        assert str(first)=='2026-08-03' and str(last)=='2026-11-22', (first,last)
        assert con.execute("SELECT count(*) FROM orders o JOIN stores s USING(store_id) WHERE o.since_launch AND o.hour_band='night' AND NOT s.night_enabled::BOOLEAN").fetchone()[0]==0
        con.execute(f"""CREATE TABLE store_nights AS
          WITH calendar AS (SELECT d::DATE night_date FROM generate_series(DATE '2026-09-28', DATE '{last}', INTERVAL 1 DAY) t(d)),
          counts AS (SELECT store_id,order_date_ist,count(*) order_count FROM orders WHERE since_launch AND hour_band='night' GROUP BY 1,2)
          SELECT s.store_id,s.city,c.night_date,
            (date_diff('day',DATE '2026-09-28',c.night_date)//7+1)::INTEGER launch_week,
            coalesce(n.order_count,0)::BIGINT order_count,{fixed}::DECIMAL(18,2) fixed_cost
          FROM stores s CROSS JOIN calendar c LEFT JOIN counts n ON s.store_id=n.store_id AND c.night_date=n.order_date_ist
          WHERE s.night_enabled::BOOLEAN""")
        assert con.execute('SELECT count(*)-count(DISTINCT (store_id,night_date)) FROM store_nights').fetchone()[0]==0
        con.execute(f"""CREATE TABLE priced AS
          SELECT o.order_id,o.store_id,o.city,o.order_date_ist,o.hour_ist,o.hour_band,o.launch_week,a.experiment_group,
            o.gmv::DECIMAL(18,2) gmv,o.refunded_gmv::DECIMAL(18,2) refunds,o.discount::DECIMAL(18,2) discount,
            o.delivery_fee::DECIMAL(18,2) delivery_fee,r.rider_cost_per_order::DECIMAL(18,2) rider_cost,
            {packaging}::DECIMAL(18,2) packaging_cost,
            coalesce(s.fixed_cost,0)::DECIMAL(18,2) store_night_cost,
            coalesce(s.order_count,0) store_night_orders,
            row_number() OVER(PARTITION BY o.store_id,o.order_date_ist,o.hour_band ORDER BY o.order_id) allocation_position
          FROM orders o JOIN assignments a USING(customer_id) JOIN rider_costs r ON o.hour_ist=r.hour::INTEGER
          LEFT JOIN store_nights s ON o.store_id=s.store_id AND o.order_date_ist=s.night_date AND o.hour_band='night'
          WHERE o.since_launch""")
        assert con.execute('SELECT count(*) FROM priced').fetchone()[0]==con.execute('SELECT count(*) FROM orders WHERE since_launch').fetchone()[0]
        allocate_ledger(con, rate)
        for name in ['financial_ledger','store_nights']:
            con.execute(f"COPY {name} TO '{(PROCESSED/(name+'.parquet')).as_posix()}' (FORMAT PARQUET, COMPRESSION ZSTD)")
        fields=['gmv','refunds','net_gmv','discount','goods_contribution_a','goods_contribution_b','delivery_fee','rider_cost','packaging_cost','fixed_cost','variable_contribution_a','variable_contribution_b','contribution_a','contribution_b']
        totals=','.join(f'sum({f}) AS {f}' for f in fields)
        per_order=','.join(f'sum({f})/nullif(sum(order_count),0) AS {f}_per_order' for f in fields)
        for name,dims in [('band','hour_band'),('city','city,hour_band'),('hour','hour_ist,hour_band'),('week','launch_week,hour_band'),('experiment','experiment_group,hour_band'),('store_night','store_id,city,order_date_ist')]:
            where="WHERE hour_band='night'" if name=='store_night' else ''
            export(con,f'SELECT {dims},sum(order_count) orders,{totals},{per_order} FROM financial_ledger {where} GROUP BY {dims} ORDER BY {dims}',OUT/f'waterfall_{name}.csv')
        export(con,"""SELECT city,sum(order_count) observed_orders,sum(fixed_cost) fixed_cost,
          sum(variable_contribution_a)/sum(order_count) variable_contribution_per_order_a,
          sum(variable_contribution_b)/sum(order_count) variable_contribution_per_order_b,
          CASE WHEN sum(variable_contribution_a)>0 THEN ceil(sum(fixed_cost)/(sum(variable_contribution_a)/sum(order_count))) END break_even_orders_a,
          CASE WHEN sum(variable_contribution_b)>0 THEN ceil(sum(fixed_cost)/(sum(variable_contribution_b)/sum(order_count))) END break_even_orders_b
          FROM financial_ledger WHERE hour_band='night' GROUP BY city ORDER BY city""",OUT/'break_even.csv')
        for name,dims in [('city','city'),('hour','hour_ist'),('store_night','store_id,city,order_date_ist')]:
            export(con,f"""WITH grouped AS (SELECT {dims},sum(contribution_a) contribution_a,sum(contribution_b) contribution_b FROM financial_ledger WHERE hour_band='night' GROUP BY {dims})
            SELECT *, greatest(-contribution_a,0) gross_loss_a,
              100*greatest(-contribution_a,0)/nullif(sum(greatest(-contribution_a,0)) OVER(),0) share_of_gross_losses_pct_a,
              greatest(-contribution_b,0) gross_loss_b,
              100*greatest(-contribution_b,0)/nullif(sum(greatest(-contribution_b,0)) OVER(),0) share_of_gross_losses_pct_b
            FROM grouped ORDER BY contribution_a""",OUT/f'concentration_{name}.csv')
        export(con,"SELECT city,hour_band,sum(order_count) orders,sum(contribution_a) contribution_a,sum(contribution_b) contribution_b,sum(contribution_a-contribution_b) refund_sensitivity_inr,sum(contribution_a-contribution_b)/sum(order_count) sensitivity_per_order FROM financial_ledger GROUP BY 1,2 ORDER BY 1,2",OUT/'refund_sensitivity.csv')
        schemas={}
        for name in ['financial_ledger','store_nights']:
            schemas[name]={'row_count':con.execute(f'SELECT count(*) FROM {name}').fetchone()[0],
                'columns':[{'name':r[0],'type':r[1]} for r in con.execute(f'DESCRIBE {name}').fetchall()]}
        (OUT/'schema_manifest.json').write_text(json.dumps(schemas,indent=2))
        export(con,"SELECT city,count(*) store_nights,count(*) FILTER(WHERE order_count=0) zero_order_store_nights,sum(fixed_cost) total_cost,sum(CASE WHEN order_count=0 THEN fixed_cost ELSE 0 END) unattributable_cost,100.0*count(*) FILTER(WHERE order_count=0)/count(*) zero_order_cost_pct FROM store_nights GROUP BY city ORDER BY city",OUT/'zero_order_exposure.csv')
        n,z,total,empty=con.execute('SELECT count(*),count(*) FILTER(WHERE order_count=0),sum(fixed_cost),sum(CASE WHEN order_count=0 THEN fixed_cost ELSE 0 END) FROM store_nights').fetchone()
        summary={'observation_start':str(first),'observation_end':str(last),'launch':'2026-09-28','night_enabled_stores':con.execute('SELECT count(*) FROM stores WHERE night_enabled::BOOLEAN').fetchone()[0],
          'nights':56,'store_nights':n,'zero_order_store_nights':z,'total_fixed_cost':str(total),'unattributable_fixed_cost':str(empty),
          'allocated_fixed_cost':str(total-empty),'primary_scenario':'A: literal supplied formula','alternative_scenario':'B: goods base reduced by refunds',
          'elapsed_seconds':round(time.perf_counter()-start,3),'memory_limit':'512MB','threads':1}
        (OUT/'summary.json').write_text(json.dumps(summary,indent=2))
        return summary
