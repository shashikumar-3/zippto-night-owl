"""Deterministic semantic routing over allowlisted public aggregates; no code execution."""
import json
import re
from functools import lru_cache
from .logic import DATA, load, filtered, kpis, exact_repeat, grouped

ALIASES={'Bengaluru':('bengaluru','bangalore','blr'),'Mumbai':('mumbai','bombay'),
         'Gurugram':('gurugram','gurgaon'),'Hyderabad':('hyderabad','hyd')}


@lru_cache(maxsize=1)
def official():
    return json.loads((DATA/'official_answers.json').read_text(encoding='utf-8-sig'))


def result(message, data=None, source='', scope='', units='', scenario=None, limitations=''):
    return dict(status='answer',answer=message,data=data or [],source=source,scope=scope,units=units,
                scenario=scenario,limitations=limitations)


def unavailable(message, status='unsupported'):
    return dict(status=status,answer=message,data=[],source='Supported public aggregate catalog',scope='No estimate calculated',units='',scenario=None,limitations='No result was invented.')


def numeric_rows(rows):
    output=[]
    for r in rows:
        row={}
        for k,v in r.items():
            try: row[k]=float(v) if v not in ('',None) else None
            except (ValueError,TypeError):row[k]=v
        output.append(row)
    return output


def describe(rows):
    def value(v):
        return (f'{v:,.4f}'.rstrip('0').rstrip('.') if v!=int(v) else f'{int(v):,}') if isinstance(v,(int,float)) else str(v)
    return '\n\n'.join('; '.join(f"{k.replace('_',' ')}: {value(v)}" for k,v in r.items()) for r in rows)


def parse_scope(q, forecast=False):
    cities=[city for city,aliases in ALIASES.items() if any(re.search(r'\b'+a+r'\b',q) for a in aliases)]
    groups='free_delivery' if re.search(r'free[ -]?delivery|treatment|treated',q) else ('control' if 'control' in q else 'All')
    weeks=list(range(1,5 if forecast else 9))
    match=re.search(r'\bweeks?\s+(\d+(?:\s*(?:,|and|to|-)\s*\d+)*)',q)
    if match:
        nums=[int(x) for x in re.findall(r'\d+',match.group(1))]
        weeks=list(range(nums[0],nums[-1]+1)) if re.search(r'\bto\b|-',match.group(1)) and len(nums)==2 else nums
        if not weeks or any(w<1 or w>(4 if forecast else 8) for w in weeks):return None
    scenario='B' if re.search(r'scenario\s*b\b|refund.adjusted',q) else 'A'
    return cities,groups,weeks,scenario,bool(match)


def answer(question):
    q=' '.join(question.lower().strip().split())
    if not q:return unavailable('Ask a business question, for example: night margin per order in Mumbai.', 'clarification')
    if len(q)>1000 or re.search(r'__|\b(?:select .+ from|drop table|delete from|exec\(|eval\(|open\(|customer.?id|order.?id|password|api.?key|token|credentials)\b|[a-z]:\\|\.\./|\b[co]\d{6}\b',q):
        return unavailable('Private records, files, credentials and executable queries are outside this assistant’s scope.')
    if any(re.search(r'\b'+c+r'\b',q) for c in ['delhi','pune','chennai','kolkata','london']):
        return unavailable('Available cities are Bengaluru, Mumbai, Gurugram and Hyderabad.')
    is_forecast=bool(re.search(r'forecast|predict|next four|next 4|future demand',q))
    scope=parse_scope(q,is_forecast)
    if scope is None:return unavailable('Use launch weeks 1–8, or forecast weeks 1–4.','clarification')
    cities,group,weeks,scenario,has_week=scope
    if re.search(r'\bhours?\s+\d|\blast week\b',q):return unavailable('Specify a day/night band or an explicit launch week 1?8; individual-hour questions are unsupported.','clarification')
    if re.search(r'\bweeks?\b',q) and not has_week and not re.search(r'all (?:eight|8|16|sixteen) weeks|all weeks|four.week|4.week|next four|next 4|all 16|sixteen',q):
        return unavailable('Specify numbered launch weeks 1?8 or forecast weeks 1?4.','clarification')
    if re.search(r'orders and (?:net |gross )?gmv|gmv and orders',q):return unavailable('Please ask one KPI at a time: delivered orders or GMV.','clarification')
    numbered=re.search(r'\b(?:q|question)\s*0?([1-9]|1[0-2])\b',q)
    if numbered:
        if cities or has_week or group!='All':return unavailable('Numbered official answers have fixed scopes. Ask a metric with city/week filters without its question number.','clarification')
        n=numbered.group(1);rows=numeric_rows(official()[n])
        return result(describe(rows),rows,f'sql/q{int(n):02d}.sql; reports/12_BUSINESS_ANSWERS.md',
                      'All 16 weeks' if n=='1' else ('Raw pre-cleaning transactions' if n in ['10','11'] else 'Post-launch, 2026-09-28 through 2026-11-22'),
                      'INR / orders / percent as labeled', 'A and B' if n in ['6','7'] else None,
                      'Q6/Q7 show both refund interpretations. Q12 includes every assigned user; the lift alone is not an inference test.')
    if is_forecast:
        if len(cities)>1 or group!='All':return unavailable('Forecast intervals support one city or the reconciled All-city portfolio; assignment-arm forecasts are unavailable.')
        city=cities[0] if cities else 'All'
        finance=bool(re.search(r'contribution|profit|margin|break.even|loss|econom',q))
        if finance and has_week:return unavailable('Forecast financial scenarios use the complete 28-night horizon. Remove the week filter.')
        if finance:rows=[r for r in load('forecast_financial.csv') if r['city']==city and r['scenario']==scenario];src='forecast_financial.csv'
        elif re.search(r'rank|highest|lowest|compare|by city',q):
            rows=sorted([r for r in load('forecast_summary.csv') if r['city']!='All'],key=lambda r:float(r['forecast']),reverse='lowest' not in q);src='forecast_summary.csv'
        elif has_week:rows=[r for r in load('forecast_weekly.csv') if r['city']==city and int(r['forecast_week']) in weeks];src='forecast_weekly.csv'
        else:rows=[r for r in load('forecast_summary.csv') if r['city']==city];src='forecast_summary.csv'
        rows=numeric_rows(rows)
        return result(describe(rows),rows,'dashboard/data/'+src+'; reports/DEMAND_FORECAST.md',f'{city}; 2026-11-23 through 2026-12-20; forecast weeks {weeks}',
                      'expected orders; financial fields INR',scenario if finance else None,
                      'Archived forecast-origin exercise: target dates have passed, but no later actuals are supplied. Forecasts are estimates, not observed results. Intervals are conditional 80% residual-block ranges from only four observed weeks of errors. Finances hold historical per-order mix and all store nights constant; no causal rollout claim.')
    # Explicit daytime cross-band cohort question. This is descriptive and
    # uses customers classified by post-launch night activity.
    if re.search(r'(?:night buyers|night customers|night users).*(?:also|too|daytime|during the day)|(?:also|too).*(?:order|buy).*(?:daytime|during the day)', q):
        rows=numeric_rows([r for r in load('bonus_daytime_cohorts.csv') if r['city']=='All' and r['cohort']=='night_customer' and r['period']=='post_launch_day'])
        return result(describe(rows),rows,'dashboard/data/bonus_daytime_cohorts.csv; reports/DAYTIME_CUSTOMER_ANALYSIS.md','All cities; post-launch night-customer cohort; daytime orders, 2026-09-28 through 2026-11-22','users and daytime orders/user','A and B','Descriptive self-selected cohort; not a causal effect. Customers with zero daytime orders remain in the denominator.')
    cohort=bool(re.search(r'cannibali|night (?:customers|users)|daytime (?:customers|behavior)|pre.launch|before (?:and|versus|vs|launch)|retention',q))
    if cohort and not re.search(r'\bexperiment|\bitt|randomi',q) and not (re.search(r'repeat|two or more|2 or more|at least two',q) and not re.search(r'daytime|\bday\b|before|pre.launch|retention',q)):
        if has_week or group!='All' or len(cities)>1:return unavailable('Cohort comparisons use the two complete 56-day windows, one home city or All, and the whole assigned population.')
        city=cities[0] if cities else 'All'
        name='bonus_retention.csv' if 'retention' in q else 'bonus_daytime_cohorts.csv'
        rows=numeric_rows([r for r in load(name) if r['city']==city])
        return result(describe(rows),rows,'dashboard/data/'+name+'; reports/DAYTIME_CUSTOMER_ANALYSIS.md',
                      f'{city}; Aug 3–Sep 27 versus Sep 28–Nov 22; retrospective night-order cohorts','orders/user; GMV/AOV/contribution INR; rates fractions',scenario,
                      'Self-selected cohorts are descriptive, not causal. Retention requires baseline day activity; cross-band activity is different. Randomized daytime results are in Experiment Lab.')
    experiment=bool(re.search(r'\bexperiment|\bitt|randomi|signific|confidence|p.value|\blift\b|novelty|attenuat|treatment effect|free.delivery|per assigned|per user|conversion|heterogene|interaction',q)) or (has_week and bool(re.search(r'frequency|orders per user|conversion',q))) or ('control' in q and bool(re.search(r'free.delivery|treatment',q)))
    if experiment:
        if len(cities)>1 or (cities and has_week) or (has_week and len(weeks)>1):return unavailable('ITT inference supports global full-window, one city full-window, or one global week. Intervals and p-values cannot be averaged across selections.')
        if re.search(r'novelty|attenuat|frequency over weeks|weekly frequency trend',q):
            rows=numeric_rows([r for r in load('exp_novelty_tests.csv') if r['metric']=='night_orders'])
            return result(describe(rows),rows,'outputs/experiment/novelty_tests.csv','Global assigned population; within-user weekly contrasts','orders/user/week',None,'Attenuation does not prove a psychological novelty mechanism.')
        if re.search(r'heterogene|interaction|city differences|city.*(?:frequency|contribution).*differ',q):
            rows=numeric_rows([r for r in load('exp_heterogeneity_tests.csv') if r['segment']=='city'])
            return result(describe(rows),rows,'outputs/experiment/heterogeneity_tests.csv','Global city interaction tests','p-values and Wald statistics',None,'Descriptive city estimates are not proof of heterogeneous treatment effects.')
        metric=('variable_contribution_'+scenario.lower() if re.search(r'contribution|profit|margin',q) else
                'night_conversion' if 'conversion' in q else 'day_orders' if re.search(r'\bday|daytime',q) else
                'overall_orders' if re.search(r'overall|all orders|total orders',q) else 'night_aov' if re.search(r'\baov\b|average.*value',q) else 'gmv' if 'gmv' in q else 'night_frequency')
        if cities:
            outcome={'night_frequency':'night_orders','variable_contribution_a':'variable_contribution_a'}.get(metric)
            if not outcome:return unavailable('City ITT supports night frequency and scenario A variable contribution. Other city inference is unavailable.')
            name='exp_city_effects.csv';rows=[r for r in load(name) if r['level']==cities[0] and r['outcome']==outcome]
        elif has_week:
            outcome={'night_frequency':'night_orders','night_conversion':'night_conversion','variable_contribution_a':'variable_contribution_a','gmv':'gmv'}.get(metric)
            if not outcome:return unavailable('Weekly inference supports night frequency/conversion and scenario A variable contribution only.')
            name='exp_weekly_novelty.csv';rows=[r for r in load(name) if r['metric']==outcome and int(r['week'])==weeks[0]]
        else:name='exp_core_metrics.csv';rows=[r for r in load(name) if r['metric']==metric]
        if not rows:return unavailable('That experiment outcome has no validated result for this selection.')
        rows=numeric_rows(rows)
        message=describe(rows)+'\n\nModify the offer and test fee levels before expansion: frequency rises but variable contribution falls; conversion evidence is inconclusive.'
        return result(message,rows,'dashboard/data/'+name+'; docs/EXPERIMENT_METHODOLOGY.md',f'{cities or "Global"}; original assigned users, both arms; '+(f'week {weeks[0]}' if has_week else 'all eight launch weeks'),
                      'conversion fractions / orders per user / INR per user as labeled',scenario if 'contribution' in metric else None,
                      'Zeros retained. Raw p-values and primary Holm adjustment are shown where available. AOV is conditional on ordering; shared fixed costs are not caused by assignment. Both arms stay in the comparison.')
    raw_q='10' if re.search(r'duplicat|duplicate copies',q) else '11' if re.search(r'\butc\b|z.stamp',q) else None
    if raw_q:
        if cities or has_week or group!='All':return unavailable('Raw audit counts support only the complete source population.')
        rows=official()[raw_q];return result(describe(rows),rows,f'sql/q{raw_q}.sql; cleaning audit','All raw rows before exclusions','rows',None,'Duplicate counts refer to normalized event copies; legitimate refunds are preserved.')
    if re.search(r'all 16|sixteen|after cleaning|all.time|entire dataset',q) and re.search(r'orders|deliver',q):
        if cities or has_week or group!='All' or re.search(r'\bnight|\bday\b',q):return unavailable('The published all-16-week answer is unfiltered. Filtered KPIs cover the eight post-launch weeks.')
        rows=official()['1'];return result(describe(rows),rows,'sql/q01.sql','All 16 weeks, cleaned delivered','orders')
    if re.search(r'break.even|cover.*fixed',q):
        if has_week or group!='All':return unavailable('Historical break-even scenarios use the full 56-night city portfolio; filtered subgroup break-even is unavailable.')
        rows=numeric_rows([r for r in load('break_even.csv') if not cities or r['city'] in cities])
        return result(describe(rows),rows,'dashboard/data/break_even.csv; reports/UNIT_ECONOMICS.md','Full observed 56-night horizon','orders and INR','A and B','Holds variable contribution/order and fixed cost constant; scenario, not forecast. Allocations do not establish avoidable costs.')
    if re.search(r'2027|december|future actual|actual.*2026-12',q):return unavailable('Observed data ends November 22, 2026. Ask for the four-week forecast; future actuals are unavailable.')
    if re.search(r'\brevenue\b|how much money|average spending',q) and not re.search(r'\bgmv\b|contribution|profit|margin|\baov\b',q):
        return unavailable('Do you mean gross GMV, net GMV, AOV, or contribution after costs?','clarification')
    metric=('repeat' if re.search(r'repeat|returning|two or more|2 or more|at least two',q) else 'night_share' if (re.search(r'night',q) and re.search(r'share|proportion|percentage',q) and 'refund' not in q and not re.search(r'on.time|punctual',q)) else
            'on_time_rate' if re.search(r'on.time|punctual|within.*promis',q) else 'refund_rate' if re.search(r'refund.*(?:rate|percent|share)|(?:rate|percent).*refund',q) else
            'net_gmv' if re.search(r'net.*gmv|gmv.*minus.*refund',q) else
            'aov' if re.search(r'\baov\b|average.*(?:order|basket)|basket.*value',q) else
            'contribution' if re.search(r'total.*(?:margin|contribution|profit|loss)',q) else 'contribution_per_order' if re.search(r'margin|contribution per|profit per|worst|most negative',q) else
            'contribution' if re.search(r'contribution|profit|loss|losing money',q) else
            'refunds' if 'refund' in q else 'gmv' if re.search(r'\bgmv\b|gross merchandise',q) else 'orders' if re.search(r'orders|deliveries|order volume',q) else None)
    if metric is None:return unavailable('Supported topics include orders, GMV, AOV, margin, repeat, refunds, delivery performance, experiments, daytime cohorts and forecasts. Please specify one.','clarification')
    day=bool(re.search(r'\bday\b|daytime',q));night=bool(re.search(r'\bnight\b|late.night|overnight',q))
    band='All' if (day and night) or metric=='night_share' else 'day' if day else 'night' if night else 'All'
    selected=cities or list(ALIASES)
    scope_text=f"{', '.join(selected)}; launch weeks {weeks}; {band}; {group}"
    if metric=='repeat':
        if day:return unavailable('Supported repeat KPI is night repeat. Ask for daytime customer behavior to see daytime repeat cohorts.','clarification')
        rr=exact_repeat(selected,weeks,'night',group)
        if not rr:return unavailable('Exact night repeat supports the complete eight-week window and city unions; partial-week repeat is unavailable.')
        return result(f"Night repeat for {', '.join(selected)}: {rr['repeat']:,}/{rr['customers']:,} = {100*rr['rate']:.4f}%.",[rr],'dashboard/data/repeat_combinations.csv',scope_text+'; night only','customers; rate fraction',None,'At least two qualifying night orders divided by at least one; exact union counts.')
    rows=filtered(load('cube.csv'),selected,band,weeks,group)
    ranking=bool(re.search(r'rank|compare.*cit|by city|which city|worst|best|highest|lowest|most negative',q)) or ('compare' in q and len(cities)>1)
    if ranking:
        values=[dict(city=r['segment'],value=r[metric]) for r in grouped(rows,'city',scenario)]
        reverse=not bool(re.search(r'worst|lowest|most negative|least',q))
        values.sort(key=lambda r: r['value'] if r['value'] is not None else float('-inf'),reverse=reverse)
    elif day and night and metric!='night_share':values=[dict(hour_band=r['segment'],value=r[metric]) for r in grouped(rows,'hour_band',scenario)]
    else:values=[dict(metric=metric,value=kpis(rows,scenario,[]) [metric])]
    units='INR' if metric in ['gmv','net_gmv','aov','contribution','contribution_per_order','refunds'] else 'fraction' if metric in ['on_time_rate','refund_rate','night_share'] else 'orders'
    return result(describe(values)+f' (scope: {scope_text})',values,'dashboard/data/cube.csv; dashboard/logic.py',scope_text,units,
                  scenario if metric.startswith('contribution') else None,
                  'Weighted totals/denominators; cleaned delivered orders. Hour/arm fixed expenses are reporting allocations, not avoidable or causal costs. A is literal revenue; B reduces goods base by refunds.')
