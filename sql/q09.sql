-- Canonical views are registered by src.finance.connect/load_financial_views.
-- A = literal cost sheet; B = refund-adjusted goods base.
SELECT hour_band,sum(refunded_gmv::DECIMAL(18,2)) refunds_inr,sum(gmv::DECIMAL(18,2)) gmv_inr,100*sum(refunded_gmv::DECIMAL(18,2))/sum(gmv::DECIMAL(18,2)) refund_rate_pct FROM orders WHERE since_launch GROUP BY hour_band ORDER BY hour_band;
