from decimal import Decimal
import duckdb
from src.finance import allocate_ledger


def test_production_fixed_cost_allocation_including_empty_night():
    with duckdb.connect() as con:
        con.execute("CREATE TABLE store_nights AS SELECT 'EMPTY' store_id,'Mumbai' city,DATE '2026-09-28' night_date,1 launch_week,0 order_count,2300::DECIMAL(18,2) fixed_cost")
        con.execute("""CREATE TABLE priced AS SELECT 'O'||i::VARCHAR order_id,'ACTIVE' store_id,'Mumbai' city,
          DATE '2026-09-28' order_date_ist, i::INTEGER hour_ist,'night' hour_band,1 launch_week,'control' experiment_group,
          500::DECIMAL(18,2) gmv,20::DECIMAL(18,2) refunds,10::DECIMAL(18,2) discount,
          0::DECIMAL(18,2) delivery_fee,58::DECIMAL(18,2) rider_cost,7::DECIMAL(18,2) packaging_cost,
          2300::DECIMAL(18,2) store_night_cost,3 store_night_orders,i+1 allocation_position FROM range(3) t(i)""")
        allocate_ledger(con, Decimal('.22'))
        assert con.execute('SELECT sum(order_count),sum(fixed_cost) FROM financial_ledger').fetchone()==(3,Decimal('4600'))
        assert con.execute("SELECT count(*),sum(fixed_cost) FROM financial_ledger WHERE entry_type='zero_order_fixed_cost'").fetchone()==(4,Decimal('2300'))
        assert con.execute("SELECT sum(fixed_cost) FROM financial_ledger WHERE entry_type='order'").fetchone()[0]==Decimal('2300')
        assert con.execute('SELECT sum(contribution_a)-sum(contribution_b) FROM financial_ledger').fetchone()[0]==Decimal('13.20')
        assert con.execute('SELECT sum(contribution_a) FROM financial_ledger').fetchone()[0]==Decimal('-4471.60')
