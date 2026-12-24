# Zippto Night Owl

A reproducible data quality and cleaning project for Zippto's late-night delivery analysis. Phases 0–2 are complete. The project has not yet calculated final business answers, built the dashboard or written the CFO memo.

## Current verified data

- 340,249 raw transaction rows.
- 3,702 duplicate transaction event rows removed after city and timezone normalization.
- 102,224 raw UTC-stamped rows converted to IST.
- 316,981 unique cleaned delivered, non-test orders.
- 42,000 experiment assignments retained, including users with zero orders.
- 24 automated validation checks and 4 pytest checks pass.

See `docs/DATA_AUDIT.md`, `docs/CLEANING_DECISIONS.md` and `docs/METRIC_CONTRACT.md` for evidence and definitions. The canonical local fact is `data/processed/cleaned_delivered_orders.parquet`.

## Setup and run

Place the extracted v1.1 source folder named `1797833337810-zippto_night_owl_v1.1` beside this README. Raw data and processed Parquet are excluded from Git.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe scripts\run_pipeline.py
.\.venv\Scripts\python.exe -m pytest -q
```

The downloader in `scripts/download_data.py` uses the official URL. In the current environment that endpoint returned HTTP 403; the supplied extracted files were used instead. The pipeline writes source hashes, audit tables, a row-by-row reconciliation ledger, a quality-impact table and the cleaned Parquet outputs.

## Scope boundary

This repository currently covers environment setup, forensic data audit and cleaning/validation only. Unit economics, experiment inference, dashboard, forecast, chat and CFO report are future phases. Q6 refund treatment is explicitly flagged for review in the metric contract before margin is calculated.
