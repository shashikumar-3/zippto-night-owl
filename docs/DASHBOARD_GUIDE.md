# Dashboard guide

Run from the repository root with `python -m streamlit run streamlit_app.py`. The deployed app reads committed aggregate assets under `dashboard/data/`; it does not scan local canonical datasets. `dashboard/logic.py` centralizes filtering, weighted KPIs and exact repeat lookup.

## Sections and filters
The dashboard has Executive Overview, Profitability Lab, Experiment Lab, Operational Diagnostics, Daytime Customer Behavior, Demand Forecast and Ask the Data. The sidebar filters operational views by city (multi-select), launch week, day/night band, experiment assignment group and accounting scenario A/B. Reset returns the defaults. Empty selections show an explicit empty state. The Experiment Lab intentionally ignores operational assignment-arm/week/hour controls and always retains both randomized arms; its own controls support global ITT, validated city subgroups and validated weekly summaries. Unsupported combined experiment estimates are not calculated. Bonus sections have independent scope controls and label their periods.

## KPI definitions
Counts and sums are additive. AOV is summed gross GMV divided by delivered orders. Contribution/order is total contribution divided by orders. On-time is on-time deliveries divided by eligible delivered orders. Refund rate is refunded GMV divided by gross GMV. Night share is night orders divided by selected orders. Ratios are recomputed after filtering, not averaged across groups.

Repeat rate is repeat night customers (at least two selected night orders) divided by night customers (at least one). Public exact counts are exported for each of the 15 nonempty city subsets and All/control/free-delivery assignment selections over the full eight-week window. Partial-week, day-band, or unsupported selections display unavailable. City counts are not summed because distinct customer groups can overlap in principle.

## Financial interpretation
Scenario A uses the literal source formula: 22% × (GMV − discount) + delivery fee. Scenario B subtracts refunds from the relevant goods base before applying the 22% contribution rate. Scenario B is a sensitivity because refund accounting is not explicit in the cost sheet. Both subtract rider, packaging and full applicable night store costs. Fixed costs are represented once in the financial ledger and allocated for filtered/hour/city reporting. An allocation is not an avoidable cost or causal effect. Full-horizon break-even scenarios hold observed variable contribution/order and fixed cost constant and are not forecasts.

## Experiment interpretation
Global ITT metrics use original assigned users, including people with zero orders. Both arms stay present. City-specific estimates are separate validated subgroups. Weekly estimates retain each week’s assigned population. Do not combine weekly intervals or p-values into an arbitrary multiweek ITT. Night AOV and active-customer metrics condition on realized orders and are descriptive, not unconditional causal effects. No shared fixed store expense is charged as a treatment-caused increment.

## Privacy
No customer, order, device or transaction rows are published. City/date diagnostics are grouped counts and require at least five orders. Avoid adding overlapping aggregates that enable subtraction to recover suppressed cells.

## Bonus sections

Daytime Customer Behavior compares equal 56-day windows and retrospective night-customer cohorts; these are associations, not causal estimates. It also displays the frozen Phase 5 randomized daytime and overall ITT outcomes with the full assigned-user denominator. Demand Forecast displays November 23–December 20, 2026, with 80% conditional residual-block intervals based on four aligned residual weeks. Scenario economics hold observed mix and all eligible 28 store nights constant. Ask the Data uses Gemini for schema-validated intent extraction when configured, then directly invokes the deterministic aggregate engine; provider/schema failures use deterministic fallback. It returns source, scope, units, scenario and limitations, and never asks Gemini to calculate values. See [Ask the Data guide](ASK_THE_DATA_GUIDE.md).
