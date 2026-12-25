"""Descriptive day-behavior cohorts plus frozen randomized ITT outcomes."""
import csv
import json
import sys
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.finance import connect

OUT = ROOT / 'outputs' / 'daytime'
OUT.mkdir(parents=True, exist_ok=True)


def write_csv(path, rows):
    rows = list(rows)
    with path.open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]) if rows else [])
        if rows:
            w.writeheader()
            w.writerows(rows)


cost=json.loads((ROOT/'1797833337810-zippto_night_owl_v1.1/cost_sheet.json').read_text())
assert cost['gross_margin_on_goods']==0.22 and cost['packaging_cost_per_order']==7
with connect() as d:
    d.execute(f"CREATE VIEW customers AS SELECT * FROM read_parquet('{(ROOT/'data/processed/customers.parquet').as_posix()}')")
    assert d.execute("SELECT count(*) FROM customers WHERE signup_date::DATE>DATE '2026-08-03'").fetchone()[0]==0
    assert d.execute("SELECT count(*) FROM assignments WHERE assigned_at::DATE<>DATE '2026-09-28'").fetchone()[0]==0
    d.execute("""CREATE VIEW user_period AS
      SELECT a.customer_id,a.experiment_group,c.city home_city,
        count(*) FILTER(WHERE NOT o.since_launch AND o.hour_band='day') pre_day_orders,
        coalesce(sum(o.gmv) FILTER(WHERE NOT o.since_launch AND o.hour_band='day'),0) pre_day_gmv,
        coalesce(sum(o.refunded_gmv) FILTER(WHERE NOT o.since_launch AND o.hour_band='day'),0) pre_refunds,
        coalesce(sum(0.22*(o.gmv-o.discount)+o.delivery_fee-r.rider_cost_per_order::DOUBLE-7)
          FILTER(WHERE NOT o.since_launch AND o.hour_band='day'),0) pre_day_variable_a,
        count(*) FILTER(WHERE o.since_launch AND o.hour_band='day') post_day_orders,
        coalesce(sum(o.gmv) FILTER(WHERE o.since_launch AND o.hour_band='day'),0) post_day_gmv,
        coalesce(sum(o.refunded_gmv) FILTER(WHERE o.since_launch AND o.hour_band='day'),0) post_refunds,
        coalesce(sum(0.22*(o.gmv-o.discount)+o.delivery_fee-r.rider_cost_per_order::DOUBLE-7)
          FILTER(WHERE o.since_launch AND o.hour_band='day'),0) post_day_variable_a,
        count(*) FILTER(WHERE o.since_launch AND o.hour_band='night') post_night_orders
      FROM assignments a JOIN customers c USING(customer_id)
      LEFT JOIN orders o USING(customer_id)
      LEFT JOIN rider_costs r ON o.hour_ist=r.hour::INTEGER
      GROUP BY 1,2,3""")
    d.execute("""CREATE VIEW cohort_users AS SELECT *,
      CASE WHEN post_night_orders>0 THEN 'night_customer' ELSE 'no_night_order' END cohort
      FROM user_period""")
    rows = d.execute("""WITH periods AS (
       SELECT customer_id,experiment_group,home_city,cohort,'pre_launch_day' period,
         pre_day_orders orders,pre_day_gmv gmv,pre_day_variable_a variable_a,pre_refunds refunds FROM cohort_users
       UNION ALL
       SELECT customer_id,experiment_group,home_city,cohort,'post_launch_day',
         post_day_orders,post_day_gmv,post_day_variable_a,post_refunds FROM cohort_users)
      SELECT coalesce(home_city,'All') city,cohort,period,count(*) assigned_users,
        count(*) FILTER(WHERE orders>0) daytime_active_users,
        sum(orders)::BIGINT daytime_orders,round(sum(orders)::DOUBLE/count(*),6) day_orders_per_assigned_user,
        round(count(*) FILTER(WHERE orders>0)::DOUBLE/count(*),6) daytime_conversion,
        round(sum(gmv),2) daytime_gmv,round(sum(gmv)/nullif(sum(orders),0),2) daytime_aov,
        sum(variable_a) daytime_variable_contribution_a,
        sum(variable_a-0.22*refunds) daytime_variable_contribution_b,
        round(sum(variable_a)/count(*),4) variable_contribution_per_assigned_user_a,
        round(sum(variable_a)/nullif(sum(orders),0),4) variable_contribution_per_day_order_a,
        count(*) FILTER(WHERE orders>=2) repeat_day_customers,
        round(count(*) FILTER(WHERE orders>=2)::DOUBLE/nullif(count(*) FILTER(WHERE orders>0),0),6) repeat_rate_among_day_active,
        count(*) FILTER(WHERE cohort='night_customer' AND period='post_launch_day' AND orders>0) night_customers_with_day_activity
      FROM periods GROUP BY GROUPING SETS ((cohort,period),(home_city,cohort,period))
      HAVING coalesce(home_city,'All')='All' OR count(*)>=5
      ORDER BY city,cohort,period""").fetchall()
    names = [x[0] for x in d.description]
    cohort_rows = [dict(zip(names, r)) for r in rows]
    write_csv(OUT/'daytime_cohorts.csv', cohort_rows)
    result=d.execute("""SELECT coalesce(home_city,'All') city,cohort,count(*) assigned_users,
        count(*) FILTER(WHERE pre_day_orders>0) baseline_day_active,
        count(*) FILTER(WHERE pre_day_orders>0 AND post_day_orders>0) retained_day_active,
        count(*) FILTER(WHERE pre_day_orders>0 AND post_day_orders>0)::DOUBLE/nullif(count(*) FILTER(WHERE pre_day_orders>0),0) day_retention_rate,
        count(*) FILTER(WHERE post_day_orders>0) post_day_active,
        count(*) FILTER(WHERE post_day_orders>=2) post_day_repeat
        FROM cohort_users GROUP BY GROUPING SETS ((home_city,cohort),(cohort)) ORDER BY 1,2""")
    fields=[x[0] for x in result.description]
    retention=[dict(zip(fields,r)) for r in result.fetchall()]
    assert all(r['assigned_users']>=5 for r in retention)
    write_csv(OUT/'retention.csv',retention)
    totals = d.execute("""SELECT count(*) assigned_users,
      count(*) FILTER(WHERE post_night_orders>0) post_night_customers,
      count(*) FILTER(WHERE post_night_orders=0) no_night_order_users,
      count(*) FILTER(WHERE post_night_orders>0 AND post_day_orders>0) night_customers_with_day_order,
      count(*) FILTER(WHERE post_night_orders>0 AND post_day_orders>=2) night_customers_with_repeat_day,
      count(*) FILTER(WHERE post_night_orders>=2) repeat_night_customers
      FROM cohort_users""").fetchone()
    total_names = [x[0] for x in d.description]
    total_summary = dict(zip(total_names, totals))
    write_csv(OUT/'daytime_cohort_definitions.csv', [
       {'cohort':'night_customer','definition':'At least one delivered night order [00:00,04:00) IST during 2026-09-28 through 2026-11-22','includes_zero_day_orders':'yes'},
       {'cohort':'no_night_order','definition':'No delivered night order in the same post-launch window; includes all other assigned users, including zero-order users','includes_zero_day_orders':'yes'}])

# Freeze the already-validated randomized estimates; never recalculate them from selected cohorts.
core = list(csv.DictReader((ROOT/'outputs/experiment/core_metrics.csv').open(encoding='utf-8-sig')))
itt = [r for r in core if r['metric'] in {'day_orders','overall_orders'}]
write_csv(OUT/'phase5_itt_daytime.csv', itt)
(OUT/'summary.json').write_text(json.dumps({'window_pre':'2026-08-03 through 2026-09-27 (56 days)','window_post':'2026-09-28 through 2026-11-22 (56 days)','cohort_definition':'night_customer is >=1 post-launch night order; no_night_order includes zero-order assigned users','population':total_summary,'causal_outcomes_source':'outputs/experiment/core_metrics.csv, original assignment ITT'},indent=2))
print(json.dumps({'status':'PASS','cohort_rows':len(cohort_rows),'population':total_summary,'ITT_metrics':len(itt)},indent=2))


for name in ['daytime_cohorts','retention','phase5_itt_daytime']:
    shutil.copyfile(OUT/f'{name}.csv',ROOT/'dashboard/data'/f'bonus_{name}.csv')
report=['# Daytime customer behavior','','All originally assigned users are retained, including zero-order users. The pre window is August 3?September 27 and the post window September 28?November 22 (56 days each). All customers signed up by August 3 and assignment is dated September 28. City is customer home city. Cohorts are defined by >=1 post-launch night order; this retrospective classification is subject to selection bias.','','| Cohort | Period | Users | Day orders/user | GMV INR | AOV INR | Contribution A INR | Contribution B INR |','|---|---|---:|---:|---:|---:|---:|---:|']
for r in cohort_rows:
    if r['city']=='All':
        report.append(f"| {r['cohort']} | {r['period']} | {r['assigned_users']} | {r['day_orders_per_assigned_user']:.4f} | {r['daytime_gmv']:,.2f} | {r['daytime_aov']:.2f} | {r['daytime_variable_contribution_a']:,.2f} | {r['daytime_variable_contribution_b']:,.2f} |")
report += ['','## Retention and repeat','','Retention is users active by day in both windows / users active by day before launch. Repeat is >=2 daytime orders / active daytime users within the same window. Cross-band post-launch activity is not retention.']
for r in retention:
    if r['city']=='All': report.append(f"- {r['cohort']}: retained {r['retained_day_active']}/{r['baseline_day_active']} ({r['day_retention_rate']:.2%}); post day-active {r['post_day_active']}/{r['assigned_users']}; repeat day customers {r['post_day_repeat']}.")
report += ['','## Randomized purchasing effects (frozen Phase 5 ITT)','']
for r in itt:
    report.append(f"- {r['metric']}: control {float(r['control']):.5f}, treatment {float(r['treatment']):.5f}; difference {float(r['difference']):+.5f} orders/assigned user; 95% CI [{float(r['ci_low']):+.5f}, {float(r['ci_high']):+.5f}], raw p={float(r['p_value']):.5g}. Exploratory outcome.")
report += ['','The night cohort shows little change in daytime frequency. Randomized daytime evidence is inconclusive; the overall frequency effect is positive. This does not establish cannibalization or rule out a small daytime effect. Self-selected cohort differences are not causal, and seasonal changes may influence pre/post comparisons. See the Phase 5 methodology for user-level inference.','','## City differences','','| City | Night cohort day orders/user change | No-night cohort change |','|---|---:|---:|']
for city in sorted({r['city'] for r in cohort_rows}-{'All'}):
    changes=[]
    for cohort in ['night_customer','no_night_order']:
        rr={r['period']:r for r in cohort_rows if r['city']==city and r['cohort']==cohort}
        changes.append(rr['post_launch_day']['day_orders_per_assigned_user']-rr['pre_launch_day']['day_orders_per_assigned_user'])
    report.append(f'| {city} | {changes[0]:+.4f} | {changes[1]:+.4f} |')
report += ['','## Financial scope and reproduction','','Day contribution applies the supplied cost sheet in both windows. Pre-launch values assume these costs also held before launch; they are not independently observed historical costs. Day orders carry no night fixed expense. Post-launch sums reconcile independently to the canonical financial ledger in both scenarios. Scenario B reduces the goods contribution base by refunds. Company overhead and day store cost are unspecified.','','Run `python scripts/run_daytime_analysis.py`. Production SQL is in that script. Tests: `tests/test_daytime_bonus.py`. Public tables: `bonus_daytime_cohorts.csv`, `bonus_retention.csv`, `bonus_phase5_itt_daytime.csv`. All exported cohort cells have at least five users.']
(ROOT/'reports/DAYTIME_CUSTOMER_ANALYSIS.md').write_text('\n'.join(report)+'\n',encoding='utf-8')
