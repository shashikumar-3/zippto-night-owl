-- Canonical views are registered by src.finance.connect/load_financial_views.
-- A = literal cost sheet; B = refund-adjusted goods base.
SELECT hour_band,count(*) FILTER(WHERE on_time) on_time_orders,count(*) eligible_orders,100.0*count(*) FILTER(WHERE on_time)/count(*) on_time_pct FROM orders WHERE since_launch GROUP BY hour_band ORDER BY hour_band;
