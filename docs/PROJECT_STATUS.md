# Project status

Updated 24 December 2026 (local project date).

## Phase status
- **Phase 0 — completed.** Windows Python 3.13 virtual environment, pinned dependencies, project layout and public GitHub repository are in place. The user supplied the extracted v1.1 data folder at `1797833337810-zippto_night_owl_v1.1/`; it is preserved in place and ignored by Git.
- **Phase 1 — completed.** All supplied documentation and nine files were inspected. Raw profiles, issue counts, relationship checks, metric contract and cleaning decisions are documented.
- **Phase 2 — completed.** DuckDB pipeline generated the canonical delivered-order Parquet and local lineage/reconciliation outputs. The automated hard gate passed 24/24 checks; pytest passed 4/4.
- **Phase 3 — not started.** Await user approval before unit economics or later work.

## Verified headline counts
- Raw transaction rows: 340,249.
- Duplicate transaction event rows removed after canonicalizing source time and city: 3,702.
- Raw UTC-stamped rows: 102,224.
- Cleaned delivered non-test orders: 316,981.
- Assigned experiment users preserved: 42,000 (20,902 control; 21,098 free delivery).
- Assigned users with zero delivered orders since launch: 4,420.
- Unique refund transactions reconciled to delivered orders: 10,005.

## Decisions and limitations
- `legacy_pos` timestamps end in `Z` and are parsed as UTC, then converted to IST. `app` timestamps are offset-free and treated as IST wall time. This interpretation is supported by the two source formats and the source-system field; all rows parse.
- Refund transaction IDs end in `-R` and were linked to base order IDs by removing that suffix. Distinct refund events are aggregated once; refund rows are not deleted as if they were order duplicates.
- The source dataset folder is user-provided and remains unmodified. The originally offered ZIP URL returned 403 during initial acquisition attempts; no archive was retained. The extracted files are sufficient and are recorded in the hash manifest.
- Dashboard, final financial answers, experiment inference and CFO memo are outside the current phase boundary.
- Submission UI asks for genuine commits across five days. This repository was created on 24 December, so authentic history cannot span five days before the stated 27 December deadline. No timestamps or history will be fabricated; continue genuine commits as work proceeds.

## Commands
```powershell
.\.venv\Scripts\python.exe scripts\run_pipeline.py
.\.venv\Scripts\python.exe -m pytest -q
```
