-- Canonical views are registered by src.finance.connect/load_financial_views.
-- A = literal cost sheet; B = refund-adjusted goods base.
WITH frequency AS (SELECT customer_id,count(*) n FROM orders WHERE since_launch AND hour_band='night' GROUP BY customer_id) SELECT count(*) FILTER(WHERE n>=2) repeat_customers,count(*) night_customers,100.0*count(*) FILTER(WHERE n>=2)/count(*) repeat_pct FROM frequency;
