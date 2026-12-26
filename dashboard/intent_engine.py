"""Structured intent execution over the validated public aggregate catalog."""
import re
from . import ask
from .logic import load, filtered, kpis, exact_repeat, grouped


def _unsupported(text, status='unsupported'):
    return ask.unavailable(text, status)


def execute(intent, question, context=None):
    """Execute only schema-validated intent fields; Gemini never computes values."""
    q=str(question or '')
    if re.search(r'individual|customer.?id|order.?id|order history|personal record',q,re.I):
        return _unsupported('I cannot provide individual customer or order histories because customer-level information is private. I can help with aggregate repeat rates, order frequency and city behavior.')

    kind=intent.analytical_intent
    metric=intent.metric
    if kind in ('clarification','unsupported'):
        return ask.friendly_fallback(q) if kind=='unsupported' else _unsupported(intent.clarification or 'Please clarify the metric or scope so I can select the correct validated aggregate.','clarification')
    if kind in ('greeting','irrelevant','project_info','concept','business_reasoning') or metric in ('project_info','concept','business_reasoning','greeting','irrelevant'):
        return ask.friendly_fallback(q)

    scenario=intent.scenario if intent.scenario in ('A','B') else 'A'
    explicit_cities=intent.cities
    cities=explicit_cities or ['Bengaluru','Gurugram','Hyderabad','Mumbai']
    weeks=intent.weeks or list(range(1,9))
    band={'day':'day','night':'night','all':'All','unspecified':'All'}[intent.hour_band]
    group={'control':'control','free_delivery':'free_delivery','both':'All','unspecified':'All'}[intent.experiment_group]

    if metric=='official_answer':
        n=intent.official_question
        if n is None:return _unsupported('Which official question number (1–12) should I answer?','clarification')
        rows=ask.numeric_rows(ask.official()[str(n)])
        return ask.result(ask.official_message(n,rows),rows,f'sql/q{n:02d}.sql; reports/12_BUSINESS_ANSWERS.md','Official question fixed scope','as labeled','A and B' if n in (6,7) else None,'Fixed official scope; Q12 includes all assigned users.')

    if kind=='experiment' or metric.startswith('experiment_'):
        if group!='All':return _unsupported('An intention-to-treat comparison must retain both randomized assignment arms; ask for a control-versus-free-delivery effect.')
        if len(explicit_cities)>1 or len(intent.weeks)>1 or (explicit_cities and intent.weeks):return _unsupported('Validated experiment intervals support the global full-window effect, one city over the full window, or one global week. Effects and intervals cannot be averaged across cities or weeks.')
        core=ask.numeric_rows(load('exp_core_metrics.csv'))
        if metric=='multi_metric':
            mapping={'experiment_variable_contribution':'variable_contribution_'+scenario.lower(),'experiment_frequency':'night_frequency','experiment_conversion':'night_conversion','gmv':'gmv','aov':'night_aov','orders':'overall_orders' if re.search(r'overall|all orders|total orders',q,re.I) else 'day_orders' if re.search(r'day|daytime',q,re.I) else 'night_frequency'}
            selected=[mapping[m] for m in intent.metrics if m in mapping]
            rows=[r for r in core if r['metric'] in selected]
            if not rows:return _unsupported('No validated experiment estimates match the requested metrics.')
            pieces=[]
            for r in rows:
                label=r['metric'].replace('_',' ')
                unit='INR/user' if r['metric'] in ('gmv','night_aov','variable_contribution_a','variable_contribution_b') else ('conversion' if 'conversion' in r['metric'] else 'orders/user')
                pieces.append(f"{label}: control {float(r['control']):,.3f}, treatment {float(r['treatment']):,.3f}, difference {float(r['difference']):+,.3f} {unit} (95% CI {float(r['ci_low']):+,.3f} to {float(r['ci_high']):+,.3f}; p={float(r['p_value']):.3g})")
            return ask.result('; '.join(pieces)+'.',rows,'dashboard/data/exp_core_metrics.csv; docs/EXPERIMENT_METHODOLOGY.md','Global ITT; both arms; all 42,000 assigned users including zero-order users','as labeled',scenario,'AOV is conditional on ordering. Shared fixed costs are not treatment-caused. Each listed outcome keeps the original randomized population.')
        if metric=='contribution_per_order':return _unsupported('A causal experiment estimate per order is unavailable because conditioning on orders changes the randomized population. Ask for variable contribution per assigned user.')
        key={'experiment_variable_contribution':'variable_contribution_'+scenario.lower(),'experiment_frequency':'night_frequency','experiment_conversion':'night_conversion','contribution':'variable_contribution_'+scenario.lower(),'gmv':'gmv','aov':'night_aov','orders':'overall_orders' if re.search(r'overall|all orders|total orders',q,re.I) else 'day_orders' if re.search(r'day|daytime',q,re.I) else 'night_frequency','daytime_behavior':'day_orders'}.get(metric)
        if key is None and intent.metrics:
            key={'experiment_variable_contribution':'variable_contribution_'+scenario.lower(),'experiment_frequency':'night_frequency','experiment_conversion':'night_conversion'}.get(intent.metrics[0])
        key=key or ('variable_contribution_'+scenario.lower() if re.search(r'profit|contribution|worth|money',q,re.I) else 'night_frequency')
        if explicit_cities:
            if key not in ('night_frequency','variable_contribution_a'):return _unsupported('City-level experiment inference is validated only for night frequency and Scenario A variable contribution.')
            rows=ask.numeric_rows([r for r in load('exp_city_effects.csv') if r['level']==explicit_cities[0] and r['outcome']==('night_orders' if key=='night_frequency' else key)])
            source='dashboard/data/exp_city_effects.csv; docs/EXPERIMENT_METHODOLOGY.md'
        elif intent.weeks:
            wk=intent.weeks[0]
            weekly_key={'night_frequency':'night_orders','night_conversion':'night_conversion','variable_contribution_a':'variable_contribution_a','gmv':'gmv'}.get(key)
            if weekly_key is None:return _unsupported('Weekly inference is validated for night frequency, conversion, Scenario A variable contribution and GMV only.')
            rows=ask.numeric_rows([r for r in load('exp_weekly_novelty.csv') if int(r['week'])==wk and r['metric']==weekly_key])
            source='dashboard/data/exp_weekly_novelty.csv; docs/EXPERIMENT_METHODOLOGY.md'
        else:
            rows=[r for r in core if r['metric']==key]
            source='dashboard/data/exp_core_metrics.csv; docs/EXPERIMENT_METHODOLOGY.md'
        if not rows:return _unsupported('No validated randomized estimate is available for that outcome or filter.')
        r=rows[0]
        if 'contribution' in key:
            msg=f"Free delivery changed Scenario {scenario} variable contribution by {ask.inr(r['difference'])} per assigned user (95% CI {ask.inr(r['ci_low'])} to {ask.inr(r['ci_high'])}; p={float(r['p_value']):.3g})."
            if not explicit_cities and not intent.weeks:
                freq=next(x for x in core if x['metric']=='night_frequency')
                msg=f"Free night delivery increased order frequency by {float(freq['lift_pct']):.2f}% and {msg[0].lower()+msg[1:]} Scaled to {int(r['n_treatment']):,} treated users, the estimated incremental effect is {ask.inr(float(r['difference'])*int(r['n_treatment']))}. Modify the offer before expansion."
        elif key=='night_conversion':
            msg=f"Night conversion was {float(r['control']):.2%} in control and {float(r['treatment']):.2%} with free delivery; difference {float(r['difference'])*100:+.2f} percentage points (95% CI {float(r['ci_low'])*100:.2f} to {float(r['ci_high'])*100:.2f}; p={float(r['p_value']):.3g}). The evidence is inconclusive."
        elif key=='night_aov':
            msg=f"Night AOV was {ask.inr(r['control'])} in control and {ask.inr(r['treatment'])} with free delivery, a difference of {ask.inr(r['difference'])}. This is conditional on observed orders, so it is descriptive rather than an unconditional causal effect."
        elif key in ('gmv','day_orders','overall_orders'):
            label={'gmv':'Night GMV','day_orders':'Daytime orders','overall_orders':'Overall orders'}[key]
            unit='INR per assigned user' if key=='gmv' else 'orders per assigned user'
            msg=f"{label} per assigned user was {float(r['control']):,.3f} in control and {float(r['treatment']):,.3f} with free delivery, a treatment difference of {float(r['difference']):+,.3f} {unit} (95% CI {float(r['ci_low']):+,.3f} to {float(r['ci_high']):+,.3f}; p={float(r['p_value']):.3g})."
        else:
            msg=f"Night orders per assigned user were {float(r['control']):.5f} in control and {float(r['treatment']):.5f} with free delivery, a {float(r.get('lift_pct',0)):.2f}% lift (95% CI {float(r['ci_low']):.5f} to {float(r['ci_high']):.5f}; p={float(r['p_value']):.3g})."
        if explicit_cities:scope=f'{explicit_cities[0]} city subgroup; original assignment; complete eight weeks, both arms'
        elif intent.weeks:scope=f'Global original assignment; week {intent.weeks[0]}; both arms; 42,000 assigned-user denominator'
        else:scope='Global intention-to-treat; 42,000 originally assigned users, including zero-order users; eight post-launch weeks'
        response=ask.result(msg,rows,source,scope,'orders/user or INR/user',scenario if 'contribution' in key else None,'Both assignment arms are retained. Shared fixed store costs are not treatment-caused expenses. Experiment effects apply to the observed assignment population; universal-rollout transportability is untested.')
        if 'contribution' in key and not explicit_cities and not intent.weeks:
            freq=next(x for x in core if x['metric']=='night_frequency')
            response['presentation']={'headline':'Free night delivery increases demand but reduces variable contribution.','frequency_lift':f"+{float(freq['lift_pct']):.2f}%",'impact_per_user':ask.inr(r['difference']),'scaled_loss':ask.inr(-float(r['difference'])*int(r['n_treatment'])),'recommendation':'Modify the free-delivery offer before expanding it. Extra orders did not offset lost delivery fees and added variable costs in this experiment.','uncertainty':f"95% CI {ask.inr(r['ci_low'])} to {ask.inr(r['ci_high'])} per assigned user; p={float(r['p_value']):.3g}"}
        return response

    if kind=='forecast' or metric=='forecast':
        city=intent.cities[0] if intent.cities else 'All'
        rows=ask.numeric_rows([r for r in load('forecast_summary.csv') if r['city']==city])
        if not rows:return _unsupported('No validated forecast exists for that geography.')
        r=rows[0]
        return ask.result(f"{city} is forecast to receive {float(r['forecast']):,.0f} night orders from 23 November to 20 December 2026, with a conditional 80% interval of {float(r['lower80']):,.0f}–{float(r['upper80']):,.0f}.",rows,'dashboard/data/forecast_summary.csv; reports/DEMAND_FORECAST.md',f'{city}; 2026-11-23 through 2026-12-20','expected orders',None,'Archived forecast, not actual results. The interval uses limited historical residual blocks and only eight post-launch weeks.')

    if kind=='cohort' or metric=='daytime_behavior':
        city=intent.cities[0] if intent.cities else 'All'
        rows=ask.numeric_rows([r for r in load('bonus_daytime_cohorts.csv') if r['city']==city and r['cohort']=='night_customer' and r['period']=='post_launch_day'])
        if not rows:return _unsupported('No validated daytime cohort aggregate matches that city.')
        r=rows[0]
        if re.search(r'also|during the day|daytime active|ordered in the day',q,re.I):
            msg=f"{int(r['daytime_active_users']):,} of {int(r['assigned_users']):,} post-launch night customers ({100*float(r['daytime_conversion']):.2f}%) also ordered during the day; {int(r['repeat_day_customers']):,} placed at least two daytime orders."
        else:msg=f"For post-launch night customers in {city}, daytime activity was {float(r['day_orders_per_assigned_user']):.3f} orders per customer and daytime AOV was {ask.inr(r['daytime_aov'])}."
        return ask.result(msg,rows,'dashboard/data/bonus_daytime_cohorts.csv; reports/DAYTIME_CUSTOMER_ANALYSIS.md',f'{city}; post-launch night-customer cohort; daytime orders 2026-09-28 through 2026-11-22','customers, orders/customer and INR',None,'Descriptive, self-selected cohort; it does not establish a causal effect.')

    if metric=='break_even':
        rows=ask.numeric_rows([r for r in load('break_even.csv') if r['city'] in cities])
        if not rows:return _unsupported('No break-even scenario is available for that city.')
        col='break_even_orders_'+scenario.lower()
        text=', '.join(f"{r['city']} {float(r[col]):,.0f} orders" if r.get(col) not in ('',None) else f"{r['city']}: no finite break-even under Scenario {scenario}" for r in rows)
        return ask.result('Break-even volume scenarios: '+text+'.',rows,'dashboard/data/break_even.csv; reports/UNIT_ECONOMICS.md','Full observed 56-night horizon','orders',scenario,'Holds variable contribution per order and fixed costs constant; scenario only, not forecast. Allocated fixed costs are not automatically avoidable.')

    if metric=='repeat':
        rr=exact_repeat(cities,weeks,'night' if band=='All' else band,group)
        if not rr:return _unsupported('Exact distinct-customer repeat rate is available only for the complete eight-week night window. Partial weeks and day/hour subsets are unavailable.')
        return ask.result(f"{rr['repeat']:,} of {rr['customers']:,} night customers placed at least two night orders ({100*rr['rate']:.2f}%).",[rr],'dashboard/data/repeat_combinations.csv','Selected city union and assignment arm; complete eight-week night window','customers and percent')

    available={'orders','gmv','net_gmv','aov','contribution','contribution_per_order','on_time_rate','refund_rate','night_share'}
    metrics=intent.metrics if metric=='multi_metric' else (intent.metrics or [metric])
    metrics=[m for m in metrics if m in available]
    if not metrics:return ask.friendly_fallback(q)
    rows=filtered(load('cube.csv'),cities,band,weeks,group)
    if not rows:return _unsupported('No observations match the requested filters.')
    available={'orders','gmv','net_gmv','aov','contribution','contribution_per_order','on_time_rate','refund_rate','night_share'}
    metrics=intent.metrics if metric=='multi_metric' else (intent.metrics or [metric])
    metrics=[m for m in metrics if m in available]
    labels={'orders':'Delivered orders','gmv':'Gross GMV','net_gmv':'Net GMV','aov':'AOV','contribution':'Total contribution','contribution_per_order':'Contribution per order','on_time_rate':'On-time delivery','refund_rate':'Refund rate','night_share':'Night order share'}
    if not metrics:return ask.friendly_fallback(q)
    if kind=='comparison' and 'day_vs_night' in intent.comparisons:
        comparison_rows=filtered(load('cube.csv'),cities,'All',weeks,group)
        bands={b:kpis([r for r in comparison_rows if r['hour_band']==b],scenario,[]) for b in ('night','day')}
        pieces=[f"{labels[m]} — night {ask.fmt_metric(m,bands['night'][m])}, day {ask.fmt_metric(m,bands['day'][m])}" for m in metrics]
        if 'contribution' in metrics or 'contribution_per_order' in metrics:
            night=bands['night'];day=bands['day']
            night_state='losing money' if night['contribution']<0 else 'making money'
            day_state='losing money' if day['contribution']<0 else 'making money'
            pieces=[f"Night orders are {night_state}: {ask.inr(night['contribution'])} total, {ask.inr(night['contribution_per_order'])} per order; day orders are {day_state}: {ask.inr(day['contribution'])} total, {ask.inr(day['contribution_per_order'])} per order"]
        return ask.result('; '.join(pieces)+'.',[{'hour_band':b,**{m:bands[b][m] for m in metrics},'contribution':bands[b]['contribution'],'contribution_per_order':bands[b]['contribution_per_order'],'orders':bands[b]['orders']} for b in ('night','day')],'dashboard/data/cube.csv; dashboard/logic.py',f'Weeks {weeks}; {group}; cleaned delivered orders','INR, orders or rates as labeled',scenario if any(m.startswith('contribution') for m in metrics) else None,'Each ratio uses the numerator and denominator within its own day/night band.')
    if kind=='comparison' and 'scenario_a_vs_b' in intent.comparisons:
        measures=[m for m in metrics if m.startswith('contribution')]
        if not measures:return _unsupported('Scenario A/B comparison applies to contribution metrics; specify contribution or contribution per order.','clarification')
        a=kpis(rows,'A',[]);b=kpis(rows,'B',[])
        pieces=[f"{labels[m]} — Scenario A {ask.fmt_metric(m,a[m])}, Scenario B {ask.fmt_metric(m,b[m])}" for m in measures]
        return ask.result('; '.join(pieces)+'.',[{'scenario':'A',**{m:a[m] for m in measures}},{'scenario':'B',**{m:b[m] for m in measures}}],'dashboard/data/cube.csv; reports/UNIT_ECONOMICS.md',f'{", ".join(cities)}; weeks {weeks}; {band}','INR', 'A and B','A is literal cost-sheet revenue treatment; B reduces goods contribution by refunds.')
    if kind=='comparison' and (len(explicit_cities)>1 or 'city_comparison' in intent.comparisons):
        city_rows=[]
        for city in explicit_cities or cities:
            stat=kpis([r for r in rows if r['city']==city],scenario,[])
            city_rows.append({'city':city,**{m:stat[m] for m in metrics}})
        pieces=[f"{r['city']}: "+', '.join(f"{labels[m]} {ask.fmt_metric(m,r[m])}" for m in metrics) for r in city_rows]
        return ask.result('; '.join(pieces)+'.',city_rows,'dashboard/data/cube.csv; dashboard/logic.py',f'Weeks {weeks}; {band}; {group}; cleaned delivered orders','INR, orders or rates as labeled',scenario if any(m.startswith('contribution') for m in metrics) else None,'City comparisons use weighted aggregates within each city, not averages of city rates.')
    if kind=='ranking':
        measure='contribution_per_order' if 'contribution_per_order' in metrics else 'contribution' if 'contribution' in metrics else metrics[0]
        values=[]
        for r in grouped(rows,'city',scenario):
            stat=kpis([x for x in rows if x['city']==r['segment']],scenario,[])
            values.append({'city':r['segment'],'metric':measure,'value':stat[measure],
                           'total_contribution':stat['contribution'],
                           'contribution_per_order':stat['contribution_per_order']})
        descending=intent.ranking_direction=='descending'
        values.sort(key=lambda x:float('-inf') if x['value'] is None else x['value'],reverse=descending)
        if not values:return _unsupported('No city observations match the requested ranking.')
        label={'contribution':'total contribution','contribution_per_order':'contribution per order'}.get(measure,measure.replace('_',' '))
        winner=values[0]
        default_note=' Nighttime is assumed for a city loss ranking when no day/night band is given.' if band=='All' and measure.startswith('contribution') else ''
        if 'contribution' in measure and winner['value'] is not None:
            direction='highest contribution' if descending else 'largest loss'
            if winner['value']<0: conclusion=f"{winner['city']} has the {direction} {label}: {ask.fmt_metric(measure,winner['value'])}."
            else: conclusion=f"{winner['city']} has the {'highest' if descending else 'lowest'} {label}: {ask.fmt_metric(measure,winner['value'])}."
            if measure=='contribution_per_order':
                conclusion+=f" Its total contribution for this scope is {ask.inr(winner['total_contribution'])}."
            else:
                conclusion+=f" Its contribution per order is {ask.inr(winner['contribution_per_order'])}."
        else: conclusion=f"{winner['city']} ranks {'highest' if descending else 'lowest'} for {label} at {ask.fmt_metric(measure,winner['value'])}."
        return ask.result(conclusion+f" Scenario {scenario}.{default_note}",values,'dashboard/data/cube.csv; dashboard/logic.py',f'{", ".join(cities)}; weeks {weeks}; {band}; delivered orders',label,scenario if 'contribution' in measure else None,'Total contribution and contribution per order are different rankings. Fixed cost under filters is a reporting allocation.')

    stats=kpis(rows,scenario,[])
    if 'contribution' in metrics and stats['contribution'] is not None:
        band_label='night' if band=='night' else 'day' if band=='day' else 'selected'
        state='making money' if stats['contribution']>=0 else 'losing money'
        direct=f"These {band_label} operations are {state}: total contribution is {ask.inr(stats['contribution'])} across {int(stats['orders']):,} orders ({ask.inr(stats['contribution_per_order'])} per order)."
        direct+=' '+('; '.join(f"{labels[m]}: {ask.fmt_metric(m,stats[m])}" for m in metrics if m!='contribution'))
        direct=direct.rstrip(' ;')
    else: direct='; '.join(f"{labels[m]}: {ask.fmt_metric(m,stats[m])}" for m in metrics)
    scope=f'{", ".join(cities)}; launch weeks {weeks}; {band}; {group}; cleaned delivered orders'
    if direct and not direct.endswith('.'):direct+='.'
    evidence=[{'metric':m,'value':stats[m]} for m in metrics]
    if 'contribution' in metrics:evidence[metrics.index('contribution')].update(total_contribution=stats['contribution'],contribution_per_order=stats['contribution_per_order'],orders=stats['orders'])
    return ask.result(direct,evidence,'dashboard/data/cube.csv; dashboard/logic.py',scope,'INR, orders or rates as labeled',scenario if any(m.startswith('contribution') for m in metrics) else None,'KPI ratios use aggregate numerators and denominators. Filtered store expenses are allocations, not avoidable costs.')
