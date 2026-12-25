# Ask the Data

The dashboard's Ask the Data section is a deterministic natural-language query assistant. It reads only committed, privacy-safe aggregate CSV/JSON assets through `dashboard/logic.py`. It does not use an external model or API, and it never executes user SQL, Python, file paths, or database commands. The interface uses Streamlit chat history, suggested questions and a clear button. Answers lead with a readable result; scope and source are in an expander. The experiment profitability answer uses a compact decision card with dynamically retrieved uplift, contribution effect and scaled loss.

## Supported topics

- All twelve fixed-scope official answers, by asking `Q1` through `Q12`.
- Filtered delivered-order KPIs: orders, gross/net GMV, AOV, contribution, contribution per order, on-time rate, refund rate, night share, and exact night repeat rate.
- City names and aliases (Bengaluru/Bangalore/BLR, Gurugram/Gurgaon, Hyderabad/Hyd, Mumbai/Bombay), numbered launch weeks, day/night bands, experiment group, and scenario A/B where the underlying aggregate supports the combination.
- Experiment ITT results, supported single-city and single-week results, uncertainty, attenuation, and city interaction tests.
- Daytime cohort and retention summaries; four-week forecast and scenario economics.

Operational city filters refer to **order city**. Daytime cohort city refers to the customer's **home city** in the frozen cohort aggregate. Those populations must not be silently compared as the same geographic cut. City aliases and a few common misspellings are normalized, while unsupported locations are rejected.

## Scope and guardrails

Official question IDs retain their official scope. Repeat rate uses exact distinct counts from the 45 supported city-union/assignment-arm combinations; partial-week or hour-filtered repeat is unavailable. Experiment comparisons preserve both original assignment arms and zero-order users. A city or one-week ITT result is returned only from the frozen Phase 5 subgroup table. Unsupported multi-city/week inference is rejected. Conditional AOV is descriptive. Shared store fixed-cost allocations are not causal treatment costs.

Forecast questions return expected counts, not future actuals. Financial forecast answers hold historical variable mix and the eligible store-night operating calendar constant. Daytime night-customer cohorts are selected retrospectively and are descriptive, not causal.

If a question could mean gross GMV, net GMV, AOV, or contribution, the assistant asks which measure is intended. Unknown cities, unsupported filters, requests for customer/order records, SQL, credentials, or private files are refused. Answers show scope, units, source and limitations in the interface.

Follow-ups such as “What about Mumbai?” inherit only a prior supported operational metric. They cannot transform a fixed-scope official answer, a forecast or a randomized experiment result into an unvalidated city estimate. Scenario A/B follow-ups are accepted for financial metrics. Other ambiguous follow-ups request clarification. City-loss comparisons default to **night orders** and disclose this default; “per order” and “total loss” remain distinct. “Most profitable city” without a denominator asks whether the user means total contribution or contribution per order.

## Reproduction and tests

The router is `dashboard/ask.py`; the Streamlit entry point calls it from `streamlit_app.py`. Its supported question matrix and safety behavior are covered in `tests/test_ask_data.py`, including five actual browser acceptance failures and 56 city/band numeric cases. Run `python -m pytest -q tests/test_ask_data.py`.
