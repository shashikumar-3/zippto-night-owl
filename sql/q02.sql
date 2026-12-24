-- Canonical views are registered by src.finance.connect/load_financial_views.
-- A = literal cost sheet; B = refund-adjusted goods base.
SELECT row_number() OVER(ORDER BY sum(net_gmv::DECIMAL(18,2)) DESC) city_rank,city,sum(net_gmv::DECIMAL(18,2)) net_gmv_inr FROM orders WHERE since_launch GROUP BY city ORDER BY city_rank;
