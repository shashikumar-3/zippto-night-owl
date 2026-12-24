# Metric contract for Phases 0–2

All definitions below follow `questions.md`. These are metric contracts; final grouped answer SQL is deferred to Phase 3 and later.

## Shared definitions
- Canonical fact: `data/processed/cleaned_delivered_orders.parquet`; one row per delivered non-test original order. `raw_row_id` points to the source row.
- Night/day: `hour_band='night'` for IST hours 0–3, and `day` otherwise. Interval is [00:00,04:00).
- Since launch: `since_launch=true`, based on inclusive IST timestamp `2026-09-28 00:00:00`.
- Delivered: canonical dataset includes source status `DELIVERED` only.
- Refund: positive `refunded_gmv` aggregated from unique negative `REFUNDED` rows, linked by stripping `-R` from transaction ID. `net_gmv=gmv-refunded_gmv`.

| # | Metric and numerator | Denominator / filter | Grouping / source | Missing and refund treatment |
|---:|---|---|---|---|
| 1 | Count of canonical order rows. | All dates; cleaned delivered orders. | One scalar; canonical Parquet. | All order IDs unique. |
| 2 | Sum of GMV less linked refunds (`net_gmv`). | Since launch, delivered orders. | City; canonical Parquet. | Refund is subtracted once; valid city required. |
| 3 | Count night orders divided by all orders. | Since launch, delivered orders. | One scalar percent; canonical Parquet. | No missing timestamps. |
| 4 | Sum GMV divided by order count. | Since launch, separately night and day. | Hour band; canonical Parquet. | Gross GMV as asked; refunds do not change AOV. |
| 5 | Orders with delivered minutes <= promised minutes divided by orders with both values. | Since launch, separately night and day. | Hour band; canonical Parquet. | Missing time values excluded from both numerator and denominator and reported. None in current delivered rows. |
| 6 | Sum of `0.22*(GMV-discount)+delivery_fee - rider_cost_by_hour - 7 - allocated_store_cost`. | Since launch; night/day; per order average. Store cost is allocated over each night-enabled store-night's orders and total cost includes zero-order store-nights. | Hour band and city; canonical orders, hourly rider sheet, stores and cost JSON. | Refunds affect net GMV? Pending exact financial interpretation: official cost sheet says revenue is 22% of (GMV-discount)+delivery fee, while question says net revenue after discounts. Refund deduction needs explicit financial formula alignment in Phase 3; do not silently substitute net GMV for discounted GMV. Store schedule is all nightly periods since launch for night-enabled stores per notes. |
| 7 | City-level night contribution margin per order from #6. | Since launch, night, delivered orders. | City; same future margin calculation. | Rank ascending; depends on #6 financial interpretation. |
| 8 | Customers with >=2 night orders divided by customers with >=1 night order. | Since launch, delivered night orders. | One scalar percent; customer IDs in canonical orders. | Count unique customers, not orders. |
| 9 | Sum refunded GMV divided by sum gross GMV. | Since launch, separately night and day; delivered orders. | Hour band; canonical Parquet. | Refunds linked to original order and assigned by original order hour band. |
| 10 | Count of raw transaction rows with duplicate event disposition. | Raw source rows before exclusions. | One scalar; row reconciliation. | Exact/cross-timezone/city-variant copies removed once; legitimate separate refunds retained. |
| 11 | Count raw rows whose source timestamp is explicitly UTC. | Raw source before dedupe. | One scalar; `orders.csv.created_at`. | Explicit `Z` or numeric offset; observed 102,224. |
| 12 | Night orders in each assigned experiment arm divided by assigned users in that arm; lift = free/control - 1. | Since launch. Denominator is all users assigned at launch, including zero-order users. | Experiment group; assignment left-joined to cleaned orders. | Preserve assignment table independently; ensure no assignment duplicates. |

## Experiment and dashboard contracts
The later experiment readout must evaluate assigned users, randomization balance, conversion, order frequency, AOV, margin, confidence intervals/significance and week-by-week novelty. Conversion denominator is all assigned customers; numerator is customers with >=1 qualifying order. Frequency is order count per assigned customer, retaining zero orders. AOV and margin are defined over orders but should also report coverage and arm denominator.

Dashboard order, GMV, AOV, margin/order, repeat and on-time metrics should use the canonical source and expose city, hour band, week and experiment group filters. Experiment filters must left join from assignment, not remove users without orders.

## Pending Phase 3 decision
Question 6 wording says “net revenue after discounts,” while the supplied cost sheet gives `22% * (GMV - discount) + delivery_fee` and does not explicitly say whether refunds reduce revenue. The source question separately calls net GMV “GMV minus refunds.” Before margin SQL, document whether refunds are deducted from revenue base or reported as a separate adjustment; compare both if the brief's wording remains ambiguous. The other cost inputs and night-store schedule are explicit in the cost sheet.
