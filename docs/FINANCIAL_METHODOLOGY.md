# Financial methodology — Phases 3 and 4

## Scope and source evidence

All business results use the single cleaned delivered-order source, with IST placement times and launch inclusive at 2026-09-28 00:00. Refunds follow the original order's city and placement date, not a separate refund processing date. No experiment significance, dashboard or CFO memo is produced in these phases.

The source `cost_sheet.json` contains exactly:

- `gross_margin_on_goods`: 0.22.
- `packaging_cost_per_order`: 7.0 INR.
- `night_store_cost_per_store_per_night_inr`: 2300.0 INR.
- `notes`: “Net revenue = 22% of (GMV - discount) + delivery fee. Night store cost applies to night-enabled stores for every night (00:00-04:00 IST) since launch, spread over that store-night's orders.”

The hourly CSV charges INR 58 at hours 0–3, INR 42 at 4–5 and 22–23, and INR 34 at 6–21. Rider and packaging costs apply to every delivered order. These are contribution margins under the supplied cost model, not company net profit: no other overhead, tax or capital costs are supplied.

## Two explicit interpretations

A (primary, literal source): goods contribution = 0.22 × (GMV - discount).

B (refund-adjusted sensitivity): goods contribution = 0.22 × (GMV - discount - refunded GMV).

For either scenario, variable contribution = goods contribution + delivery fees - rider expense - packaging. Full contribution = variable contribution - complete applicable night-store cost.

A is primary because it follows the only explicit official revenue formula. B assumes each refunded rupee reverses 22 paise of goods contribution, with no separate adjustment to discounts, delivery fees, rider or packaging expense. The source does not state those refund accounting policies; B is a sensitivity, not a claimed accounting fact. We never subtract 100% of refunds from a 22% revenue model. The difference A minus B is exactly 22% of refunded GMV. Net GMV = GMV - refunds in both scenarios; it is not platform revenue. The displayed GMV/refund/net-GMV waterfall includes informational steps: in A, refunds are not a revenue deduction.

## Complete operating calendar

README documents 16 weeks beginning 3 August 2026. That yields a final observation date of 22 November 2026 inclusive. Observed cleaned dates match both endpoints. The post-launch operating horizon is 28 September through 22 November: 56 complete nights, including the last date's 00:00–04:00 window.

Cross-join the actual 16 night-enabled stores with all 56 dates: 896 store-nights, INR 2,060,800. The store dimension supplies the cost city. Eligibility is static because no opening/closing schedule or changes are provided. Date-key uniqueness and exact agreement with a separately enumerated Python calendar are checked. The calendar is created before joining order counts. In this dataset there are zero empty store-nights, so unattributable cost is INR 0 and all INR 2,060,800 is allocated to orders. Zero-order exposure is 0%, not an assumed exclusion. Synthetic production tests explicitly cover an empty night.

## Ledger and allocation convention

`data/processed/financial_ledger.parquet` is the canonical downstream financial source. One `order` entry represents each post-launch delivered order. It includes variable revenue/cost components and an allocated share of its own store-night's cost. Day orders receive zero night cost. For a nonempty eligible night, shares are equal across delivered orders; the last order by order ID absorbs the sub-paise rounding residual. Shares use DECIMAL(24,12). This is a visualization convention, not an order-level expense transaction.

For an empty night, four `zero_order_fixed_cost` entries carry INR 575 each, one per night hour, with `order_count=0` and group `unattributed`. Thus costs never disappear from sums and no division by zero is needed. Count orders with `sum(order_count)`, never `count(*)`. Do not join the calendar's cost onto every ledger order and sum it again.

City and week filters select their own actual stores/dates, so period fixed costs remain economically meaningful. Hour filters show allocated cost, not the avoidable cost of closing that hour. Experiment-group filters show accounting allocations based on realized orders; more orders receive more shared cost. These are not causal treatment expenses. Retain `unattributed` when reconciling groups. Removing a group does not remove the underlying store operation. Revenue, variable costs and allocated margin are labelled separately in the experiment waterfall; Phase 5 must use an appropriate causal cost estimand.

All six waterfall grains reconcile to the same total: band, city, hour, launch week, experiment group, and night store/date. Per-order values use aggregate amounts / aggregate order counts. Aggregated zero-order-only groups have null per-order values.

## Numeric precision and independent review

Canonical cleaning amounts are DOUBLE from earlier phases. The financial boundary casts source two-decimal money to DECIMAL(18,2); independent Python converts to Decimal and quantizes to paise. Goods contribution retains four decimal places, since multiplying paise by 22% produces fractions of a paisa. Do not round each order to whole paise before summing. SQL divisions produce presentation ratios; tests compare to independent Decimal ratios at absolute tolerance 0.000001. Counts, calendar costs and per-store allocation sums are exact. Differences and tolerances are recorded individually in `outputs/validation/financial_checks.csv`.

The independent verifier streams Parquet batches of 4096 rows, builds Python sums and customer counters, reads cost inputs separately, enumerates the calendar with datetime, and recomputes every question. Q10 also independently scans raw CSV using normalized Python signatures and a disk-backed SQLite uniqueness table; Q11 independently counts raw Z timestamps. No full-table Pandas copies are used. Complete supplied source hashes are checked against the previous manifest before the cleaning run replaces it.

## Differentiators and limits

`break_even.csv` uses ceil(total city night fixed cost / observed city average variable contribution). It estimates total orders required over the same 56 nights and four eligible stores per city. AOV, discount mix, refund rates, delivery-fee mix, rider cost and packaging per order remain constant; no capacity steps, demand response, or uncertainty model is inferred. A nonpositive variable contribution would yield no finite break-even estimate (null). Observed costs and scenarios are not causal predictions.

Concentration outputs show negative components divided by total gross losses within the selected grain. This differs from a share of net loss if profitable components offset losses. Hour conclusions depend on the disclosed allocation convention. Store-night tables retain valid low-volume nights without trimming outliers.

Refund sensitivity changes margins but not the sign of night/day profitability or the city per-order ranking. See the generated answer report and financial CSVs for numerical evidence. No claim of long-term habit, statistical significance or business-wide profitability is supported by these phases alone.

## Reproduction and code map

1. `scripts/run_pipeline.py` runs cleaning and the existing hard quality gate.
2. `scripts/run_analysis.py` calls `src/finance.py` then `src/answers.py`.
3. `python -m pytest -q` runs production cleaning and financial edge fixtures.

`normalize_events` and `build_clean_orders` in `src/clean.py` are shared by source processing and synthetic tests. `allocate_ledger` in `src/finance.py` is tested directly with nonempty and empty store-nights. `connect`/`load_financial_views` register the canonical views required by q01–q12. Individual SQL files have no user parameters. `src/answers.py` embeds the executed SQL and independently checked values in the answer table and Markdown report.
