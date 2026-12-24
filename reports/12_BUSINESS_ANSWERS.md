# Twelve official business answers

All queries use the canonical cleaned delivered orders. Amounts below retain calculation precision in CSV/JSON; interpretation A is the literal cost sheet, B deducts refunds from the goods contribution base. Both include the complete fixed-cost calendar.

## 1. How many **delivered orders** are there after cleaning (all 16 weeks)?

delivered_orders=316981

Validated delivered population across all 16 weeks.

Units: orders. Validation: PASS (independent Python). Official time/status definitions; all assigned users retained in Q12.

Query: [q01.sql](../sql/q01.sql)

```sql
-- Canonical views are registered by src.finance.connect/load_financial_views.
-- A = literal cost sheet; B = refund-adjusted goods base.
SELECT count(*) delivered_orders FROM orders;
```

## 2. What is the **net GMV** (GMV minus refunds) by city since launch? Rank the cities.

city_rank=1, city=Bengaluru, net_gmv_inr=32123771.74; city_rank=2, city=Mumbai, net_gmv_inr=29164027.49; city_rank=3, city=Gurugram, net_gmv_inr=17017372.66; city_rank=4, city=Hyderabad, net_gmv_inr=16815852.52

Ranks business volume after linked refunds; not revenue or profit.

Units: INR. Validation: PASS (independent Python). Official time/status definitions; all assigned users retained in Q12.

Query: [q02.sql](../sql/q02.sql)

```sql
-- Canonical views are registered by src.finance.connect/load_financial_views.
-- A = literal cost sheet; B = refund-adjusted goods base.
SELECT row_number() OVER(ORDER BY sum(net_gmv::DECIMAL(18,2)) DESC) city_rank,city,sum(net_gmv::DECIMAL(18,2)) net_gmv_inr FROM orders WHERE since_launch GROUP BY city ORDER BY city_rank;
```

## 3. What **share of orders** since launch are night orders (%)?

night_orders=29343, all_orders=173726, night_share_pct=16.890391

Night orders are a minority of post-launch deliveries.

Units: percent. Validation: PASS (independent Python). Official time/status definitions; all assigned users retained in Q12.

Query: [q03.sql](../sql/q03.sql)

```sql
-- Canonical views are registered by src.finance.connect/load_financial_views.
-- A = literal cost sheet; B = refund-adjusted goods base.
SELECT count(*) FILTER(WHERE hour_band='night') night_orders,count(*) all_orders,100.0*count(*) FILTER(WHERE hour_band='night')/count(*) night_share_pct FROM orders WHERE since_launch;
```

## 4. What is the **average order value** (GMV) of night orders and of day orders since launch?

hour_band=day, aov_inr=575.300771; hour_band=night, aov_inr=475.075972

Night baskets are smaller than day baskets.

Units: INR/order. Validation: PASS (independent Python). Official time/status definitions; all assigned users retained in Q12.

Query: [q04.sql](../sql/q04.sql)

```sql
-- Canonical views are registered by src.finance.connect/load_financial_views.
-- A = literal cost sheet; B = refund-adjusted goods base.
SELECT hour_band,sum(gmv::DECIMAL(18,2))/count(*) aov_inr FROM orders WHERE since_launch GROUP BY hour_band ORDER BY hour_band;
```

## 5. What is the **on-time %** (delivered within the promised minutes) for night and for day orders since launch?

hour_band=day, on_time_orders=96136, eligible_orders=144383, on_time_pct=66.584016; hour_band=night, on_time_orders=23566, eligible_orders=29343, on_time_pct=80.312170

Night service meets the promise more often than day service (80.31% versus 66.58%).

Units: percent. Validation: PASS (independent Python). Official time/status definitions; all assigned users retained in Q12.

Query: [q05.sql](../sql/q05.sql)

```sql
-- Canonical views are registered by src.finance.connect/load_financial_views.
-- A = literal cost sheet; B = refund-adjusted goods base.
SELECT hour_band,count(*) FILTER(WHERE on_time) on_time_orders,count(*) eligible_orders,100.0*count(*) FILTER(WHERE on_time)/count(*) on_time_pct FROM orders WHERE since_launch GROUP BY hour_band ORDER BY hour_band;
```

## 6. What is the **contribution margin per order** for night and for day orders since launch (net revenue after discounts, minus rider cost, packaging and night store cost, including store-nights with no orders)?

hour_band=day, orders=144383, contribution_a_inr=14030313.759200000000, contribution_b_inr=13699481.554200000000, margin_per_order_a_inr=97.174278, margin_per_order_b_inr=94.882926; hour_band=night, orders=29343, contribution_a_inr=-631513.429600000000, contribution_b_inr=-714893.051200000000, margin_per_order_a_inr=-21.521775, margin_per_order_b_inr=-24.363325

Night delivery loses money after fixed store costs in both scenarios; day is positive.

Units: INR/order and INR total. Validation: PASS (independent Python). A primary: literal cost sheet; B: 22%*(GMV-discount-refunds)+fees. Refund policy remains unspecified.

Query: [q06.sql](../sql/q06.sql)

```sql
-- Canonical views are registered by src.finance.connect/load_financial_views.
-- A = literal cost sheet; B = refund-adjusted goods base.
SELECT hour_band,sum(order_count) orders,sum(contribution_a) contribution_a_inr,sum(contribution_b) contribution_b_inr,sum(contribution_a)/sum(order_count) margin_per_order_a_inr,sum(contribution_b)/sum(order_count) margin_per_order_b_inr FROM financial_ledger GROUP BY hour_band ORDER BY hour_band;
```

## 7. Which **city** has the most negative contribution margin per night order?

city=Hyderabad, margin_per_order_a_inr=-52.143089, margin_per_order_b_inr=-54.673072, worst_rank_a=1, worst_rank_b=1; city=Gurugram, margin_per_order_a_inr=-50.654696, margin_per_order_b_inr=-53.487670, worst_rank_a=2, worst_rank_b=2; city=Mumbai, margin_per_order_a_inr=-9.408401, margin_per_order_b_inr=-12.339003, worst_rank_a=3, worst_rank_b=3; city=Bengaluru, margin_per_order_a_inr=-1.769188, margin_per_order_b_inr=-4.692439, worst_rank_a=4, worst_rank_b=4

Hyderabad is worst per night order in both scenarios.

Units: INR/order. Validation: PASS (independent Python). A primary: literal cost sheet; B: 22%*(GMV-discount-refunds)+fees. Refund policy remains unspecified.

Query: [q07.sql](../sql/q07.sql)

```sql
-- Canonical views are registered by src.finance.connect/load_financial_views.
-- A = literal cost sheet; B = refund-adjusted goods base.
WITH city_margins AS (SELECT city,sum(contribution_a)/sum(order_count) margin_per_order_a_inr,sum(contribution_b)/sum(order_count) margin_per_order_b_inr FROM financial_ledger WHERE hour_band='night' GROUP BY city) SELECT *,rank() OVER(ORDER BY margin_per_order_a_inr) worst_rank_a,rank() OVER(ORDER BY margin_per_order_b_inr) worst_rank_b FROM city_margins ORDER BY worst_rank_a;
```

## 8. What is the **night repeat rate**: of customers with at least one night order since launch, what % placed 2 or more?

repeat_customers=7687, night_customers=8968, repeat_pct=85.715879

Repeat is descriptive; it does not prove habit caused by night availability.

Units: percent. Validation: PASS (independent Python). Official time/status definitions; all assigned users retained in Q12.

Query: [q08.sql](../sql/q08.sql)

```sql
-- Canonical views are registered by src.finance.connect/load_financial_views.
-- A = literal cost sheet; B = refund-adjusted goods base.
WITH frequency AS (SELECT customer_id,count(*) n FROM orders WHERE since_launch AND hour_band='night' GROUP BY customer_id) SELECT count(*) FILTER(WHERE n>=2) repeat_customers,count(*) night_customers,100.0*count(*) FILTER(WHERE n>=2)/count(*) repeat_pct FROM frequency;
```

## 9. What is the **refund rate** (refunded GMV as % of GMV) for night and for day orders since launch?

hour_band=day, refunds_inr=1503782.75, gmv_inr=83063651.18, refund_rate_pct=1.810398; hour_band=night, refunds_inr=378998.28, gmv_inr=13940154.26, refund_rate_pct=2.718752

Refunds are attributed to the original order and its hour band.

Units: percent and INR. Validation: PASS (independent Python). Official time/status definitions; all assigned users retained in Q12.

Query: [q09.sql](../sql/q09.sql)

```sql
-- Canonical views are registered by src.finance.connect/load_financial_views.
-- A = literal cost sheet; B = refund-adjusted goods base.
SELECT hour_band,sum(refunded_gmv::DECIMAL(18,2)) refunds_inr,sum(gmv::DECIMAL(18,2)) gmv_inr,100*sum(refunded_gmv::DECIMAL(18,2))/sum(gmv::DECIMAL(18,2)) refund_rate_pct FROM orders WHERE since_launch GROUP BY hour_band ORDER BY hour_band;
```

## 10. How many **duplicate order rows** did you remove?

duplicate_order_rows_removed=3702

Includes duplicate delivered, cancelled and refund event rows; excludes legitimate refund events.

Units: raw rows. Validation: PASS (independent Python). Official time/status definitions; all assigned users retained in Q12.

Query: [q10.sql](../sql/q10.sql)

```sql
-- Canonical views are registered by src.finance.connect/load_financial_views.
-- A = literal cost sheet; B = refund-adjusted goods base.
SELECT duplicate_order_rows_removed FROM cleaning_audit;
```

## 11. How many **raw rows** have timestamps stamped in UTC?

raw_utc_timestamp_rows=102224

Counted before any cleaning or exclusion.

Units: raw rows. Validation: PASS (independent Python). Official time/status definitions; all assigned users retained in Q12.

Query: [q11.sql](../sql/q11.sql)

```sql
-- Canonical views are registered by src.finance.connect/load_financial_views.
-- A = literal cost sheet; B = refund-adjusted goods base.
SELECT raw_utc_timestamp_rows FROM cleaning_audit;
```

## 12. Experiment: how many **night orders per assigned user** did the free-delivery group and the control group place since launch, and what is the % lift?

experiment_group=control, assigned_users=20902, night_orders=13589, orders_per_assigned_user=0.650129, lift_pct=14.854998; experiment_group=free_delivery, assigned_users=21098, night_orders=15754, orders_per_assigned_user=0.746706, lift_pct=14.854998

Descriptive assigned-user lift; causal inference and statistical uncertainty await Phase 5.

Units: orders/assigned user; percent lift. Validation: PASS (independent Python). Official time/status definitions; all assigned users retained in Q12.

Query: [q12.sql](../sql/q12.sql)

```sql
-- Canonical views are registered by src.finance.connect/load_financial_views.
-- A = literal cost sheet; B = refund-adjusted goods base.
WITH users AS (SELECT a.customer_id,a.experiment_group,count(o.order_id) night_orders FROM assignments a LEFT JOIN orders o ON a.customer_id=o.customer_id AND o.since_launch AND o.hour_band='night' GROUP BY a.customer_id,a.experiment_group), arms AS (SELECT experiment_group,count(*) assigned_users,sum(night_orders) night_orders,sum(night_orders)*1.0/count(*) orders_per_assigned_user FROM users GROUP BY experiment_group) SELECT *,100*(max(CASE WHEN experiment_group='free_delivery' THEN orders_per_assigned_user END) OVER()/max(CASE WHEN experiment_group='control' THEN orders_per_assigned_user END) OVER()-1) lift_pct FROM arms ORDER BY experiment_group;
```
