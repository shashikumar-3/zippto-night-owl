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

## Phase 6A-D verified corrections
The earlier Phase 6A completion response mixed day-only GMV/net GMV and on-time rate with the combined order count. Canonical data and cube math were correct: combined GMV is INR 97,003,805.44, net GMV INR 95,121,024.41, AOV INR 558.3724108, and on-time 119,702/173,726 = 68.9027549%. The earlier response's INR 478.06 AOV was unsupported. Independent band/full-window regression now checks actual canonical rows. No Phase 0-5 answer changed.
The earlier draft ignored arm selection for repeat counts, incorrectly accepted partial weeks, omitted empty-night ledger rows from its export, referenced nonexistent UI field names and mixed frozen experiment tables with operational filters. New ledger-based cubes preserve empty costs, exact 15-city-union queries cover both arms or either arm, unsupported repeat views are unavailable, and the experiment interface has separate controls. Actual data has zero multi-city customers; the union queries avoid depending on that property.
An earlier draft report generator had an unterminated f-string; the corrected generator compiled and ran. The earlier assertion that the experiment runner imported Plotly/Streamlit was not supported by inspected source and is withdrawn. During UI tests the initial test addressed radio controls by numeric position and selected a page name as a scenario. The test now identifies controls by key/label, matching the actual interface.

## Phase 6E final review record
Distinguish these defects: (1) the prior Phase 6A completion response was a reporting error: it paired day-only GMV/net GMV and day on-time with the full-window order count, producing an unsupported AOV of INR 478.06. (2) During dashboard drafts, repeat aggregation and unsupported partial windows, empty store-night accounting, ambiguous SQL column references, and UI field names/filter separation were implementation defects. Corrections are described above and in `docs/DASHBOARD_GUIDE.md`.

Final executed evidence: cleaning 24/24 checks; financial analysis 148/148; experiment analysis 21 checks; pytest 27 passed; isolated app rendered all four sections and health returned `ok`. Chrome reviewed overview/profitability and the screenshot tool captured 1960x887; no screenshot was stored, and narrow layout/peak memory were not measured. Exact-repeat outputs were independently checked against canonical grouped-customer queries; weighted KPIs were checked against order and ledger queries. Community Cloud initially required sign-in; after the user supplied the live URL, browser review verified the running dashboard. No additional AI error is claimed without reproducible evidence.

After push, a depth-1 GitHub clone at commit `1c544e29c3aead1b4e6a6ea761009563178eb784` installed declared requirements in a new venv. AppTest exercised all four sections plus scenario B, Mumbai, week 8 without exceptions; the clone Streamlit health endpoint returned `ok`. The cloned dashboard used its committed aggregate files and contained no raw input or customer-level Parquet.

The user supplied the live Streamlit URL. Browser review first saw the shell; after waiting, the deployed dashboard loaded. All four sections and the experiment recommendation were visible, and scenario B switched. This was a loading delay, not a code correction. Signed-out access was not separately tested.

## Phase 7 — confirmed implementation issues and checks

The first daytime cohort run failed because the cost table stores rider cost as text; the query was corrected with an explicit numeric cast, and scenario A/B contribution totals then reconciled with the canonical ledger. This was an implementation error, not a change to the cost source.

The first Ask the Data version had an indentation error in the experiment branch; pytest caught it at import and it was corrected. Tests then exposed intent-routing mistakes: an on-time day/night comparison was classified as night share, and a week 8 frequency query was not routed to the frozen weekly experiment result. The metric priority and weekly intent routing were corrected and covered with regression prompts. The assistant's phrasing for exact repeat now includes selected city scope. Daytime cross-band question routing was added after a natural-language smoke query returned a generic unsupported response. Verification is in `tests/test_ask_data.py`; it exercises 40 prompts, precise cohort counts, repeat numerator/denominator and unsupported-scope behavior.

The first isolated deployment harness copied only the original four-section code; it was updated to include `dashboard/ask.py` and exercise all seven sections. The observed run rendered seven sections, reported no missing-asset exception, and returned health `ok`. This is an isolated public-file simulation, not yet a fresh clone of the pushed Phase 7 commit. No screenshots or peak memory are claimed.

The first actual fresh-clone smoke attempt failed before app startup because `scripts/test_dashboard_isolated.py` created its nested `.tmp/public_dashboard_simulation` without creating `.tmp`. The script now uses `parents=True`; it will be rerun in a fresh clone to verify the fix. This was a deployment-test harness error, not an app dependency or data failure.
