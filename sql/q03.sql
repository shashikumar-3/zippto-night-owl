-- Canonical views are registered by src.finance.connect/load_financial_views.
-- A = literal cost sheet; B = refund-adjusted goods base.
SELECT count(*) FILTER(WHERE hour_band='night') night_orders,count(*) all_orders,100.0*count(*) FILTER(WHERE hour_band='night')/count(*) night_share_pct FROM orders WHERE since_launch;
