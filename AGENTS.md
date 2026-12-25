# Zippto Night Owl project instructions

## Project and resources
This is an individual Data Analyst (Gen AI) project in Windows/Python 3.13 with about 8 GB RAM. Use DuckDB with a 512 MB memory limit, one thread, and `.tmp` for disk spills. Avoid full-table Pandas copies, heavyweight dependencies, GPU requirements, and unnecessary rescans.

## Official definitions
Night is `[00:00,04:00)` IST. Launch is 2026-09-28 00:00 IST. The official twelve questions and definitions are in `docs/METRIC_CONTRACT.md`; answers are in `reports/12_BUSINESS_ANSWERS.md` with one query file per question. Official answers use cleaned delivered orders except questions explicitly referring to raw data. Refund rows are separate transactions linked to original orders.

## Canonical architecture
- Cleaning: `src/clean.py`, validation: `src/validate.py`, runner: `scripts/run_pipeline.py`.
- Canonical delivered facts: local `data/processed/cleaned_delivered_orders.parquet`.
- Canonical finances and store-night calendar: `src/finance.py` and local financial Parquet.
- Experiment: `src/experiment.py`, outputs under `outputs/experiment/`.
- Dashboard: `streamlit_app.py`, centralized calculations in `dashboard/logic.py`, optional Gemini intent client in `dashboard/gemini_client.py`, structured aggregate executor in `dashboard/intent_engine.py`, and deterministic fallback in `dashboard/ask.py`, public aggregate assets under `dashboard/data/`.
- Phase 7: daytime cohort analysis in `scripts/run_daytime_analysis.py`, forecast in `src/forecast.py` / `scripts/run_forecast.py`, assistant in `dashboard/ask.py`.
- Never publish raw datasets, customer-level Parquet, customer/order identifiers, credentials, or private transaction histories.

## Integrity and reporting
Preserve raw input hashes and lineage. Every raw transaction row must have one mutually exclusive ledger disposition. Issue counts may overlap and cannot be summed as removals. Do not remove refunds because an identifier repeats. Keep all assigned users including zero-order users. Prevent joins from multiplying orders. Never fabricate data, results, tests, resource measurements, AI mistakes, commits, or screenshots. Explain assumptions and code in plain English.

Use the canonical finance engine for financial outputs. Scenario A is the literal cost-sheet interpretation; scenario B reduces the goods contribution base by refunds. Retain both because the source does not settle refund accounting. Allocate fixed store-night expense once across the full calendar; allocated costs are not automatically avoidable or treatment-caused.

Dashboard calculations must aggregate numerators and denominators before calculating ratios. Exact repeat customer counts are supported only by exported exact city-union/arm queries for the full eight-week night window; do not sum distinct counts. Experiment global ITT retains original assignment denominators, both arms, and zero-order users. Do not apply order-dependent filters and label the result ITT. Unsupported estimates must be unavailable, not fabricated.

## Phase status and gates
Phases 0–6 are complete. Phase 7 bonus features cover daytime customer behavior (7A), four-week demand forecast (7B), Ask the Data (7C), and dashboard integration (7D). The final regression, privacy review, fresh-clone validation, Git publication and deployment check (7E) must be evidenced before calling Phase 7 complete. Forecast target dates have elapsed as of 2026-12-25, but no post-2026-11-22 actuals were supplied; describe it as an archived forecast-origin exercise. Preserve earlier analytical outputs and do not rebuild them unnecessarily.

## Validation and Git publication
For an authorized completed phase, run its complete relevant pipelines and tests, inspect intended public/staged files for privacy and secrets, fix failures, commit genuine completed work, push `origin/main`, fetch the remote, and verify local HEAD equals remote HEAD. Do not ask the user to push manually when authorization was already given. Do not commit unfinished or unrelated work. Report exact commands and observed results. A GitHub push is not proof of Streamlit deployment.

## Documentation
Keep `docs/PROJECT_STATUS.md` current. Record actual AI assistance, errors, causes, corrections, and verification in `docs/AI_JUDGMENT_LOG.md`; distinguish implementation defects from reporting mistakes. Preserve known limitations and do not claim participant manual review unless performed.


## Gemini assistant safeguards
Gemini is optional and only classifies user intent. Execute validated intent fields through `dashboard/intent_engine.py`; never convert model output into executable SQL/Python or let the model provide business numbers. Load `GEMINI_API_KEY` only from environment, ignored local `.env`, or Streamlit Secrets. Never print the key or include `.env` in Git. Use bounded question/context payloads, strict schema validation, short timeout, one retry and deterministic fallback. Preserve explicit refusal for individual records. Automated tests must set `ZIPTO_DISABLE_GEMINI=1` and use mocks; test real provider connectivity separately without displaying credentials.
