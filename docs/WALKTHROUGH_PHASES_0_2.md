# Phase 0–2 walkthrough

## What the scripts do
- `src/config.py`: paths and resource settings. The pipeline uses DuckDB with 512 MB memory, one worker thread and `.tmp` for spill.
- `src/clean.py`: reads source CSVs as text to preserve exact strings; records hashes and profiles; parses timestamps using `source_system`; normalizes city aliases; identifies duplicate transaction events after normalization; aggregates linked refund transactions; creates the row disposition ledger; writes Parquet and audit outputs.
- `src/validate.py`: checks row balance, order uniqueness, delivered/test filtering, refund reconciliation, boundaries, dimensions, joins, assignments, source hashes and an independent Python UTC count. Four synthetic cases cover timestamps and duplicate/refund/test/zero-user semantics.
- `scripts/run_pipeline.py`: runs cleaning then the hard quality gate.
- `tests/`: verifies the generated validation report and synthetic checks.

## Why DuckDB
DuckDB can profile and transform 340k rows from CSV and write Parquet without loading full datasets into pandas. The source orders file is about 36.9 MB. Actual pipeline execution completed in about 9 seconds with 512 MB configured and one DuckDB thread on this machine. Peak process memory was not captured reliably, so no peak figure is claimed.

## Cleaning decisions
- Duplicate detection is in `src/clean.py` table `event_ranked`: it compares IDs, status, customer/store/rider, canonical city, IST timestamp, amounts, promotion and delivery fields, then keeps the lowest raw row ID. Raw exact-string-only comparison was insufficient because some copied rows use UTC vs IST text or different city aliases.
- Refund transaction IDs carry `-R`; `refund_rows` removes this suffix to connect the refund to its original. Refunds are separate transactions and are aggregated once. Deleting all repeated IDs would lose valid refunds.
- Timestamp parsing is in `normalized`: `legacy_pos` Z values are UTC instants converted to IST; offset-free `app` values are IST wall times. Keeping `created_at` as text first avoids the CSV parser applying one timezone to both forms.
- `row_reconciliation` assigns every raw row exactly one outcome. The row-level CSV uses source row number and disposition only; `cleaning_waterfall.csv` aggregates it. It balances to 340,249.

## Validation and assumptions
The pipeline passed 20/20 checks and pytest passed 4/4. Independent Python and DuckDB scans both found 102,224 UTC rows. Source hashes match before/after. One cost question remains for Phase 3: whether refunds reduce the formula revenue base; see `docs/METRIC_CONTRACT.md`.

## Code locations
Important rules are at `src/clean.py` timestamp/city expressions in `normalized`, transaction deduplication in `event_ranked`, refund linking in `refund_rows`, delivered view creation in `cleaned_orders`, and row dispositions in `row_reconciliation`. Check definitions are in `src/validate.py`.
