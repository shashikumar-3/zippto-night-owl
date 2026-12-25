# AI judgment log

## 2026-12-24 — audit and cleaning
- AI assistance: profiled source files, proposed duplicate and refund parsing, implemented DuckDB pipeline, and created SQL/Python validations.
- Evidence checked: README/questions and cost files; raw timestamp patterns by `source_system`; repeated transaction groups; store/city dimensions; refund IDs and amounts; source row counts and checksums.
- Actual initial implementation error: first draft deduplicated only byte-identical source rows and linked refund IDs directly to `order_id`. A first execution showed cleaned delivered IDs still repeated; inspection showed duplicate copies differ only by UTC/IST representation or city spelling, and refund IDs end in `-R`. The duplicate rule was changed to compare normalized business fields and the refund key was changed to the base order ID. The final ledger balanced and the duplicate, refund and key uniqueness checks passed.
- A second actual implementation error: a test expected one row per order before recognizing the duplicate event treatment; the failed validation was retained during development, diagnosed against example rows, and fixed using evidence. Final result passes 20 quality checks and 4 pytest tests.
- Human decision: the user supplied the extracted v1.1 folder and directed that it be checked. The original dataset URL gave HTTP 403, so the extracted files were used and not modified.
- Remaining uncertainty: Q6 asks net revenue after discounts; the cost sheet formula is `22%*(GMV-discount)+delivery_fee` and does not explicitly state whether refunds reduce revenue. This is marked pending in the metric contract, not silently decided.
- No participant manual review or judgment is claimed beyond the explicit user direction and evidence recorded above.

## Phases 3-4
See [actual assistance, errors and corrections](AI_REVIEW_PHASES_3_4.md). The earlier 20-check sentence describes an intermediate development state; the Phase 2 final gate is 24 checks.

## Phase 5 actual corrections
The abandoned draft bootstrap added arm means instead of treatment minus control and contained hardcoded calculation denominators. Replaced it with a shared user-level ratio/mean function, actual assignment masks and tests against SciPy plus a known constant-difference fixture. A syntax error in the initial draft was also corrected. AI implemented and checked SQL aggregation, bootstrap, balance, exploratory interactions and reporting. No human manual verification is claimed.
