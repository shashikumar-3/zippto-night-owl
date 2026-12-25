# Phase 7 progress

Base commit before bonus work: `66de944aec21c4119975fe1986bfa93c73ca9b99`. Phase 0–6 implementation and validated metric outputs are preserved. Current Phase 7 source and bonus assets remain local pending the publication gate.

## 7A — Daytime customer behavior: complete

`scripts/run_daytime_analysis.py` generated city/cohort/period summaries and scenario A/B economics; `reports/DAYTIME_CUSTOMER_ANALYSIS.md` defines all windows and denominators. Pre and post windows each span 56 days (Aug 3–Sep 27; Sep 28–Nov 22). All 42,000 assigned users are retained. Post-launch night customers: 8,968; also active in daytime: 7,740; with at least two daytime orders: 6,224. Night repeat: 7,687. Customer cohorts are descriptive and self-selected. Frozen daytime and overall ITT estimates remain separate. Day orders/GMV/contribution reconcile to canonical finance in both scenarios. Three bonus tests pass.

## 7B — Four-week forecast: complete

`src/forecast.py` and `scripts/run_forecast.py` use only daily post-launch night orders through Nov 22, 2026. Four rolling origins test 7-day horizons; no pre-launch structural zeros are included. Moving average 7 won by MAE for each city and the bottom-up portfolio. The Nov 23–Dec 20 forecast is 14,152 orders, with conditional 80% residual-block range 13,961–14,299. City points: Bengaluru 4,892; Gurugram 2,476; Hyderabad 2,340; Mumbai 4,444. Portfolio expected full contribution is INR -341,162 (scenario A) or INR -381,421 (scenario B), including INR 1,030,400 fixed cost; break-even at held mix is about 21,157 or 22,469 orders. As of Dec 25 these dates have elapsed, but no post-cutoff actuals are supplied, so this is an archived forecast-origin exercise. Four tests pass.

## 7C — Ask the Data: complete

`dashboard/ask.py` routes natural-language questions over allowlisted public aggregates, without external APIs or executing user SQL/Python. It supports all official question IDs, paraphrases, filtered KPI, repeat, experiment, daytime, forecast, scenario and ranking questions; unsupported/ambiguous scopes are clarified or refused. `tests/test_ask_data.py` exercises 41 prompts plus repeat, cohort, and scope reconciliations. Guide: `docs/ASK_THE_DATA_GUIDE.md`.

## 7D — Dashboard integration: complete

`streamlit_app.py` adds Daytime Customer Behavior, Demand Forecast and Ask the Data while preserving the four Phase 6 sections. Bonus sections declare their scope separately from sidebar operational filters. `scripts/test_dashboard_isolated.py` uses only an explicit public file list, renders all seven sections and checks the Streamlit health endpoint. Latest measured isolated simulation: 36 public files, 17.91 seconds overall, 5.61 seconds AppTest render portion, health `ok`. Peak memory and screenshots were not measured.

## 7E — Validation and publication

- `scripts/run_pipeline.py`: PASS, 24/24 quality checks; 316,981 delivered rows; 102,224 UTC raw rows; 3,702 duplicate rows.
- `scripts/run_analysis.py`: PASS, 148/148 financial checks.
- `scripts/run_experiment.py`: PASS, 21 checks plus all listed independent/privacy checks.
- `scripts/run_daytime_analysis.py` and `scripts/run_forecast.py`: both PASS.
- `.venv/Scripts/python.exe -m pytest -q`: 37 passed after the final assistant/UI changes.
- `scripts/test_dashboard_isolated.py`: all seven sections rendered, no missing-asset crash, health `ok`.
- `.tmp/phase7_baseline.json` hashes for all twelve answer outputs, finance outputs and Phase 5 experiment outputs match after reruns.
- Public aggregate assets total 368,252 bytes; ID-pattern and credential-pattern scan found none. Raw and customer-level files are ignored and absent from the deployment simulation.

The feature commit `a146b82b60a6c73f7c3d5d26fda619e51ef71ef8` and smoke-harness fix `e40422123a539a2950038caf2a188c53c6e4f6fa` were pushed with matching local/remote SHAs. A depth-1 clone at e404 passed `pip check`, the seven-section isolated smoke/health test, and additional AppTest interactions for city, week, both scenarios, and Ask the Data. The final status/documentation commit does not change app code or public aggregates. Baseline hashes for all twelve answers, finance outputs and Phase 5 experiment outputs match. The public Streamlit URL could not be verified: web fetch reported inaccessible and Python urllib encountered an HTTP 303 redirect loop. No updated live deployment or screenshot is claimed.

## Final remote and clean-clone check

Phase 7 commits: `a146b82b60a6c73f7c3d5d26fda619e51ef71ef8` (feature implementation) and `e40422123a539a2950038caf2a188c53c6e4f6fa` (fresh-clone smoke harness fix). Both were pushed and each remote SHA matched local at verification. A depth-1 public clone at e404221 passed `pip check`; the isolated runner copied 36 public files, rendered all seven sections, and got Streamlit health `ok`. Additional clone AppTest exercised scenario B, Mumbai, week 8, daytime city, forecast scenario B, Ask-the-Data Q8 and exact repeat 7,687/8,968 with no exception. The final documentation update will create one more commit; repeat clone verification at that SHA.

Live deployment remains unverified. Web access reported the URL inaccessible and Python `urllib` encountered an HTTP 303 redirect loop. The repository and local app are verified; this evidence does not establish that Community Cloud has updated.
