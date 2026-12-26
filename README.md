# Zippto Night Owl

An evidence-led analysis of Zippto's midnight-to-4 AM grocery delivery launch. This repository contains the reproducible cleaning, financial analysis, twelve official answers, randomized free-delivery experiment analysis, and the **Zippto Night Operations Command Center** dashboard.

## Findings

- Since launch, 173,726 cleaned delivered orders generated ₹97,003,805.44 gross GMV and ₹95,121,024.41 net GMV. Combined AOV is ₹558.37; on-time delivery is 68.90%.
- Night AOV is ₹475.08 across 29,343 orders. Night contribution is negative after fixed store-night costs: −₹21.52/order under the literal cost-sheet scenario and −₹24.36/order when refunds reduce the goods contribution base.
- Free delivery raised night orders per assigned user by about 14.9%, while reducing variable contribution per assigned user. Conversion evidence is inconclusive and the early frequency lift attenuates. The experiment report recommends modifying the offer and testing fee levels before expansion.
- These are accounting and experiment findings for the observed period, not a forecast. Allocated store costs are not automatically avoidable; treatment comparisons exclude shared fixed costs from incremental expense.

See [all twelve business answers and SQL](reports/12_BUSINESS_ANSWERS.md), [unit economics](reports/UNIT_ECONOMICS.md), and [experiment analysis](reports/EXPERIMENT_ANALYSIS.md).

## Report

Download the [Zippto Night Owl — Business Analytics Report (PDF)](reports/Zippto_Night_Owl_Business_Analytics_Report.pdf). It consolidates the M1–M7 evidence, the twelve official answers, experiment findings, dashboard details, limitations, and the one-page CFO memo.

## Dashboard

**Previously deployed URL:** [Zippto Night Operations Command Center](https://zippto-night-owl-an.streamlit.app/). Phase 7 code is now pushed, but the updated public deployment could not be verified from this environment. The app has Executive Overview, Profitability Lab, Experiment Lab, Operational Diagnostics, Daytime Customer Behavior, Demand Forecast and Ask the Data. Committed `dashboard/data/` assets are aggregate-only; raw data, customer-level Parquet and credentials are not needed at runtime. Daytime customer cohorts are descriptive; randomized ITT results stay separate. The 23 Nov–20 Dec 2026 forecast uses data through 22 Nov and is an archived forecast-origin exercise without later actuals. Ask the Data uses Gemini for structured intent extraction when a key is configured, then retrieves every numerical result from validated allowlisted aggregates; deterministic fallback is available. It is not an unrestricted LLM. See the [dashboard guide](docs/DASHBOARD_GUIDE.md), [daytime analysis](reports/DAYTIME_CUSTOMER_ANALYSIS.md), [forecast report](reports/DEMAND_FORECAST.md), [Ask the Data guide](docs/ASK_THE_DATA_GUIDE.md) and [deployment instructions](docs/DASHBOARD_DEPLOYMENT.md).

Run locally:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run streamlit_app.py
```

Dashboard aggregate assets are generated offline from local canonical data with:

```powershell
.\.venv\Scripts\python.exe scripts\export_dashboard_data.py
```

The exporter requires the local canonical Parquet datasets. A deployed dashboard reads only the committed aggregate assets and never regenerates them at startup.

## Reproduction

Place the unchanged official extracted v1.1 folder `1797833337810-zippto_night_owl_v1.1` at the project root. Raw inputs and customer-level processed files are intentionally excluded from Git.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe scripts\run_pipeline.py
.\.venv\Scripts\python.exe scripts\run_analysis.py
.\.venv\Scripts\python.exe scripts\run_experiment.py
.\.venv\Scripts\python.exe scripts\export_dashboard_data.py
.\.venv\Scripts\python.exe scripts\run_daytime_analysis.py
.\.venv\Scripts\python.exe scripts\run_forecast.py
.\.venv\Scripts\python.exe -m pytest -q
```

DuckDB is configured to 512 MB and one thread, with disk spills under `.tmp`. Dependencies are pinned in `requirements.txt`; `requirements-lock.txt` records the complete resolved environment.

## Repository map

- `src/`, `sql/`, `scripts/`: cleaning, canonical finance, official answer queries, experiment analysis, dashboard export and checks.
- `data/`: local raw/processed data; excluded from publication.
- `outputs/`: reproducible audit and analytical results. Customer-level and transaction-level files are excluded.
- `dashboard/logic.py`, `dashboard/ask.py`, `dashboard/data/`, `streamlit_app.py`: centralized KPI logic, semantic query routing, public aggregate assets and app.
- `reports/`: business answers, unit economics and experiment readout.
- `docs/`: contracts, audit trail, methodology, project status and dashboard instructions.
- `tests/`: foundation, financial, experiment and dashboard regression tests.

## Definitions and limitations

Night is `[00:00, 04:00)` IST. Launch begins at 2026-09-28 00:00 IST. Official answers use cleaned delivered orders unless the question explicitly asks about raw rows. The cost sheet does not resolve refund revenue treatment, so both scenarios remain visible. Repeat rate is repeat night customers divided by customers with at least one qualifying night order; partial-week/hour repeat filters are unavailable. The experiment uses original assignment and retains zero-order users; conditional AOV is descriptive. Dashboard city/date diagnostics are aggregate, not store-level observations. No causal claim is made for allocated shared fixed expense.

Privacy review found no customer/order identifiers in public dashboard assets. Aggregate cells may still reveal business patterns; the city/date view has a minimum count of five. Do not add overlapping small-cell outputs that enable subtraction-based disclosure.

## Current status

Phases 0–7F are implemented. The independent end-to-end audit is recorded in [docs/INDEPENDENT_AUDIT.md](docs/INDEPENDENT_AUDIT.md). Local analytical pipelines, regression tests and the seven-section public-file smoke test passed during that audit. The supplied forecast is an archived forecast-origin exercise (data ends 2026-11-22), not realized forecast performance. The Streamlit Cloud URL is listed above, but live deployment is not independently verified from this environment. See [project status](docs/PROJECT_STATUS.md) and the [independent audit](docs/INDEPENDENT_AUDIT.md).

## Ask the Data configuration

Gemini is optional. Without a key, Ask the Data uses its deterministic fallback. For local use, place the following in an ignored `.env` file (never commit the real value):

```text
GEMINI_API_KEY=your_key_here
GEMINI_MODEL=gemini-3.5-flash-lite
```

On Streamlit Community Cloud, add the same settings under **App settings ? Secrets** as TOML:

```toml
GEMINI_API_KEY = "your_key_here"
GEMINI_MODEL = "gemini-3.5-flash-lite"
```

The app sends the current question and bounded prior-turn context only. Gemini returns a schema-validated intent; the aggregate engine calculates all numbers. Requests time out and fall back deterministically on API or schema failures. Automated tests disable external requests.
