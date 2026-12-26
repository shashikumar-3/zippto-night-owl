import csv
from datetime import date, timedelta
from pathlib import Path
import numpy as np
import pytest
from src.forecast import predict, scores, choose, MODELS
from src.finance import connect, load_financial_views

ROOT=Path(__file__).resolve().parents[1]
def read(name):
    with (ROOT/'outputs/forecast'/f'{name}.csv').open() as f:return list(csv.DictReader(f))

def test_models_and_error_scores_on_known_sequences():
    for m in MODELS:
        assert predict(np.full(35,10.),m,28)==pytest.approx(np.full(28,10.))
    assert predict(np.arange(1,15),'seasonal_naive',10)==pytest.approx([8,9,10,11,12,13,14,8,9,10])
    assert predict(np.arange(1,15),'moving_average7',2)==pytest.approx([11,11])
    assert scores([0,0],[1,2])['wape'] is None
    s=scores([10,20],[8,24]);assert s['mae']==3 and s['rmse']==pytest.approx(10**.5) and s['wape']==.2
    assert all(predict(np.arange(50,0,-1),'weekday_trend',28)>=0)

def test_backtest_dates_values_and_selection_independent():
    history=read('history'); bt=read('backtest_predictions')
    lookup={(r['city'],r['date']):float(r['orders']) for r in history}
    for r in bt:
        assert date.fromisoformat(r['training_end'])<date.fromisoformat(r['target_date'])<=date(2026,11,22)
        actual=sum(v for (city,day),v in lookup.items() if day==r['target_date']) if r['city']=='All' else lookup[r['city'],r['target_date']]
        assert float(r['actual'])==actual
        assert (date.fromisoformat(r['target_date'])-date.fromisoformat(r['training_end'])).days==int(r['lead'])
    for r in read('model_comparison'):
        errors=[abs(float(x['actual'])-float(x['prediction'])) for x in bt if x['city']==r['city'] and x['model']==r['model']]
        assert float(r['mae'])==pytest.approx(sum(errors)/len(errors))
    # Future perturbation cannot affect a forecast made from a fixed prefix.
    y=np.arange(56,dtype=float);changed=y.copy();changed[28:]=99999
    for m in MODELS: assert np.array_equal(predict(y[:28],m,7),predict(changed[:28],m,7))

def test_forecast_horizon_intervals_and_global_reconciliation():
    rows=read('daily'); weekly=read('weekly'); summary=read('summary')
    dates={str(date(2026,11,23)+timedelta(days=i)) for i in range(28)}
    for city in {r['city'] for r in rows}:
        selected=[r for r in rows if r['city']==city]
        assert {r['date'] for r in selected}==dates and len(selected)==28
        for r in selected: assert 0<=float(r['lower80'])<=float(r['upper80']) and float(r['forecast'])>=0
        total=sum(float(r['forecast']) for r in selected)
        assert total==pytest.approx(next(float(r['forecast']) for r in summary if r['city']==city))
        assert total==pytest.approx(sum(float(r['forecast']) for r in weekly if r['city']==city))
    for day in dates:
        parts=[r for r in rows if r['date']==day]
        assert sum(float(r['forecast']) for r in parts if r['city']!='All')==pytest.approx(next(float(r['forecast']) for r in parts if r['city']=='All'))

def test_forecast_report_keeps_archived_target_limitation():
    report=(ROOT/'reports/DEMAND_FORECAST.md').read_text(encoding='utf-8')
    assert 'target dates have elapsed' in report
    assert 'ends on November 22, 2026' in report
    assert 'does not claim realized forecast accuracy' in report

def test_forecast_finance_from_canonical_costs():
    with connect() as d:
        load_financial_views(d)
        for r in read('financial'):
            if r['city']=='All':continue
            v=d.execute(f"SELECT sum(variable_contribution_{r['scenario'].lower()})/sum(order_count) FROM financial_ledger WHERE hour_band='night' AND city=?",[r['city']]).fetchone()[0]
            fixed=d.execute('SELECT count(*)*28*2300 FROM stores WHERE night_enabled::BOOLEAN AND city=?',[r['city']]).fetchone()[0]
            assert float(r['fixed_cost'])==fixed
            assert float(r['contribution'])==pytest.approx(float(r['forecast_orders'])*v-fixed)
            assert float(r['break_even_orders'])==pytest.approx(fixed/v)
    for scenario in ['A','B']:
        rows=[r for r in read('financial') if r['scenario']==scenario]
        for field in ['forecast_orders','variable_contribution','fixed_cost','contribution']:
            assert sum(float(r[field]) for r in rows if r['city']!='All')==pytest.approx(next(float(r[field]) for r in rows if r['city']=='All'))
