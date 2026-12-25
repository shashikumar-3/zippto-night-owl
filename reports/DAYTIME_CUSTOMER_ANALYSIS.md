# Daytime customer behavior

All originally assigned users are retained, including zero-order users. The pre window is August 3?September 27 and the post window September 28?November 22 (56 days each). All customers signed up by August 3 and assignment is dated September 28. City is customer home city. Cohorts are defined by >=1 post-launch night order; this retrospective classification is subject to selection bias.

| Cohort | Period | Users | Day orders/user | GMV INR | AOV INR | Contribution A INR | Contribution B INR |
|---|---|---:|---:|---:|---:|---:|---:|
| night_customer | post_launch_day | 8968 | 3.4391 | 17,725,652.68 | 574.72 | 2,994,253.27 | 2,921,782.11 |
| night_customer | pre_launch_day | 8968 | 3.4539 | 17,855,995.51 | 576.46 | 3,014,921.82 | 2,941,594.11 |
| no_night_order | post_launch_day | 33032 | 3.4373 | 65,337,998.50 | 575.46 | 11,036,060.49 | 10,777,699.44 |
| no_night_order | pre_launch_day | 33032 | 3.3991 | 64,771,405.25 | 576.87 | 10,949,181.84 | 10,694,319.62 |

## Retention and repeat

Retention is users active by day in both windows / users active by day before launch. Repeat is >=2 daytime orders / active daytime users within the same window. Cross-band post-launch activity is not retention.
- night_customer: retained 7032/7775 (90.44%); post day-active 7740/8968; repeat day customers 6224.
- no_night_order: retained 25715/28469 (90.33%); post day-active 28612/33032; repeat day customers 22931.

## Randomized purchasing effects (frozen Phase 5 ITT)

- day_orders: control 3.42130, treatment 3.45393; difference +0.03263 orders/assigned user; 95% CI [-0.02598, +0.09124], raw p=0.27517. Exploratory outcome.
- overall_orders: control 4.07143, treatment 4.20064; difference +0.12921 orders/assigned user; 95% CI [+0.06353, +0.19488], raw p=0.00011548. Exploratory outcome.

The night cohort shows little change in daytime frequency. Randomized daytime evidence is inconclusive; the overall frequency effect is positive. This does not establish cannibalization or rule out a small daytime effect. Self-selected cohort differences are not causal, and seasonal changes may influence pre/post comparisons. See the Phase 5 methodology for user-level inference.

## City differences

| City | Night cohort day orders/user change | No-night cohort change |
|---|---:|---:|
| Bengaluru | +0.0295 | +0.0179 |
| Gurugram | -0.0960 | +0.0267 |
| Hyderabad | -0.0346 | +0.0395 |
| Mumbai | -0.0066 | +0.0673 |

## Financial scope and reproduction

Day contribution applies the supplied cost sheet in both windows. Pre-launch values assume these costs also held before launch; they are not independently observed historical costs. Day orders carry no night fixed expense. Post-launch sums reconcile independently to the canonical financial ledger in both scenarios. Scenario B reduces the goods contribution base by refunds. Company overhead and day store cost are unspecified.

Run `python scripts/run_daytime_analysis.py`. Production SQL is in that script. Tests: `tests/test_daytime_bonus.py`. Public tables: `bonus_daytime_cohorts.csv`, `bonus_retention.csv`, `bonus_phase5_itt_daytime.csv`. All exported cohort cells have at least five users.
