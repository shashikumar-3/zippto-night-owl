# Independent end-to-end audit: Phases 0–7F

Audit date: 26 December 2026. Scope: the checked-out repository, local v1.1 source data, local generated Parquet/outputs, public aggregate assets, application code and tests. Previous status documents were treated as claims and compared with executed commands and current files.

## Executive result

**PASS WITH LIMITATIONS.** The data cleaning, finance, twelve official answers, randomized experiment, daytime cohort and archived forecast reproduced. The full local test suite passed after one confirmed test-harness defect was corrected. The public-file simulation rendered all seven sections and returned Streamlit health `ok`. A real Gemini structured-intent request succeeded locally. No validated business result changed.

The current Streamlit Community Cloud URL could not be accessed from this audit environment. The actual current remote deployment, signed-out access, and Cloud chatbot interaction therefore remain unverified. The archived forecast has no target-window actuals and is not empirically validated against Nov 23–Dec 20 results.

## Repository inspection

At audit start, `main` was clean and matched fetched `origin/main` at `fe6125c172caf4ff1698b4e77c0052bb8c7c2be0`. There were 194 tracked files: root (6), `.devcontainer` (1), `.streamlit` (1), `dashboard` (36), `docs` (19), `outputs` (78), `reports` (5), `scripts` (12), `sql` (12), `src` (10), and `tests` (14). The `notebooks/` directory is empty and untracked; no notebook is part of the deliverable. Raw source and processed Parquet exist locally but are Git-ignored.

| Area | Purpose and principal contents | Audit finding |
|---|---|---|
| `src/` | Config, cleaning, validation, finance, official answers, experiment/statistics and forecast modules | Main calculations are modular and exercised by tests/runners. |
| `scripts/` | Pipeline and report/data exporters, reproducibility and deployment smoke tools | `test_dashboard_isolated.py` had unsafe import-time side effects; fixed and regression tested. |
| `sql/` | One reproducible query for each official question | All 12 answer queries match independently validated answer outputs. |
| `dashboard/` | KPI logic, deterministic assistant, Gemini intent client, structured executor and aggregate assets | Public app has no runtime dependency on raw/local customer-level files. |
| `dashboard/data/` | 32 compact aggregate CSV/JSON assets, manifest and official answer data | No customer/order identifiers or transaction-level histories in headers/data. |
| `outputs/` | Audit ledgers/profiles, finance, answers, experiment, daytime, forecast and validation evidence | Includes private files excluded by `.gitignore`; do not publish row-level reconciliation/refund ledgers. |
| `reports/` | Business answers, finance, experiment, daytime and forecast reports | Forecast generator now preserves its elapsed-target/no-actual warning. |
| `docs/` | Contracts, dictionaries, audit/decision records, methods, walkthroughs and phase guides | Status was stale; updated for implemented 0–7F scope and audit result. |
| root/config | `streamlit_app.py`, dependencies, README, `AGENTS.md`, Git ignore and Streamlit config | Python 3.13.13; pinned dependencies pass `pip check`. |

No tracked private data, credentials, hard-coded `D:\zipto` runtime dependency, or accidental duplicate source module was found. Historical documentation files are retained because they explain earlier phases; the metric contract’s earlier “pending” Q6 note is explicitly superseded by its Phase 3 resolution. The smoke script still has a `test_` filename, but import is now inert.

## Dataset and cleaning

The immutable local official v1.1 directory contains nine supplied files. The manifest has source URLs and SHA-256 hashes. Tabular inventory:

| Source | Rows | Columns | Key/relationship |
|---|---:|---:|---|
| `orders.csv` | 340,249 | 15 | 336,547 distinct transaction/order identifiers before cleaning |
| `customers.csv` | 42,000 | 3 | Unique `customer_id` |
| `experiment_assignment.csv` | 42,000 | 3 | Unique assignment per customer; two groups |
| `stores.csv` | 28 | 3 | Unique `store_id`; four canonical cities; night-enabled flag |
| `riders.csv` | 240 | 2 | Unique `rider_id` |
| `cost_rider_by_hour.csv` | 24 | 2 | One hourly rider-cost mapping for each hour |

The two JSON/Markdown files are the cost sheet, supplied README and questions documentation (the source directory has nine files total, including the table above and three docs/config files). Orders have 15 source columns. IDs/status/category fields are text; timestamps are parsed using source-system evidence; GMV, discounts, fees and delivery durations are numeric; promised minutes are integer; `is_test` is Boolean. Critical order fields were non-null. `promo_code` and `delivered_minutes` have expected missing values; no invalid numeric or delivery-duration cases remained in cleaned delivered facts.

Observed audit counts and decisions:

- 340,249 raw transaction rows reconcile exactly to mutually exclusive ledger dispositions: 316,981 retained delivered originals; 10,005 refund transactions incorporated; 3,702 duplicate events removed; 900 unique test rows excluded; 8,661 other non-delivered rows excluded.
- The raw status counts (321,328 delivered, 10,128 refunded, 8,793 cancelled) overlap with duplicates/test handling; do not subtract them naïvely to reproduce retained counts. Ledger dispositions balance exactly.
- 917 order rows lacked a customer dimension record; independent source query found all 917 were test records. No cleaned delivered row is unmatched to customer. Store/rider references are complete; joins are many-to-one and tested not to multiply orders.
- Raw city values had 13 spellings/forms; 102,359 rows were normalized via explicit aliases; canonical cities match store evidence.
- 102,224 raw timestamps are UTC-stamped and were counted before cleaning. Source-system parsing produces IST; the night interval remains `[00:00,04:00)` IST and launch is inclusive at 2026-09-28 00:00 IST.
- There are no silent timestamp parse failures. 3,702 duplicate events are removed without deleting distinct linked refunds; duplicate refund and cancellation events are part of that duplicate count.
- 42,000 experiment assignments are preserved, including 4,420 users with zero post-launch delivered orders.

Foundation command `python scripts/run_pipeline.py` completed in 9.56 seconds with DuckDB at 512 MB / one thread. It reported 24 PASS checks, 0 FAIL. The raw source hashes matched the manifest. Boundary, synthetic refund, duplicate, zero-user and independent raw UTC checks passed.

## Finance and official answers

The supplied cost sheet gives 22% goods gross margin, delivery fees, ₹7 packaging/order, hourly rider costs, and ₹2,300 per night-enabled store per night. Scenario A uses `0.22 × (GMV − discount) + delivery fee`; Scenario B uses `0.22 × (GMV − discount − refund) + delivery fee`. Refund treatment is unresolved in source accounting, so both are retained. Refund GMV is not subtracted at 100% from the 22% contribution model.

The eligible fixed-cost calendar is 16 stores × 56 observed launch nights = 896 store-nights, total ₹2,060,800. All 896 happened to have at least one order in this dataset (zero-order count 0). This is an observed fact, not a reason to omit empty calendar rows in the algorithm. Fixed costs are charged once to the portfolio and allocated for segment display; they are not automatically avoidable or caused by a treatment/order/hour filter.

`scripts/run_analysis.py` independently validated finance and all 12 official queries: **148 PASS, 0 FAIL**, using streaming Decimal arithmetic, disk-backed SQLite for raw deduplication, and an independently enumerated calendar. Financial tolerance was ₹0.000001. Key reconciliations:

- Post-launch order count is 173,726 = 144,383 day + 29,343 night.
- Gross GMV ₹97,003,805.44 = day ₹83,063,651.18 + night ₹13,940,154.26. Refunds ₹1,882,781.03; net GMV ₹95,121,024.41. The previously cited ₹83,063,651.18 was day-only GMV, not total GMV.
- Day net GMV ₹81,559,868.43; night net GMV ₹13,561,155.98. Ratios are recomputed from summed components, not means of group rates.
- Combined AOV is ₹558.372411 (gross GMV / 173,726); day AOV ₹575.300771; night AOV ₹475.075972.
- Day on-time is 96,136 / 144,383 = 66.584016%; night is 23,566 / 29,343 = 80.312170%; combined is 119,702 / 173,726 = 68.902755%. The 66.584016% figure is day-only; it is not the full-window rate.
- Night contribution: A −₹631,513.43 total / −₹21.521775 per order; B −₹714,893.05 / −₹24.363325. Day contribution remains positive in both scenarios. Night operations therefore destroy fully loaded contribution under either accounting interpretation, although their variable contribution is positive.
- Worst contribution/order city is Hyderabad (A −₹52.143089, B −₹54.673072). Largest total night loss is Gurugram. These are different metrics and rankings.
- Night repeat: 7,687 / 8,968 = 85.715879%. Night refund rate is 2.718752%; day refund rate 1.810398%.
- Q1 316,981; Q2 net GMV by city: Bengaluru ₹32,123,771.74, Mumbai ₹29,164,027.49, Gurugram ₹17,017,372.66, Hyderabad ₹16,815,852.52; Q3 night share 16.890391%; Q10 duplicates 3,702; Q11 raw UTC 102,224.
- Q12 night orders/user: control 13,589 / 20,902 = 0.650129; free delivery 15,754 / 21,098 = 0.746706; lift 14.854998%.

Q4/Q5 answer table entries correctly remain band-specific, despite earlier reporting defects where day-only GMV and on-time were paired with combined counts. No official SQL output changed in this audit.

## Randomized experiment

`scripts/run_experiment.py` completed with 21 experiment checks PASS, followed by independent user-level checks for Q12, weekly aggregates and privacy-safe exports. Original assignment is the analysis population: 20,902 control and 21,098 treatment; zero-order users remain. SRM p=0.3389 and city-balance p=0.4925; these are supportive diagnostics, not proof randomization was correctly executed.

- Night conversion: 21.175% vs 21.528%, difference +0.353 percentage points; 95% CI −0.431 to +1.137 pp; p=0.377. Inconclusive, not proof of no effect.
- Night orders/assigned user: 0.650129 vs 0.746706, difference +0.096577; +14.855%; 95% CI +0.066960 to +0.126193; p=1.66e−10, Holm p=3.32e−10.
- Scenario A variable contribution/assigned user: ₹40.298 vs ₹27.821; difference −₹12.477; 95% CI −₹14.155 to −₹10.799; p=5.50e−48, Holm p=1.65e−47. Scenario B difference −₹12.734/user.
- Shared store fixed expense is not treatment-caused in the randomized comparison. Per-order realized full margin is descriptive and must not be interpreted as incremental causal profit.
- Weekly frequency lift attenuates from +36.57% in week 1 to about −0.03% in week 8; treatment-minus-control weekly slope −0.003375 orders/user/week. This supports attenuation, not a psychological novelty mechanism. City interaction p-values are 0.321 for frequency and 0.604 for variable contribution; subgroup differences are not established.

## Daytime cohort and forecast

Daytime behavior is observational when conditioning on becoming a night customer. The selected night-customer cohort contains 8,968 people; 7,740 (86.31%) made a day order after launch and 6,224 made at least two. Its daytime order frequency is 3.454 prelaunch and 3.439 postlaunch over equal 56-day periods. This cannot establish causal cross-sell or cannibalization. The frozen randomized ITT daytime order difference is +0.03263 per assigned user (95% CI −0.02598 to +0.09124; p=0.275), which is inconclusive.

The forecast uses 56 post-launch daily observations through 2026-11-22, not pre-launch structural zeros. Four chronological rolling origins compare naive, seasonal naive, seven-day moving average and weekday-trend models; the seven-day moving average is selected for each city by MAE. The forecast is 14,152 portfolio orders (Bengaluru 4,892; Gurugram 2,476; Hyderabad 2,340; Mumbai 4,444), Nov 23–Dec 20, with conditional 80% interval 13,961–14,299. Four aligned residual blocks underlie the interval; model/policy uncertainty and true 28-day coverage are not established.

Under constant observed unit contribution and 28 nights of all 16 stores, forecast full contribution is −₹341,162 Scenario A and −₹381,421 Scenario B, against fixed cost ₹1,030,400. These are scenarios, not causal rollout estimates or forecasts of realized profit. Forecast pipeline tests check no leakage, forecast dates, nonnegative estimates, city/portfolio reconciliation and both financial scenarios.

## Dashboard and chatbot

The app has seven sections: Executive Overview, Profitability Lab, Experiment Lab, Operational Diagnostics, Daytime Customer Behavior, Demand Forecast and Ask the Data. The local scenario selector exists only in Profitability Lab and Demand Forecast; overview and operational KPIs are explicitly Scenario A; Experiment Lab presents both experiment accounting scenarios together. Dashboard calculations use weighted additive numerators/denominators. Repeat uses exact precomputed union counts for 45 city-union/assignment-arm combinations; unsupported partial-week/hour selections are not estimated. Experiment ITT keeps the original users and both arms; operational filters do not silently alter it.

Ask the Data routes validated intents to public aggregates and deterministic calculations; Gemini can classify and phrase only, not supply numeric results or execute SQL/Python. Regression coverage includes official questions, paraphrases, scenario follow-up, ranking distinctions, privacy refusal, injection and mocked provider failure. A live Gemini structured intent request was tested with the locally configured key and returned `contribution_per_order`, night/city ranking, ascending. The key was never printed. `.env` is ignored and untracked; Streamlit secrets are ignored. The public aggregate check found no customer/order ID columns or records. Operational numeric cells are above the documented minimum-count protections; overlap/subtraction risks are reduced by the supported aggregate design but public aggregate publication always carries residual disclosure risk.

After the audit commit was pushed, an actual shallow clone of the public repository at that SHA was created under `.tmp/`. It had no `.env`, raw data or processed Parquet; AppTest rendered all seven sections and accepted a night-profitability submission, a free-delivery economics question and its Scenario B contextual follow-up. Starting Streamlit from the clone returned health `ok`. The temporary clone used the already-installed local Python environment; a separate fresh dependency installation was not performed. Local clone validation does not prove the live Cloud deployment is current. The browser-access tool could not reach the listed Cloud URL; no screenshot or mobile review was performed.

## Defect corrections during this audit

1. **Smoke script caused pytest collection failure (implementation defect).** Its top-level file rename ran while imported and raced another smoke process. Wrapped execution in `main()` and an entrypoint guard. Full pytest and standalone simulation passed afterward.
2. **Forecast rerun dropped temporal limitation (report-generation defect).** Added the archived target window and cutoff statement to `src/forecast.py`; a report regression test asserts it persists. Forecast values did not change.
3. **Stale project status (documentation defect).** Updated `AGENTS.md`, README and `docs/PROJECT_STATUS.md` to reflect Phases 0–7F, archive limits and unverified Cloud deployment.

Details are recorded in `docs/AI_JUDGMENT_LOG.md`. No files were deleted. Current audit work is to be committed only after the final full validation gate; the final commit and remote SHA are reported separately.

## Commands executed

- `python scripts/run_pipeline.py` — 24 PASS, 0 FAIL.
- `python scripts/run_analysis.py` — 148 PASS, 0 FAIL.
- `python scripts/run_experiment.py` — 21 PASS; independent aggregate/privacy checks all PASS.
- `python scripts/run_daytime_analysis.py` — PASS; 20 cohort aggregate rows, all 42,000 assignments represented.
- `python scripts/run_forecast.py` — PASS; model selection and forecast outputs regenerated from the 56-day cutoff.
- `python -m pytest -q` — 69 passed, including the archived-warning regression test.
- `python scripts/test_dashboard_isolated.py` — 38 public files, seven sections rendered in 3.66 seconds, health `ok`, missing asset handled, private data not copied; total 9.43 seconds. This is an explicit public-file simulation, not a fresh Git clone.
- `python -m pip check` — no broken requirements.
- `git diff --check` — no whitespace errors; Git emitted only existing LF-to-CRLF working-copy notices.
- Live Gemini intent extraction — PASS; no credential printed.
- Shallow `git clone` of the public `main` at the pushed audit SHA — SHA matched; no private files; seven sections and three chatbot submissions (including Scenario B follow-up) passed; health `ok`.
