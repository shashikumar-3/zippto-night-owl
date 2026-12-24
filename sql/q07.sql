-- Canonical views are registered by src.finance.connect/load_financial_views.
-- A = literal cost sheet; B = refund-adjusted goods base.
WITH city_margins AS (SELECT city,sum(contribution_a)/sum(order_count) margin_per_order_a_inr,sum(contribution_b)/sum(order_count) margin_per_order_b_inr FROM financial_ledger WHERE hour_band='night' GROUP BY city) SELECT *,rank() OVER(ORDER BY margin_per_order_a_inr) worst_rank_a,rank() OVER(ORDER BY margin_per_order_b_inr) worst_rank_b FROM city_margins ORDER BY worst_rank_a;
