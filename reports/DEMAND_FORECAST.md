# Four-week night demand forecast

Forecast period: November 23–December 20, 2026. Training uses only the 56 post-launch days through November 22; pre-launch structural zeros are excluded. No future actuals exist in this analysis.

This is an archived forecast-origin exercise: as of December 25, 2026 the forecast target dates have elapsed, but the supplied source data ends November 22. No post-cutoff actuals were created or used, so the report does not claim realized accuracy for the target window.

## Backtest comparison

Four expanding chronological origins (28, 35, 42, 49 training days), each predicting the following seven days. MAE selects each city model; RMSE and WAPE are also reported. WAPE is unavailable for a zero actual-total denominator. These are model-selection scores, not unbiased future accuracy. Nested selection on earlier folds evaluates the resulting portfolio on two later weeks. A single 28-day holdout is separately reported as a limited long-horizon diagnostic.

| City | Model | MAE | RMSE | WAPE | Selected |
|---|---|---:|---:|---:|---|
| Bengaluru | naive | 14.39 | 18.70 | 8.32% | False |
| Bengaluru | seasonal_naive | 14.86 | 17.70 | 8.59% | False |
| Bengaluru | moving_average7 | 10.60 | 13.24 | 6.13% | True |
| Bengaluru | weekday_trend | 11.62 | 14.21 | 6.72% | False |
| Gurugram | naive | 8.82 | 10.62 | 9.62% | False |
| Gurugram | seasonal_naive | 8.36 | 10.55 | 9.12% | False |
| Gurugram | moving_average7 | 6.54 | 8.08 | 7.13% | True |
| Gurugram | weekday_trend | 7.46 | 9.38 | 8.13% | False |
| Hyderabad | naive | 8.54 | 11.59 | 9.75% | False |
| Hyderabad | seasonal_naive | 9.11 | 11.86 | 10.40% | False |
| Hyderabad | moving_average7 | 6.93 | 9.17 | 7.92% | True |
| Hyderabad | weekday_trend | 7.83 | 9.23 | 8.95% | False |
| Mumbai | naive | 20.57 | 25.91 | 13.04% | False |
| Mumbai | seasonal_naive | 13.54 | 16.93 | 8.58% | False |
| Mumbai | moving_average7 | 12.41 | 15.28 | 7.87% | True |
| Mumbai | weekday_trend | 14.49 | 18.07 | 9.18% | False |
| All | naive | 19.89 | 25.69 | 3.90% | False |
| All | seasonal_naive | 18.64 | 24.96 | 3.66% | False |
| All | moving_average7 | 16.78 | 21.64 | 3.29% | True |
| All | weekday_trend | 22.84 | 26.93 | 4.48% | False |

## Forecast and accounting scenarios

Global point forecasts sum city forecasts. Global intervals come from summed joint simulation paths, not summed interval endpoints. Forecasts are expected counts and remain fractional to preserve reconciliation.

| City | Expected orders | 80% lower | 80% upper | Contribution A INR | Contribution B INR |
|---|---:|---:|---:|---:|---:|
| Bengaluru | 4,892.0 | 4,802.0 | 4,986.0 | -15,971.01 | -30,271.56 |
| Gurugram | 2,476.0 | 2,373.0 | 2,503.0 | -139,532.73 | -146,547.17 |
| Hyderabad | 2,340.0 | 2,264.0 | 2,370.0 | -141,407.36 | -147,327.52 |
| Mumbai | 4,444.0 | 4,377.0 | 4,585.0 | -44,251.14 | -57,274.74 |
| All | 14,152.0 | 13,961.0 | 14,299.0 | -341,162.24 | -381,420.99 |

## Intervals and limitations

80% conditional empirical residual block interval, 2000 paths; four observed aligned 7-day blocks sampled jointly across cities; stationary residual assumption. Only four residual blocks; model selection and parameter/policy uncertainty excluded. Long-horizon coverage unverified. 28-day single-holdout diagnostic is not used for selection. Global forecast is sum of selected city forecasts; direct global models are benchmarks only.

Same night-enabled stores open all 28 nights at supplied fixed nightly cost; historical city basket/refund/fee/rider/packaging mix constant; no capacity changes; no treatment rollout assumption.

Contribution equals forecast orders times the historical city average variable contribution, minus all 28 nights of fixed expense. Break-even holds this mix constant. Upside/downside sensitivity changes demand by +/-20% at fixed costs. These accounting scenarios are neither causal rollout estimates nor guaranteed savings. If variable contribution is nonpositive, finite volume break-even is unavailable. Forecasts cannot establish whether an offer or operating-hour change will generate this demand.

Run `python scripts/run_forecast.py`. Models and sampling: `src/forecast.py`; tests: `tests/test_forecast_bonus.py`. Full scores, target/cutoff pairs, nested checks and financial scenarios are under `outputs/forecast/`.
