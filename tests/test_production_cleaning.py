"""Synthetic rows run through the SAME transformations used for the real CSV."""
import duckdb
import pytest
from src.clean import normalize_events, build_clean_orders


def transform(rows):
    con = duckdb.connect()
    con.execute("SET TimeZone='UTC'")
    con.execute('CREATE TABLE orders_raw(order_id VARCHAR,customer_id VARCHAR,store_id VARCHAR,rider_id VARCHAR,city VARCHAR,created_at VARCHAR,source_system VARCHAR,status VARCHAR,gmv VARCHAR,discount VARCHAR,delivery_fee VARCHAR,promo_code VARCHAR,promised_minutes VARCHAR,delivered_minutes VARCHAR,is_test VARCHAR)')
    con.executemany('INSERT INTO orders_raw VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)', rows)
    normalize_events(con)
    build_clean_orders(con)
    return con


def row(id='A', amount='500', status='DELIVERED', ts='2026-09-28 00:00:00', source='app', test='false'):
    return (id,'C','S','R','Bangalore',ts,source,status,amount,'0','0',None,'10','9',test)


def test_production_duplicate_refunds_test_and_zero_user():
    rows=[row(), row(ts='2026-09-27T18:30:00Z',source='legacy_pos'),
          row(id='A-R',amount='-100',status='REFUNDED'),
          row(id='A-R',amount='-50',status='REFUNDED',ts='2026-09-28 01:00:00'),
          row(id='B',test='true'),row(id='B-R',amount='-20',status='REFUNDED',test='true')]
    with transform(rows) as con:
        assert con.execute('SELECT order_id,gmv,refunded_gmv,net_gmv,refund_transaction_count FROM cleaned_orders').fetchall()==[('A',500,150,350,2)]
        assert con.execute('SELECT count(*) FROM event_ranked WHERE event_copy_number>1').fetchone()[0]==1
        assert con.execute("SELECT count(o.order_id) FROM (VALUES ('ZERO')) a(customer_id) LEFT JOIN cleaned_orders o USING(customer_id)").fetchone()[0]==0


@pytest.mark.parametrize('utc,expected,band,launch',[
 ('2026-09-27T18:29:59Z','2026-09-27 23:59:59','day',False),
 ('2026-09-27T18:30:00Z','2026-09-28 00:00:00','night',True),
 ('2026-09-27T22:29:59Z','2026-09-28 03:59:59','night',True),
 ('2026-09-27T22:30:00Z','2026-09-28 04:00:00','day',True)])
def test_production_boundaries(utc,expected,band,launch):
    with transform([row(ts=utc,source='legacy_pos')]) as con:
        actual=con.execute('SELECT created_at_ist::VARCHAR,hour_band,since_launch FROM cleaned_orders').fetchone()
        assert actual==(expected,band,launch)


def test_refund_can_share_original_id_without_becoming_duplicate():
    with transform([row(),row(amount='-20',status='REFUNDED')]) as con:
        assert con.execute('SELECT refunded_gmv FROM cleaned_orders').fetchone()[0]==20


@pytest.mark.parametrize('rows',[
 [row(),row(amount='501')],
 [row(),row(id='A-R2',amount='-20',status='REFUNDED')],
 [row(),row(id='A-R',amount='20',status='REFUNDED')]])
def test_conflicts_and_unsupported_refunds_fail_closed(rows):
    with pytest.raises(ValueError):
        transform(rows)
