import csv
from pathlib import Path
import pytest
from src.finance import connect, load_financial_views

ROOT=Path(__file__).resolve().parents[1]
def read(name):
    with (ROOT/'outputs/daytime'/name).open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))

def test_daytime_independent_financial_and_count_reconciliation():
    rows=read('daytime_cohorts.csv')
    with connect() as d:
        load_financial_views(d)
        for period,since in [('pre_launch_day',False),('post_launch_day',True)]:
            selected=[r for r in rows if r['city']=='All' and r['period']==period]
            n,g=d.execute("SELECT count(*),sum(gmv) FROM orders WHERE hour_band='day' AND since_launch=?",[since]).fetchone()
            assert sum(int(r['daytime_orders']) for r in selected)==n
            assert sum(float(r['daytime_gmv']) for r in selected)==pytest.approx(float(g),abs=.02)
            assert sum(int(r['assigned_users']) for r in selected)==d.execute('SELECT count(*) FROM assignments').fetchone()[0]
            for r in selected:
                assert float(r['day_orders_per_assigned_user'])==pytest.approx(int(r['daytime_orders'])/int(r['assigned_users']),abs=1e-6)
        post=[r for r in rows if r['city']=='All' and r['period']=='post_launch_day']
        for scenario in ['a','b']:
            expected=d.execute(f"SELECT sum(contribution_{scenario}) FROM financial_ledger WHERE hour_band='day'").fetchone()[0]
            assert sum(float(r[f'daytime_variable_contribution_{scenario}']) for r in post)==pytest.approx(float(expected),abs=1e-6)
    for r in [r for r in rows if r['city']=='All']:
        parts=[x for x in rows if x['city']!='All' and x['period']==r['period'] and x['cohort']==r['cohort']]
        for metric in ['assigned_users','daytime_orders','daytime_active_users','repeat_day_customers']:
            assert sum(int(x[metric]) for x in parts)==int(r[metric])

def test_retention_is_baseline_intersection_and_zeros_preserved():
    rows=read('retention.csv')
    with connect() as d:
        before={x[0] for x in d.execute("SELECT DISTINCT customer_id FROM orders WHERE NOT since_launch AND hour_band='day'").fetchall()}
        after={x[0] for x in d.execute("SELECT DISTINCT customer_id FROM orders WHERE since_launch AND hour_band='day'").fetchall()}
        night={x[0] for x in d.execute("SELECT DISTINCT customer_id FROM orders WHERE since_launch AND hour_band='night'").fetchall()}
        assigned={x[0] for x in d.execute('SELECT customer_id FROM assignments').fetchall()}
    for r in [r for r in rows if r['city']=='All']:
        cohort=night if r['cohort']=='night_customer' else assigned-night
        assert int(r['assigned_users'])==len(cohort)
        assert int(r['baseline_day_active'])==len(before&cohort)
        assert int(r['retained_day_active'])==len(before&after&cohort)
        assert float(r['day_retention_rate'])==pytest.approx(len(before&after&cohort)/len(before&cohort))
    assert assigned-(before|after|night)  # genuine zero-order users retained

def test_daytime_itt_frozen_and_public_population_large():
    with (ROOT/'outputs/experiment/core_metrics.csv').open() as f:
        source=[r for r in csv.DictReader(f) if r['metric'] in ['day_orders','overall_orders']]
    assert read('phase5_itt_daytime.csv')==source
    assert all(int(r['assigned_users'])>=5 for r in read('daytime_cohorts.csv'))
