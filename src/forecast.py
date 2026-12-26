"""Small-sample daily forecasting with chronological selection and joint residual paths."""
import csv
import json
import shutil
from datetime import date, timedelta
from pathlib import Path
import numpy as np
from .finance import connect, load_financial_views
from .config import ROOT, SOURCE_DIR

MODELS = ('naive', 'seasonal_naive', 'moving_average7', 'weekday_trend')
ORIGINS = (28, 35, 42, 49)
SEED = 702026
OUT = ROOT/'outputs/forecast'


def predict(y, model, horizon):
    """Only the provided training array is visible to the forecasting function."""
    y = np.asarray(y, dtype=float)
    if len(y) < 7 or horizon < 1 or model not in MODELS:
        raise ValueError('At least seven training days, positive horizon, and a supported model required')
    if model == 'naive': result = np.full(horizon, y[-1])
    elif model == 'seasonal_naive': result = np.resize(y[-7:], horizon)
    elif model == 'moving_average7': result = np.full(horizon, np.mean(y[-7:]))
    else:
        # Day zero is Monday. Six weekday indicators plus intercept and linear time.
        def design(t): return np.column_stack([np.ones(len(t)), t/7, *[(t%7==i).astype(float) for i in range(1,7)]])
        beta = np.linalg.lstsq(design(np.arange(len(y))), y, rcond=None)[0]
        result = design(np.arange(len(y),len(y)+horizon)) @ beta
    return np.maximum(result, 0)


def scores(actual, forecast):
    actual, forecast = np.asarray(actual), np.asarray(forecast)
    error = actual-forecast
    return dict(mae=float(np.mean(np.abs(error))), rmse=float(np.sqrt(np.mean(error**2))),
                wape=float(np.sum(np.abs(error))/np.sum(np.abs(actual))) if np.sum(np.abs(actual)) else None)


def choose(y, origins=ORIGINS):
    usable=[o for o in origins if o+7<=len(y)]
    if not usable: return 'moving_average7'
    return min(MODELS, key=lambda m: (np.mean([np.mean(np.abs(y[o:o+7]-predict(y[:o],m,7))) for o in usable]), MODELS.index(m)))


def write(name, rows):
    with (OUT/f'{name}.csv').open('w', newline='', encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)


def run():
    OUT.mkdir(parents=True,exist_ok=True)
    start=date(2026,9,28); cutoff=date(2026,11,22); future_start=cutoff+timedelta(days=1)
    with connect() as d:
        load_financial_views(d)
        assert d.execute('SELECT max(order_date_ist) FROM orders').fetchone()[0]==cutoff
        cities=[r[0] for r in d.execute('SELECT DISTINCT city FROM stores ORDER BY city').fetchall()]
        histories={city:np.zeros(56) for city in cities}
        for city,day,n in d.execute("SELECT city,order_date_ist,count(*) FROM orders WHERE since_launch AND hour_band='night' AND order_date_ist<=DATE '2026-11-22' GROUP BY 1,2").fetchall():
            histories[city][(day-start).days]=n
        economics={r[0]:[float(x) for x in r[1:]] for r in d.execute("SELECT city,sum(variable_contribution_a)/sum(order_count),sum(variable_contribution_b)/sum(order_count) FROM financial_ledger WHERE hour_band='night' GROUP BY 1").fetchall()}
        stores=dict(d.execute('SELECT city,count(*) FROM stores WHERE night_enabled::BOOLEAN GROUP BY 1').fetchall())
    cost=json.loads((SOURCE_DIR/'cost_sheet.json').read_text())['night_store_cost_per_store_per_night_inr']
    assert all(len(y)==56 and np.min(y)>=5 for y in histories.values())
    history=[dict(city=city,date=str(start+timedelta(days=i)),orders=int(n)) for city,y in histories.items() for i,n in enumerate(y)]
    write('history',history)
    comparison=[];backtests=[]
    series={**histories,'All':sum(histories.values())}
    for city,y in series.items():
        selected=choose(y)
        for model in MODELS:
            actual=[];estimated=[]
            for origin in ORIGINS:
                forecast=predict(y[:origin],model,7)
                for lead in range(7):
                    actual.append(y[origin+lead]);estimated.append(forecast[lead])
                    backtests.append(dict(city=city,model=model,training_end=str(start+timedelta(days=origin-1)),target_date=str(start+timedelta(days=origin+lead)),lead=lead+1,actual=float(y[origin+lead]),prediction=float(forecast[lead])))
            comparison.append(dict(city=city,model=model,selected=(model==selected),folds=4,test_days=28,**scores(actual,estimated)))
    write('model_comparison',comparison);write('backtest_predictions',backtests)
    # Separate nested-selection diagnostic: choose using earlier folds only.
    nested=[]
    for origin in (42,49):
        actual_all=np.zeros(7);pred_all=np.zeros(7)
        for city,y in histories.items():
            selected=choose(y[:origin],origins=(21,28,35,42))
            forecast=predict(y[:origin],selected,7)
            actual_all+=y[origin:origin+7];pred_all+=forecast
            nested.append(dict(city=city,origin=str(start+timedelta(days=origin)),model=selected,**scores(y[origin:origin+7],forecast)))
        nested.append(dict(city='All',origin=str(start+timedelta(days=origin)),model='nested_bottom_up',**scores(actual_all,pred_all)))
    write('nested_backtest',nested)
    holdout=[dict(city=city,model=m,**scores(y[28:],predict(y[:28],m,28))) for city,y in series.items() for m in MODELS]
    write('long_horizon_diagnostic',holdout)
    selected={city:choose(y) for city,y in histories.items()}
    point=np.array([predict(histories[c],selected[c],28) for c in cities])
    # Four aligned 7-day residual blocks preserve within-week and cross-city dependence.
    residuals=np.array([[histories[c][o:o+7]-predict(histories[c][:o],selected[c],7) for o in ORIGINS] for c in cities])
    rng=np.random.default_rng(SEED)
    draws=rng.integers(0,len(ORIGINS),size=(2000,4))
    paths=np.empty((2000,len(cities),28))
    for week in range(4):
        paths[:,:,week*7:(week+1)*7]=np.maximum(0,point[:,week*7:(week+1)*7][None,:,:]+residuals[:,draws[:,week],:].transpose(1,0,2))
    daily=[];weekly=[];summary=[];financial=[]
    for index,city in enumerate(cities+['All']):
        p=point[index] if city!='All' else point.sum(axis=0)
        simulations=paths[:,index,:] if city!='All' else paths.sum(axis=1)
        for i,value in enumerate(p):
            lo,hi=np.quantile(simulations[:,i],[.1,.9])
            daily.append(dict(city=city,date=str(future_start+timedelta(days=i)),forecast_week=i//7+1,model=selected.get(city,'bottom_up'),forecast=float(value),lower80=float(lo),upper80=float(hi)))
        for week in range(4):
            sl=slice(week*7,(week+1)*7);lo,hi=np.quantile(simulations[:,sl].sum(axis=1),[.1,.9])
            weekly.append(dict(city=city,forecast_week=week+1,week_start=str(future_start+timedelta(days=week*7)),forecast=float(p[sl].sum()),lower80=float(lo),upper80=float(hi)))
        lo,hi=np.quantile(simulations.sum(axis=1),[.1,.9])
        summary.append(dict(city=city,model=selected.get(city,'bottom_up'),forecast=float(p.sum()),lower80=float(lo),upper80=float(hi)))
        for scenario in ['A','B']:
            j=0 if scenario=='A' else 1
            variable=float(p.sum()*economics[city][j]) if city!='All' else float(sum(point[k].sum()*economics[c][j] for k,c in enumerate(cities)))
            fixed=28*cost*(stores[city] if city!='All' else sum(stores.values()))
            sims=simulations.sum(axis=1)*economics[city][j]-fixed if city!='All' else sum(paths[:,k,:].sum(axis=1)*economics[c][j] for k,c in enumerate(cities))-fixed
            cmlo,cmhi=np.quantile(sims,[.1,.9])
            vcpo=variable/p.sum() if p.sum() else None
            financial.append(dict(city=city,scenario=scenario,forecast_orders=float(p.sum()),variable_contribution=variable,fixed_cost=fixed,contribution=variable-fixed,lower80_contribution=float(cmlo),upper80_contribution=float(cmhi),variable_per_order=vcpo,break_even_orders=fixed/vcpo if vcpo and vcpo>0 else None,downside_20pct_contribution=.8*variable-fixed,upside_20pct_contribution=1.2*variable-fixed))
    for name,rows in [('daily',daily),('weekly',weekly),('summary',summary),('financial',financial)]: write(name,rows)
    metadata={'training_start':str(start),'training_end':str(cutoff),'forecast_start':str(future_start),'forecast_end':'2026-12-20','training_days':56,'selection':'lowest pooled 7-day rolling-origin MAE, origins 28/35/42/49; deterministic model-order tie break','models':selected,'interval':'80% conditional empirical residual block interval, 2000 paths; four observed aligned 7-day blocks sampled jointly across cities; stationary residual assumption','seed':SEED,'paths':2000,'limitations':'Only four residual blocks; model selection and parameter/policy uncertainty excluded. Long-horizon coverage unverified. 28-day single-holdout diagnostic is not used for selection. Global forecast is sum of selected city forecasts; direct global models are benchmarks only.','economic_assumptions':'Same night-enabled stores open all 28 nights at supplied fixed nightly cost; historical city basket/refund/fee/rider/packaging mix constant; no capacity changes; no treatment rollout assumption.'}
    (OUT/'metadata.json').write_text(json.dumps(metadata,indent=2))
    for name in ['history','model_comparison','nested_backtest','daily','weekly','summary','financial']:
        shutil.copyfile(OUT/f'{name}.csv',ROOT/'dashboard/data'/f'forecast_{name}.csv')
    report=['# Four-week night demand forecast','','Forecast period: November 23 to December 20, 2026. Training uses only the 56 post-launch days through November 22; pre-launch structural zeros are excluded. No future actuals exist in this analysis.','','Archived forecast-origin exercise: the target dates have elapsed, but the supplied order data ends on November 22, 2026. No later actuals were created or used, so this report does not claim realized forecast accuracy.','','## Backtest comparison','','Four expanding chronological origins (28, 35, 42, 49 training days), each predicting the following seven days. MAE selects each city model; RMSE and WAPE are also reported. WAPE is unavailable for a zero actual-total denominator. These are model-selection scores, not unbiased future accuracy. Nested selection on earlier folds evaluates the resulting portfolio on two later weeks. A single 28-day holdout is separately reported as a limited long-horizon diagnostic.','','| City | Model | MAE | RMSE | WAPE | Selected |','|---|---|---:|---:|---:|---|']
    for r in comparison:report.append(f"| {r['city']} | {r['model']} | {r['mae']:.2f} | {r['rmse']:.2f} | {r['wape']:.2%} | {r['selected']} |")
    report+=['','## Forecast and accounting scenarios','','Global point forecasts sum city forecasts. Global intervals come from summed joint simulation paths, not summed interval endpoints. Forecasts are expected counts and remain fractional to preserve reconciliation.','','| City | Expected orders | 80% lower | 80% upper | Contribution A INR | Contribution B INR |','|---|---:|---:|---:|---:|---:|']
    for r in summary:
        f={x['scenario']:x for x in financial if x['city']==r['city']}
        report.append(f"| {r['city']} | {r['forecast']:,.1f} | {r['lower80']:,.1f} | {r['upper80']:,.1f} | {f['A']['contribution']:,.2f} | {f['B']['contribution']:,.2f} |")
    report+=['','## Intervals and limitations','',metadata['interval']+'. '+metadata['limitations'], '',metadata['economic_assumptions'], '',
      'Contribution equals forecast orders times the historical city average variable contribution, minus all 28 nights of fixed expense. Break-even holds this mix constant. Upside/downside sensitivity changes demand by +/-20% at fixed costs. These accounting scenarios are neither causal rollout estimates nor guaranteed savings. If variable contribution is nonpositive, finite volume break-even is unavailable. Forecasts cannot establish whether an offer or operating-hour change will generate this demand.', '',
      'Run `python scripts/run_forecast.py`. Models and sampling: `src/forecast.py`; tests: `tests/test_forecast_bonus.py`. Full scores, target/cutoff pairs, nested checks and financial scenarios are under `outputs/forecast/`.']
    (ROOT/'reports/DEMAND_FORECAST.md').write_text('\n'.join(report)+'\n',encoding='utf-8')
    return {'models':selected,'forecasts':summary,'financial':financial}
