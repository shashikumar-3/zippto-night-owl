-- Canonical views are registered by src.finance.connect/load_financial_views.
-- A = literal cost sheet; B = refund-adjusted goods base.
SELECT hour_band,sum(gmv::DECIMAL(18,2))/count(*) aov_inr FROM orders WHERE since_launch GROUP BY hour_band ORDER BY hour_band;
