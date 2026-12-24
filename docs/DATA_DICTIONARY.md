# Data dictionary

The files are from the supplied extracted official v1.1 folder. CSV types below are DuckDB's observed type inference; `orders.csv` is loaded as text by the pipeline to preserve original timestamp strings and numeric values for audit.

| File | Rows | Columns | Purpose / schema |
|---|---:|---:|---|
| `orders.csv` | 340,249 | 15 | Transaction ledger: `order_id`, `customer_id`, `store_id`, `rider_id`, `city`, `created_at`, `source_system`, `status`, `gmv`, `discount`, `delivery_fee`, `promo_code`, `promised_minutes`, `delivered_minutes`, `is_test`. Inferred types: IDs/city/system/status/promo VARCHAR; created_at TIMESTAMP WITH TIME ZONE; GMV/discount/fee/delivered_minutes DOUBLE; promised_minutes BIGINT; is_test BOOLEAN. |
| `customers.csv` | 42,000 | 3 | `customer_id` VARCHAR, `city` VARCHAR, `signup_date` DATE. |
| `stores.csv` | 28 | 3 | `store_id` VARCHAR, `city` VARCHAR, `night_enabled` BOOLEAN. |
| `riders.csv` | 240 | 2 | `rider_id` VARCHAR, `city` VARCHAR. |
| `experiment_assignment.csv` | 42,000 | 3 | `customer_id` VARCHAR, `experiment_group` VARCHAR, `assigned_at` DATE. |
| `cost_rider_by_hour.csv` | 24 | 2 | `hour` BIGINT, `rider_cost_per_order` DOUBLE. |
| `cost_sheet.json` | — | — | Goods gross margin 22%; packaging ₹7/order; night store cost ₹2,300 per night-enabled store per night. Notes state store costs apply every night since launch, including nights with no orders. |
| `questions.md` | — | — | Official twelve questions and metric definitions. |
| `README.md` | — | — | Dataset version and source notes. |

## Canonical processed order source
`data/processed/cleaned_delivered_orders.parquet` has 316,981 rows and 29 columns. It preserves `raw_row_id`, raw timestamp/city references, canonical IST time/date/hour/band/launch flags, amounts, delivery timing and reconciled refund amounts. See `data/processed/schema_manifest.json` for actual types.

Other Parquet dimensions preserve every customer and experiment assignment (including zero-order users), plus stores, riders and hourly rider costs. Parquet files are local and excluded from Git.

## Key cardinalities
- `orders.customer_id` → `customers.customer_id`: many-to-one for valid orders. 917 raw order rows have no customer dimension record; all are marked test rows. No cleaned delivered order is unmatched.
- `orders.store_id` → `stores.store_id`: many-to-one; no unmatched raw store IDs.
- `orders.rider_id` → `riders.rider_id`: many-to-one; no unmatched raw rider IDs.
- `experiment_assignment.customer_id` → `customers.customer_id`: one-to-one; 42,000 assignments, no duplicate assignment keys or missing customer rows.
- Refund transaction IDs end with `-R`; remove this suffix to link to the original order ID. This transaction key is distinct from the original order key.
- The joins above do not multiply cleaned order rows.
