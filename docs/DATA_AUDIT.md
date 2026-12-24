# Data audit

## Inventory and profiling
The source manifest `outputs/audit/source_manifest.json` records nine file names, sizes, SHA-256 hashes and CSV row counts. `outputs/audit/raw_profile.csv` records each tabular column's DuckDB inferred type, null/blank count and distinct count. The nine source files total 39,363,199 bytes. The dataset includes 340,249 order transaction rows from 3 August through 23 November 2026, 42,000 customers, 28 stores, 240 riders and 42,000 experiment assignments.

The raw order status counts are 321,328 `DELIVERED`, 10,128 `REFUNDED`, and 8,793 `CANCELLED`. Raw city values have 13 spellings/case/whitespace forms. Every one maps to one of the four canonical city values in `stores.csv`.

## Findings

| Finding | Affected raw rows | Evidence and treatment |
|---|---:|---|
| Duplicate transaction events | 3,702 | Repeated event rows match on transaction ID, status, customer/store/rider, normalized city/time, amounts, promo and delivery values. Keep first source row deterministically. This catches exact repeats and cloned rows expressed once as UTC and once as IST or with city aliases. Refund transaction events are included in this duplicate count only when they are the same event. |
| UTC timestamp rows | 102,224 | Rows have an explicit `Z` suffix in `created_at` and `source_system=legacy_pos`. Convert UTC instants to IST. |
| Naive app timestamps | 238,025 | `source_system=app` rows have no timezone suffix; treat as IST wall time. Both source-system formats parse without failures. |
| Noncanonical city labels | 102,359 | 13 raw labels become 4 values using explicit city aliases. Store and customer city checks show zero mismatches. |
| Test rows | 917 raw; 900 unique dispositions | `is_test` evidence. 886 raw test rows say delivered, 31 cancelled, with 17 duplicate event rows overlapping those counts. All unique test events are excluded; 900 rows receive the test disposition in the exclusive ledger. |
| Refund transactions | 10,128 raw; 10,005 unique | All are negative GMV with `REFUNDED` status. IDs use `-R`; remove the suffix to link to the original order. Keep unique refund transactions, aggregate positive refund amount once per base order. No refund-to-delivered-original or over-GMV cases remain unresolved. |
| Non-delivered records | 8,793 raw statuses; 8,661 ledger rows | Cancelled rows are retained in the row ledger and excluded from delivered-order analysis. Test and duplicate dispositions take precedence in the mutually exclusive ledger. |
| Missing customer reference | 917 | All 917 rows are test records; zero cleaned delivered orders are missing a customer. Store and rider references have zero missing rows. |
| Invalid numeric/delivery values | 0 | No failed GMV/discount/fee conversion, nonpositive promised duration or negative delivered duration was found. No outlier was removed. |
| Unknown statuses, cities or timestamp parses | 0 | All status values are among the three listed; all 13 city values map; all timestamps parse. |
| Experiment assignment conflicts | 0 | 42,000 unique assigned customers, 20,902 control and 21,098 free delivery. Every assignment customer exists in the customer dimension. |

## Timestamp and boundary audit
For UTC rows, converting to IST changes night/day classification for 17,710 rows and changes launch-side classification for 201 rows. Synthetic checks cover 23:59:59, 00:00:00, 03:59:59, 04:00:00, UTC date rollover and inclusive launch time. The source date coverage spans 16 weeks as described in the README.

## Relationships and costs
`outputs/audit/relationship_checks.csv` records unmatched keys, duplicate assignment keys, refund orphans and order key uniqueness. All checks are zero after accounting for test-only customer orphans. The refund transaction to base order relationship is one-to-one for this dataset after event deduplication; aggregate refunds before joining to orders to prevent any fanout if future data includes multiple partial refunds. Joining customers, stores, riders or assignments to cleaned orders preserves the 316,981 order count.

The cost sheet specifies 22% goods margin, ₹7 packaging per order, ₹2,300 per night-enabled store per night and the rider cost by hour. Four stores per city are marked night-enabled (16 total). Cost allocation and contribution margin calculations are explicitly deferred to Phase 3.

## Row reconciliation
`outputs/audit/row_reconciliation.csv` has one line per raw row and one mutually exclusive disposition. `cleaning_waterfall.csv` is its aggregate. Counts sum exactly to 340,249: 3,702 removed duplicate events; 900 test events excluded; 8,661 non-delivered rows excluded; 10,005 refund transactions incorporated; 316,981 retained delivered orders. Overlapping issue counts in the issue register are not added to this waterfall.

See `outputs/audit/data_quality_impact.csv` for isolated correction impacts. These counterfactuals are dirty-data effects, not business answer metrics.
