# Project status

Updated 26 December 2026 after an independent end-to-end audit.

## Status

Phases 0–7F are implemented. The audit result is **PASS WITH LIMITATIONS**. The canonical cleaning, finance, official-answer, experiment, daytime and forecast analyses passed their available validators. The full local test suite passed 68 tests. The public-file Streamlit simulation rendered all seven sections and returned a healthy endpoint. A real local Gemini structured-intent request succeeded without exposing the credential.

The Streamlit Community Cloud URL is `https://zippto-night-owl-an.streamlit.app/`, but it was not accessible from the audit environment, so the current deployed revision and public interaction are not verified. Do not call the cloud deployment verified based on the repository or local smoke test. The local dashboard received a visual polish pass on 26 December: spacing, typography, responsive KPI cards, chart styling, navigation and business labels were refined. The full local suite then passed 69 tests, and the explicit public-file simulation rendered all seven sections and returned health `ok` in 21.8 seconds total (7.9 seconds to render). Browser screenshot review was unavailable.

## Verified analytical facts

- Raw order events: 340,249; duplicate rows removed: 3,702; raw UTC-stamped rows: 102,224.
- Cleaned delivered orders across the 16-week observation: 316,981.
- Post-launch delivered orders: 173,726; gross GMV: ₹97,003,805.44; net GMV: ₹95,121,024.41; AOV: ₹558.372411.
- Post-launch on-time rate: 119,702 / 173,726 = 68.902755%.
- Night orders: 29,343. Night repeat: 7,687 / 8,968 = 85.715879%.
- Eligible store-night calendar: 16 stores × 56 nights = 896; zero-order store-nights: 0; fixed expense: ₹2,060,800.
- Night full contribution: Scenario A −₹631,513.43 (−₹21.52/order); Scenario B −₹714,893.05 (−₹24.36/order). Variable and fully loaded contribution remain distinct.
- Experiment assignment: 42,000 users (20,902 control; 21,098 free delivery). Night frequency lift is 14.855%; Scenario A variable contribution effect is −₹12.48 per assigned user (95% CI −₹14.16 to −₹10.80).
- Daytime cohort: 7,740 / 8,968 night customers also placed a daytime order; descriptive only.
- Forecast archive: 14,152 expected portfolio night orders for 23 Nov–20 Dec 2026; conditional 80% interval 13,961–14,299. Data stops on 22 Nov, so target-period realized accuracy is unavailable.

Exact official answer details are in [reports/12_BUSINESS_ANSWERS.md](../reports/12_BUSINESS_ANSWERS.md); finance and experiment assumptions are in their methodology reports.

## Current release and audit evidence

- Local HEAD at audit start: `fe6125c172caf4ff1698b4e77c0052bb8c7c2be0`; `origin/main` matched it. Audit corrections were pushed; the final documentation commit SHA is reported in the audit response.
- A shallow clone of the pushed audit commit was verified without `.env`, raw data or processed Parquet. AppTest rendered all seven sections and passed night-profitability, experiment and Scenario B follow-up submissions; Streamlit health returned `ok`. The clone used the already installed Python environment, not a fresh dependency installation.
- Exact repeat calculations use the validated 45 city-union and experiment-arm combinations. Partial week/hour combinations remain unavailable.
- No Phase 8 work is authorized or started.

## Known limitations

- Streamlit Cloud is not independently reachable from this environment; user-side public deployment acceptance remains outstanding.
- No browser screenshot, mobile browser, peak-memory, or live Gemini response-phrasing review was performed in this audit. A live Gemini intent extraction was performed; numeric answers remain deterministic.
- Forecast intervals are conditional on four aligned residual blocks, and no target-period actuals are present.
- Scenario B is a sensitivity because source accounting does not definitively specify refund treatment.
