-- Canonical views are registered by src.finance.connect/load_financial_views.
-- A = literal cost sheet; B = refund-adjusted goods base.
SELECT hour_band,sum(order_count) orders,sum(contribution_a) contribution_a_inr,sum(contribution_b) contribution_b_inr,sum(contribution_a)/sum(order_count) margin_per_order_a_inr,sum(contribution_b)/sum(order_count) margin_per_order_b_inr FROM financial_ledger GROUP BY hour_band ORDER BY hour_band;
