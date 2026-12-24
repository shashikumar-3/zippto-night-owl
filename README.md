# Zippto Night Owl

Reproducible analysis of late-night grocery delivery. Phases 0–4 are complete: forensic cleaning, reconciled unit economics and all twelve official answers. Night delivery loses INR 21.52 per order under the literal cost sheet, or INR 24.36 after reducing the goods contribution base for refunds. The full 896-store-night calendar is charged in both cases.

- [Twelve answers and executed SQL](reports/12_BUSINESS_ANSWERS.md)
- [Financial methodology and assumptions](docs/FINANCIAL_METHODOLOGY.md)
- [Machine-readable answer table](outputs/answers/answer_table.csv)
- [Financial waterfalls and scenario outputs](outputs/finance/)
- [Independent financial validation](outputs/validation/financial_checks.csv)
- [Cleaning audit](docs/DATA_AUDIT.md)
- [AI assistance and corrections](docs/AI_JUDGMENT_LOG.md)

## Reproduce

Place the unchanged official extracted v1.1 folder `1797833337810-zippto_night_owl_v1.1` in the project root. Source and customer-level Parquet stay local and are excluded from Git. The downloader's official URL is corrected; the earlier download failed and the user supplied extracted files.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe scripts\run_pipeline.py
.\.venv\Scripts\python.exe scripts\run_analysis.py
.\.venv\Scripts\python.exe -m pytest -q
```

DuckDB uses 512 MB and one thread with local spills. No full-table Pandas or GPU processing. No additional dependencies were needed for Phases 3–4. Pinned versions are in requirements-lock.txt.

Canonical delivered facts: `data/processed/cleaned_delivered_orders.parquet`. Canonical finances: `data/processed/financial_ledger.parquet` plus its complete `store_nights.parquet` calendar. The financial ledger contains explicit zero-order-cost rows when required; always sum `order_count` for order volumes. Experiment filters show allocated shared costs, not causal treatment expenses.

Phase 5 statistical experiment analysis, dashboard, forecast, chatbot and final CFO memo are not started. Refund accounting remains an explicitly documented two-scenario interpretation.
