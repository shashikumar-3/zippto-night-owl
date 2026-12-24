# Financial data contract

Local files are excluded from Git; public outputs are aggregates only.

| Source | Grain/key | Important columns and definitions |
|---|---|---|
| cleaned_delivered_orders.parquet | One delivered non-test order / order_id | Existing canonical gross/refund/net GMV and IST dimensions, all 16 weeks |
| store_nights.parquet | Eligible store_id + night_date | Store city, launch_week, delivered order_count, fixed_cost DECIMAL(18,2); includes empty nights |
| financial_ledger.parquet | Order ID, or empty-night store/date/hour | entry_type; nullable order_id only for empty costs; store/date/city/hour/week/group; order_count 1 or 0 |
| financial_ledger.parquet | Money columns | gmv, refunds, discount, delivery_fee, rider_cost, packaging_cost: DECIMAL; fixed_cost DECIMAL(24,12); derived net_gmv, goods_contribution_a/b, variable_contribution_a/b, contribution_a/b |

All ledger dates are post-launch. No customer identifiers are needed in the ledger; experiment group is joined with verified one-to-one assignments. Store-night calendar keys and all ledger monetary components are non-null. `unattributed` identifies shared costs on empty nights. Null per-order results mean zero orders, not zero cost. Exact physical schemas and row counts are recorded in `outputs/finance/schema_manifest.json`.

Never sum margin-per-order values; sum total contribution and divide by sum(order_count). Do not average city averages. Do not sum multiple waterfall output files together: they are alternate views of the same ledger. Use canonical Parquet and the SQL files for downstream calculations.
