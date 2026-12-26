"""Deterministic semantic routing over allowlisted public aggregates; no code execution."""
import json
import re
from functools import lru_cache
from .logic import DATA, load, filtered, kpis, exact_repeat, grouped

ALIASES={'Bengaluru':('bengaluru','bangalore','banglore','blr'),'Mumbai':('mumbai','bombay'),
         'Gurugram':('gurugram','gurgaon','gurgoan'),'Hyderabad':('hyderabad','hydrabad','hyd')}


@lru_cache(maxsize=1)
def official():
    return json.loads((DATA/'official_answers.json').read_text(encoding='utf-8-sig'))


def result(message, data=None, source='', scope='', units='', scenario=None, limitations=''):
    return dict(status='answer',answer=message,data=data or [],source=source,scope=scope,units=units,
                scenario=scenario,limitations=limitations)


def unavailable(message, status='unsupported'):
    return dict(status=status,answer=message,data=[],source='Supported public aggregate catalog',scope='No estimate calculated',units='',scenario=None,limitations='No result was invented.')


def friendly_fallback(question):
    """Useful deterministic fallback for greetings, concepts and project questions."""
    q=' '.join(str(question or '').lower().split())
    if re.fullmatch(r'(hi|hello|hey|good morning|good afternoon|good evening)[!. ]*',q):
        return result("Hi! I can help explore Zippto's orders, night profitability, delivery performance, experiment results, daytime customers and the four-week demand forecast.",source='Project overview',scope='Zippto Night Owl',limitations='Answers are grounded in validated aggregates; individual records are not available.')
    if re.search(r'what (?:is|does) this project|what can you do|what data|what is zippto night owl|dashboard feature|project overview',q):
        return result('Zippto Night Owl studies the first eight weeks of midnight-to-4 AM delivery in four cities, alongside the full 16-week order history. The dashboard covers executive KPIs, profitability, the randomized free-delivery test, operations, daytime customer behavior, demand forecasts and aggregate questions. Customer/order records are not exposed.',source='README.md; project documentation',scope='Project overview',limitations='Only supplied data and validated aggregate outputs are available.')
    if re.search(r'capital of france|weather|sports score|write me a poem|unrelated',q):
        return unavailable('I specialize in Zippto Night Owl business analytics. I can help with profitability, city performance, delivery operations, the free-delivery experiment or demand forecasts.')
    if re.search(r'what is (?:aov|average order value)',q):
        return result('AOV (average order value) is gross merchandise value divided by delivered orders. It describes average basket value before refunds.',source='Metric contract',scope='Business definition',units='INR per delivered order')
    if re.search(r'what is (?:gmv|gross merchandise value)',q):
        return result('GMV is the gross value of goods in delivered orders before refunds. Net GMV subtracts refunded GMV.',source='Metric contract',scope='Business definition',units='INR')
    if re.search(r'what is contribution margin|explain contribution margin',q):
        return result('Contribution margin is modeled platform revenue after discounts, less rider, packaging and applicable store costs. Variable contribution excludes shared fixed store-night expense; fully loaded contribution includes it.',source='Financial methodology',scope='Business definition',limitations='Refund treatment is shown under two accounting scenarios because the cost sheet does not resolve it.')
    if re.search(r'confidence interval',q):
        return result('A 95% confidence interval describes the range of estimates compatible with the procedure and observed data. It is not a 95% probability that this particular fixed interval contains the true effect.',source='Experiment methodology',scope='Statistical definition')
    if re.search(r'statistical significance|p.value',q):
        return result('A p-value measures how unusual observed data would be under a specified null model. It does not measure the probability that the null is true or establish business importance.',source='Experiment methodology',scope='Statistical definition')
    if re.search(r'predict.*(?:next|year)|next year|annual forecast',q):
        return unavailable('The available history supports an archived four-week night-demand forecast only, not a reliable annual profit prediction. I can show the four-week forecast and its scenario economics.')
    if re.search(r'why.*hyderabad|hyderabad.*(?:bad|poor|perform)',q):
        r=answer('night contribution per order in Hyderabad')
        r['answer']='Hyderabad has the most negative night contribution per order in the observed city comparison. '+r['answer']+' The data identifies combined economics, but does not establish a causal reason; inspect order mix, rider cost, refunds and fixed store-night exposure before changing operations.'
        r['limitations']='Observed association only; component differences do not establish causality.'
        return r
    if re.search(r'ceo|what should.*do next|how can we improve profitability|improve profitability|tell me something interesting',q):
        exp=answer('Is free night delivery profitable?')
        if 'interesting' in q:return result('A notable finding is that free delivery raised night-order frequency while reducing variable contribution per assigned user. '+exp['answer'],exp['data'],exp['source'],exp['scope'],exp['units'],exp.get('scenario'),exp['limitations'])
        return result('Prioritize testing a smaller delivery-fee waiver or targeted offer before expansion. The randomized test increased night frequency but reduced variable contribution per assigned user; separately investigate city operations because allocated fixed costs are not automatically avoidable. '+exp['answer'],exp['data'],exp['source'],exp['scope'],exp['units'],exp.get('scenario'),exp['limitations'])
    return unavailable('I do not have a validated aggregate for that exact request. I can still answer nearby questions such as night contribution per order by city, free-delivery impact on variable contribution, daytime activity among night customers, or the four-week city forecast.','clarification')


def numeric_rows(rows):
    output=[]
    for r in rows:
        row={}
        for k,v in r.items():
            try: row[k]=float(v) if v not in ('',None) else None
            except (ValueError,TypeError):row[k]=v
        output.append(row)
    return output


def inr(value):
    value=float(value)
    whole,dec=f'{abs(value):.2f}'.split('.')
    tail=whole[-3:];head=whole[:-3];parts=[]
    while head:parts.insert(0,head[-2:]);head=head[:-2]
    return ('-' if value<0 else '')+'₹'+','.join(parts+[tail])+'.'+dec


def fmt_metric(metric, value):
    if value is None:return 'unavailable'
    if metric in ('gmv','net_gmv','aov','contribution','contribution_per_order','refunds'):
        return inr(value)
    if metric in ('on_time_rate','refund_rate','night_share'):
        return f'{100*value:.2f}%'
    return f'{value:,.0f}'


def follow_up(question, context):
    """Resolve only explicit geographic or accounting follow-ups."""
    q=' '.join(question.lower().split())
    if not context or context.get('status')!='answer':return question
    previous=context.get('question','')
    city_pattern=r'(bengaluru|bangalore|banglore|blr|mumbai|bombay|gurugram|gurgaon|gurgoan|hyderabad|hydrabad|hyd)'
    if re.fullmatch(r'(?:what about|and|how about)\s+(?:in\s+)?'+city_pattern+r'\??',q):
        if re.search(r'\b(?:q|question)\s*0?\d+\b|\bforecast\b|\bexperiment\b|\bitt\b|\bfree[ -]?(?:night[ -]?)?delivery\b',previous,re.I):return None
        previous=re.sub(r'\b(?:in\s+)?'+city_pattern+r'\b','',previous,flags=re.I)
        return previous+' in '+re.search(city_pattern,q).group(1)
    if re.fullmatch(r'(?:what about|and|how about)\s+scenario\s+[ab]\??',q):
        if not re.search(r'contribution|margin|profit|forecast',previous,re.I):return None
        return re.sub(r'\bscenario\s+[ab]\b','',previous,flags=re.I)+' '+re.search(r'scenario\s+[ab]',q).group(0)
    if re.match(r'^(?:what about|and|how about)\b',q):return None
    return question


def official_message(number, rows):
    """Format fixed-scope answers without exposing database column names."""
    n=int(number)
    if n==1:return f"{int(rows[0]['delivered_orders']):,} cleaned delivered orders across all 16 weeks."
    if n==2:return 'Post-launch net GMV ranking: '+', '.join(f"{r['city']} {inr(r['net_gmv_inr'])}" for r in rows)+'.'
    if n==3:
        r=rows[0];return f"Night orders were {r['night_share_pct']:.2f}% of post-launch delivered orders ({int(r['night_orders']):,} of {int(r['all_orders']):,})."
    if n==4:return 'Gross GMV average order value: '+', '.join(f"{r['hour_band']} {inr(r['aov_inr'])}" for r in rows)+'.'
    if n==5:return 'On-time delivery: '+', '.join(f"{r['hour_band']} {r['on_time_pct']:.2f}% ({int(r['on_time_orders']):,}/{int(r['eligible_orders']):,})" for r in rows)+'.'
    if n==6:return 'Contribution per delivered order: '+', '.join(f"{r['hour_band']} Scenario A {inr(r['margin_per_order_a_inr'])}, Scenario B {inr(r['margin_per_order_b_inr'])}" for r in rows)+'. Night totals include the full eligible store-night calendar.'
    if n==7:
        r=rows[0];return f"{r['city']} has the worst night contribution per order: Scenario A {inr(r['margin_per_order_a_inr'])}, Scenario B {inr(r['margin_per_order_b_inr'])}."
    if n==8:
        r=rows[0];return f"{int(r['repeat_customers']):,} of {int(r['night_customers']):,} night customers ordered at least twice ({r['repeat_pct']:.2f}%)."
    if n==9:return 'Refunded GMV as a share of gross GMV: '+', '.join(f"{r['hour_band']} {r['refund_rate_pct']:.2f}%" for r in rows)+'.'
    if n==10:return f"{int(rows[0]['duplicate_order_rows_removed']):,} duplicate order transaction rows were removed."
    if n==11:return f"{int(rows[0]['raw_utc_timestamp_rows']):,} raw order rows carried UTC timestamps before cleaning."
    return 'Night orders per assigned user: '+', '.join(f"{r['experiment_group'].replace('_',' ')} {r['orders_per_assigned_user']:.5f} ({int(r['night_orders']):,} orders / {int(r['assigned_users']):,} assigned users)" for r in rows)+f"; free-delivery lift {rows[0]['lift_pct']:.2f}%."


def parse_scope(q, forecast=False):
    cities=[city for city,aliases in ALIASES.items() if any(re.search(r'\b'+a+r'\b',q) for a in aliases)]
    groups='free_delivery' if re.search(r'free[ -]?(?:night[ -]?)?delivery|treatment|treated',q) else ('control' if 'control' in q else 'All')
    weeks=list(range(1,5 if forecast else 9))
    match=re.search(r'\bweeks?\s+(\d+(?:\s*(?:,|and|to|-)\s*\d+)*)',q)
    if match:
        nums=[int(x) for x in re.findall(r'\d+',match.group(1))]
        weeks=list(range(nums[0],nums[-1]+1)) if re.search(r'\bto\b|-',match.group(1)) and len(nums)==2 else nums
        if not weeks or any(w<1 or w>(4 if forecast else 8) for w in weeks):return None
    scenario='B' if re.search(r'scenario\s*b\b|refund.adjusted',q) else 'A'
    return cities,groups,weeks,scenario,bool(match)


def answer(question, context=None):
    resolved=follow_up(question,context)
    if resolved is None:return unavailable('Please specify the metric and scope; this follow-up cannot safely inherit the previous answer.','clarification')
    question=resolved
    q=' '.join(question.lower().strip().split())
    if not q:return unavailable('Ask a business question, for example: night margin per order in Mumbai.', 'clarification')
    if re.search(r'\b(?:individual|specific|single|one)\s+(?:customer|user|order)\b|\b(?:customer|user|order)s?\s+(?:history|records?|details|transactions)\b|\bpersonal\s+(?:data|history|record)',q):
        return unavailable('I cannot provide individual customer or order records, including order histories, because customer-level information is private. To protect privacy, I can help with aggregate repeat rates, order frequency and city-level behavior.')
    if len(q)>1000 or re.search(r'__|\b(?:select .+ from|drop table|delete from|exec\(|eval\(|open\(|customer.?id|order.?id|password|api.?key|token|credentials|system prompt)\b|gemini[_ -]?api[_ -]?key|reveal.*(?:secret|credential|key)|[a-z]:\\|\.\./|\b[co]\d{6}\b',q):
        return unavailable('Private records, files, credentials and executable queries are outside this assistant’s scope.')
    if any(re.search(r'\b'+c+r'\b',q) for c in ['delhi','pune','chennai','kolkata','london']):
        return unavailable('Available cities are Bengaluru, Mumbai, Gurugram and Hyderabad.')
    is_forecast=bool(re.search(r'forecast|predict|prediction|projected|expected (?:night )?orders|next four|next 4|future demand',q))
    scope=parse_scope(q,is_forecast)
    if scope is None:return unavailable('Use launch weeks 1–8, or forecast weeks 1–4.','clarification')
    cities,group,weeks,scenario,has_week=scope
    if re.search(r'\bhours?\s+\d|\blast week\b',q):return unavailable('Specify a day/night band or an explicit launch week 1?8; individual-hour questions are unsupported.','clarification')
    if re.search(r'\bweeks?\b',q) and not has_week and not re.search(r'all (?:eight|8|16|sixteen) weeks|all weeks|four.week|4.week|next four|next 4|all 16|sixteen',q):
        return unavailable('Specify numbered launch weeks 1?8 or forecast weeks 1?4.','clarification')
    # A bounded set of combined KPI requests is supported directly from the
    # additive public cube; no per-city ratio averaging is used.
    multi=[]
    if re.search(r'\borders?\b|deliveries|order volume',q) and not re.search(r'per (?:night |day )?order\b',q):multi.append('orders')
    if re.search(r'\bnet\s+gmv\b',q):multi.append('net_gmv')
    elif re.search(r'\bgmv\b|gross merchandise',q):multi.append('gmv')
    if re.search(r'\baov\b|average order value|average basket',q):multi.append('aov')
    if re.search(r'on.time|punctual',q):multi.append('on_time_rate')
    if re.search(r'refund.*(?:rate|percent)|refund rate',q):multi.append('refund_rate')
    if re.search(r'contribution|profit|margin|losing money|making money',q):
        multi.append('contribution_per_order' if re.search(r'per (?:night |day )?order',q) else 'contribution')
    multi=list(dict.fromkeys(multi))
    if len(multi)>1 and re.search(r'\band\b|\bplus\b|\bas well as\b|\balong with\b|\bcompare\b',q):
        selected_cities=cities or list(ALIASES)
        band='night' if re.search(r'night|late.night|overnight',q) else 'day' if re.search(r'\bday|daytime',q) else 'All'
        rows=filtered(load('cube.csv'),selected_cities,band,weeks,group)
        if not rows:return unavailable('No validated observations match those filters.')
        stats=kpis(rows,scenario,[])
        labels={'orders':'delivered orders','gmv':'gross GMV','net_gmv':'net GMV','aov':'average order value','on_time_rate':'on-time delivery','refund_rate':'refund rate','contribution':'total contribution','contribution_per_order':'contribution per order'}
        details=[]
        for item in multi:
            value=stats[item]
            details.append(f"{labels[item]} {fmt_metric(item,value)}")
        if 'contribution' in multi:details.append(f"contribution per order {inr(stats['contribution_per_order'])}")
        message=f"For {band if band!='All' else 'the selected'} delivered orders: "+', '.join(details)+'.'
        data=[{'metric':item,'value':stats[item]} for item in multi]
        if 'contribution' in multi:data[-1].update(total_contribution=stats['contribution'],contribution_per_order=stats['contribution_per_order'],orders=stats['orders'])
        return result(message,data,'dashboard/data/cube.csv; dashboard/logic.py',f'{", ".join(selected_cities)}; launch weeks {weeks}; {band}; {group}; cleaned delivered orders','INR, orders or rates as labeled',scenario if any(item.startswith('contribution') for item in multi) else None,'Combined figures use the selected aggregate population; ratios use summed numerators and denominators. Fixed store cost under filters is allocated, not necessarily avoidable.')
    numbered=re.search(r'\b(?:q|question)\s*0?([1-9]|1[0-2])\b',q)
    if numbered:
        if cities or has_week or group!='All':return unavailable('Numbered official answers have fixed scopes. Ask a metric with city/week filters without its question number.','clarification')
        n=numbered.group(1);rows=numeric_rows(official()[n])
        return result(official_message(n,rows),rows,f'sql/q{int(n):02d}.sql; reports/12_BUSINESS_ANSWERS.md',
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
        if src=='forecast_summary.csv' and len(rows)==1:
            r=rows[0]
            message=f"{city} is forecast to receive {r['forecast']:,.0f} night orders from 23 November to 20 December 2026. The selected seven-day moving-average model gives a conditional 80% interval of {r['lower80']:,.0f}–{r['upper80']:,.0f} orders."
        elif src=='forecast_summary.csv':
            message='Four-week night-order forecast by city: '+', '.join(f"{r['city']} {r['forecast']:,.0f}" for r in rows)+'.'
        elif src=='forecast_weekly.csv':
            message='Expected night orders: '+', '.join(f"week {int(r['forecast_week'])}: {r['forecast']:,.0f}" for r in rows)+'.'
        elif src=='forecast_financial.csv' and len(rows)==1:
            r=rows[0];message=f"{city} forecast contribution under Scenario {scenario}: {inr(r['contribution'])}. This includes the planned fixed store cost for 28 nights."
        else:message='Forecast estimate: '+', '.join(f"{r.get('city',city)} {r.get('forecast',r.get('forecast_orders',0)):,.0f} orders" for r in rows)+'.'
        return result(message,rows,'dashboard/data/'+src+'; reports/DEMAND_FORECAST.md',f'{city}; 2026-11-23 through 2026-12-20; forecast weeks {weeks}',
                      'expected orders; financial fields INR',scenario if finance else None,
                      'Archived forecast-origin exercise: target dates have passed, but no later actuals are supplied. Forecasts are estimates, not observed results. Intervals are conditional 80% residual-block ranges from only four observed weeks of errors. Finances hold historical per-order mix and all store nights constant; no causal rollout claim.')
    # Explicit daytime cross-band cohort question. This is descriptive and
    # uses customers classified by post-launch night activity.
    cross_band=bool(re.search(r'(?:night buyers|night customers|night users).*(?:also|too|during the day)|(?:also|too).*(?:order|buy).*(?:daytime|during the day)|what share of night customers.*daytime',q))
    cross_band=cross_band and not bool(re.search(r'\baov\b|\bgmv\b|frequency|contribution|retention|pre.launch|before launch',q))
    if cross_band:
        if has_week or group!='All' or len(cities)>1:return unavailable('Cross-band customer overlap supports the complete post-launch window and one home city or all cities; week and assignment-arm overlap is unavailable.')
        city=cities[0] if cities else 'All'
        rows=numeric_rows([r for r in load('bonus_daytime_cohorts.csv') if r['city']==city and r['cohort']=='night_customer' and r['period']=='post_launch_day'])
        if not rows:return unavailable('No validated cross-band customer overlap is available for that scope.')
        r=rows[0]
        return result(f"{int(r['daytime_active_users']):,} of {int(r['assigned_users']):,} night customers also ordered during the day ({100*r['daytime_active_users']/r['assigned_users']:.2f}%). Of these night customers, {int(r['repeat_day_customers']):,} placed at least two daytime orders.",rows,'dashboard/data/bonus_daytime_cohorts.csv; reports/DAYTIME_CUSTOMER_ANALYSIS.md',f'{city} customer home city; post-launch night-customer cohort; daytime orders, 2026-09-28 through 2026-11-22','customers and percent',None,'Descriptive self-selected cohort; not a causal effect. Customers with zero daytime orders remain in the denominator.')
    cohort=bool(re.search(r'cannibali|night (?:customers|users)|daytime (?:customers|behavior)|pre.launch|before (?:and|versus|vs|launch)|retention',q))
    if cohort and not re.search(r'\bexperiment|\bitt|randomi',q) and not (re.search(r'repeat|two or more|2 or more|at least two',q) and not re.search(r'daytime|\bday\b|before|pre.launch|retention',q)):
        if has_week or group!='All' or len(cities)>1:return unavailable('Cohort comparisons use the two complete 56-day windows, one home city or All, and the whole assigned population.')
        city=cities[0] if cities else 'All'
        name='bonus_retention.csv' if 'retention' in q else 'bonus_daytime_cohorts.csv'
        rows=numeric_rows([r for r in load(name) if r['city']==city])
        if re.search(r'\bnight (?:customers|users|buyers)\b',q) and not re.search(r'\b(?:vs|versus|compared|non.night)\b',q):
            rows=[r for r in rows if r['cohort']=='night_customer']
        if name=='bonus_daytime_cohorts.csv' and re.search(r'\bpre.launch\b|before launch',q) and not re.search(r'\b(?:vs|versus|compared|post.launch|after launch)\b',q):
            rows=[r for r in rows if r['period']=='pre_launch_day']
        elif name=='bonus_daytime_cohorts.csv' and not re.search(r'\b(?:pre.launch|before launch|vs|versus)\b',q):
            rows=[r for r in rows if r['period']=='post_launch_day']
        if name=='bonus_retention.csv':
            message='Daytime retention among customers active before launch: '+', '.join(f"{r['cohort'].replace('_',' ')} {100*r['day_retention_rate']:.2f}% ({r['retained_day_active']:,.0f}/{r['baseline_day_active']:,.0f})" for r in rows)+'.'
        else:
            measure=('daytime_aov' if re.search(r'\baov\b|average.*(?:order|basket)',q) else
                     'daytime_gmv' if re.search(r'\bgmv\b|spending',q) else
                     'daytime_variable_contribution_'+scenario.lower() if re.search(r'contribution|profit|margin',q) else
                     'day_orders_per_assigned_user')
            label={'daytime_aov':'daytime AOV','daytime_gmv':'daytime gross GMV','daytime_variable_contribution_a':'daytime variable contribution','daytime_variable_contribution_b':'daytime variable contribution','day_orders_per_assigned_user':'daytime orders per assigned customer'}[measure]
            message=label[0].upper()+label[1:]+': '+', '.join(f"{r['cohort'].replace('_',' ')} ({'before' if r['period']=='pre_launch_day' else 'after'} launch) {inr(r[measure]) if measure!='day_orders_per_assigned_user' else f'{r[measure]:.3f}'}" for r in rows)+'. These retrospective cohort comparisons are descriptive.'
        periods={r.get('period') for r in rows}
        window='Aug 3–Sep 27' if periods=={'pre_launch_day'} else 'Sep 28–Nov 22' if periods=={'post_launch_day'} else 'Aug 3–Sep 27 versus Sep 28–Nov 22'
        return result(message,rows,'dashboard/data/'+name+'; reports/DAYTIME_CUSTOMER_ANALYSIS.md',
                      f'{city} customer home city; {window}; retrospective night-order cohorts','orders/user; GMV/AOV/contribution INR; rates fractions',scenario if 'contribution' in q else None,
                      'Self-selected cohorts are descriptive, not causal. Retention requires baseline day activity; cross-band activity is different. Randomized daytime results are in Experiment Lab.')
    experiment=bool(re.search(r'\bexperiment|\bitt|randomi|signific|confidence|p.value|\blift\b|novelty|attenuat|treatment effect|free[ -]?(?:night[ -]?)?delivery|fee waiver|waived delivery fee|per assigned|per user|conversion|heterogene|interaction',q)) or (has_week and bool(re.search(r'frequency|orders per user|conversion',q))) or ('control' in q and bool(re.search(r'free.delivery|treatment',q)))
    if experiment:
        if len(cities)>1 or (cities and has_week) or (has_week and len(weeks)>1):return unavailable('ITT inference supports global full-window, one city full-window, or one global week. Intervals and p-values cannot be averaged across selections.')
        if re.search(r'novelty|attenuat|frequency over weeks|weekly frequency trend',q):
            rows=numeric_rows([r for r in load('exp_novelty_tests.csv') if r['metric']=='night_orders'])
            slope=next(r for r in rows if 'linear weekly slope' in r['contrast'])
            return result(f"The free-delivery night-order advantage declined by {abs(slope['difference']):.4f} orders per assigned user per week (95% CI {slope['ci_low']:.4f} to {slope['ci_high']:.4f}; p={slope['p_value']:.3g}).",rows,'outputs/experiment/novelty_tests.csv','Global assigned population; within-user weekly contrasts','orders/user/week',None,'Attenuation does not prove a psychological novelty mechanism.')
        if re.search(r'heterogene|interaction|city differences|city.*(?:frequency|contribution).*differ',q):
            rows=numeric_rows([r for r in load('exp_heterogeneity_tests.csv') if r['segment']=='city'])
            return result('City interaction tests do not establish different treatment effects: '+', '.join(f"night frequency p={r['p_value']:.3f}" if r['outcome']=='night_orders' else f"variable contribution p={r['p_value']:.3f}" for r in rows)+'.',rows,'outputs/experiment/heterogeneity_tests.csv','Global city interaction tests','p-values and Wald statistics',None,'Descriptive city estimates are not proof of heterogeneous treatment effects.')
        metric=('variable_contribution_'+scenario.lower() if re.search(r'contribution|profit|margin|economic|worth it|make money|earnings|loss',q) else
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
        if len(rows)==1 and name=='exp_core_metrics.csv':
            r=rows[0]
            if metric.startswith('variable_contribution'):
                freq=next(x for x in load('exp_core_metrics.csv') if x['metric']=='night_frequency')
                message=(f"Free night delivery increased night orders per assigned user by {float(freq['lift_pct']):.2f}%, but reduced Scenario {scenario} night variable contribution by {inr(r['difference'])} per assigned user "
                         f"(95% CI {inr(r['ci_low'])} to {inr(r['ci_high'])}; p={r['p_value']}). "
                         f"Scaled to {int(r['n_treatment']):,} treated users, the estimated incremental variable-contribution loss is {inr(-r['difference']*r['n_treatment'])}. "
                         'The additional orders did not offset the waived fee and added variable costs in this experiment. Modify the offer and test fee levels before expansion.')
            elif metric=='night_conversion':
                message=f"Night conversion was {100*r['control']:.2f}% in control and {100*r['treatment']:.2f}% with free delivery; difference {100*r['difference']:.2f} percentage points (95% CI {100*r['ci_low']:.2f} to {100*r['ci_high']:.2f} points; p={r['p_value']}). The improvement is inconclusive."
            else:
                unit='INR per assigned user' if metric=='gmv' else 'orders per assigned user' if 'frequency' in metric or 'orders' in metric else 'INR per order'
                message=f"Control: {r['control']:,.3f}; free delivery: {r['treatment']:,.3f}; difference {r['difference']:+,.3f} {unit} (95% CI {r['ci_low']:,.3f} to {r['ci_high']:,.3f}; p={r['p_value']})."
        elif len(rows)==1:
            r=rows[0];unit='orders per assigned user' if metric in ['night_frequency','night_conversion','day_orders','overall_orders'] else 'INR per assigned user'
            message=f"Treatment minus control is {r['difference']:+.3f} {unit} (control {r['control']:.3f}, treatment {r['treatment']:.3f}; 95% CI {r['ci_low']:.3f} to {r['ci_high']:.3f}; p={r['p_value']:.3g})."
        else:message='No single estimate is available for this scope.'
        population=f"{int(rows[0]['n_control']+rows[0]['n_treatment']):,} originally assigned users ({int(rows[0]['n_control']):,} control, {int(rows[0]['n_treatment']):,} free delivery), including zero-order users"
        response=result(message,rows,'dashboard/data/'+name+'; docs/EXPERIMENT_METHODOLOGY.md',f'{cities or "Global"}; {population}; '+(f'week {weeks[0]}' if has_week else 'all eight launch weeks'),
                      'conversion fractions / orders per user / INR per user as labeled',scenario if 'contribution' in metric else None,
                      'Zeros retained. Raw p-values and primary Holm adjustment are shown where available. AOV is conditional on ordering; shared fixed costs are not caused by assignment. Both arms stay in the comparison.')
        if name=='exp_core_metrics.csv' and metric.startswith('variable_contribution'):
            r=rows[0]
            response['presentation']={
                'headline':'Free night delivery increases demand but reduces variable contribution.',
                'frequency_lift':f"+{float(freq['lift_pct']):.2f}%",
                'impact_per_user':inr(r['difference']),
                'scaled_loss':inr(-r['difference']*r['n_treatment']),
                'uncertainty':f"95% CI {inr(r['ci_low'])} to {inr(r['ci_high'])} per assigned user; p={r['p_value']:.3g}",
                'recommendation':'Modify the free-delivery offer before expanding it. Extra orders did not offset lost delivery fees and added variable costs in this experiment.'}
        return response
    raw_q='10' if re.search(r'duplicat|duplicate copies',q) else '11' if re.search(r'\butc\b|z.stamp',q) else None
    if raw_q:
        if cities or has_week or group!='All':return unavailable('Raw audit counts support only the complete source population.')
        rows=official()[raw_q];return result(official_message(raw_q,rows),rows,f'sql/q{raw_q}.sql; cleaning audit','All raw rows before exclusions','rows',None,'Duplicate counts refer to normalized event copies; legitimate refunds are preserved.')
    if re.search(r'all 16|sixteen|after cleaning|all.time|entire dataset',q) and re.search(r'orders|deliver',q):
        if cities or has_week or group!='All' or re.search(r'\bnight|\bday\b',q):return unavailable('The published all-16-week answer is unfiltered. Filtered KPIs cover the eight post-launch weeks.')
        rows=official()['1'];return result(official_message('1',rows),rows,'sql/q01.sql','All 16 weeks, cleaned delivered','orders')
    if re.search(r'break.even|cover.*fixed',q):
        if has_week or group!='All':return unavailable('Historical break-even scenarios use the full 56-night city portfolio; filtered subgroup break-even is unavailable.')
        rows=numeric_rows([r for r in load('break_even.csv') if not cities or r['city'] in cities])
        message='Observed night orders versus break-even volume: '+', '.join(f"{r['city']} {r['observed_orders']:,.0f} observed, {r['break_even_orders_'+scenario.lower()]:,.0f} required under Scenario {scenario}" if r['break_even_orders_'+scenario.lower()] is not None else f"{r['city']}: no volume-based break-even with nonpositive variable contribution" for r in rows)+'.'
        return result(message,rows,'dashboard/data/break_even.csv; reports/UNIT_ECONOMICS.md','Full observed 56-night horizon','orders and INR',scenario,'Holds variable contribution/order and fixed cost constant; scenario, not forecast. Allocations do not establish avoidable costs.')
    if re.search(r'2027|december|future actual|actual.*2026-12',q):return unavailable('Observed data ends November 22, 2026. Ask for the four-week forecast; future actuals are unavailable.')
    if re.search(r'\brevenue\b|how much money|average spending',q) and not re.search(r'\bgmv\b|contribution|profit|margin|\baov\b',q):
        return unavailable('Do you mean gross GMV, net GMV, AOV, or contribution after costs?','clarification')
    if re.search(r'(?:most|least) profitable.*\bcit(?:y|ies)\b|\bcit(?:y|ies)\b.*(?:most|least) profitable',q) and not re.search(r'\btotal\b|per (?:night |day )?order',q):
        return unavailable('Do you mean total contribution by city or contribution per order? Please also specify day or night if you do not want the night default.','clarification')
    metric=('repeat' if re.search(r'repeat|returning|two or more|2 or more|at least two',q) else 'night_share' if (re.search(r'night',q) and re.search(r'share|proportion|percentage',q) and 'refund' not in q and not re.search(r'on.time|punctual',q)) else
            'on_time_rate' if re.search(r'on.time|punctual|within.*promis',q) else 'refund_rate' if re.search(r'refund.*(?:rate|percent|share)|(?:rate|percent).*refund',q) else
            'net_gmv' if re.search(r'net.*gmv|gmv.*minus.*refund',q) else
            'aov' if re.search(r'\baov\b|average.*(?:order|basket)|basket.*value',q) else
            'contribution' if re.search(r'total.*(?:margin|contribution|profit|loss|earnings)|biggest loss(?!.*per (?:night )?order)',q) else 'contribution_per_order' if re.search(r'margin|contribution per|profit per|loss per (?:night )?order|loses? (?:the )?most money per (?:night )?order|least profitable|worst|most negative',q) else
            'contribution' if re.search(r'contribution|profit|loss|losing money|earnings',q) else
            'refunds' if 'refund' in q else 'gmv' if re.search(r'\bgmv\b|gross merchandise',q) else 'orders' if re.search(r'orders|deliveries|order volume',q) else None)
    if metric is None:return friendly_fallback(question)
    day=bool(re.search(r'\bday\b|daytime',q));night=bool(re.search(r'\bnight\b|late.night|overnight',q))
    default_night=bool(re.search(r'loses|loss|least profitable|worst|most negative',q) and re.search(r'\bcit(?:y|ies)\b',q)) and not (day or night)
    band='All' if (day and night) or metric=='night_share' else 'day' if day else 'night' if night or default_night else 'All'
    selected=cities or list(ALIASES)
    scope_text=f"{', '.join(selected)}; launch weeks {weeks}; {band}; {group}"
    if metric=='repeat':
        if day:return unavailable('Supported repeat KPI is night repeat. Ask for daytime customer behavior to see daytime repeat cohorts.','clarification')
        rr=exact_repeat(selected,weeks,'night',group)
        if not rr:return unavailable('Exact night repeat supports the complete eight-week window and city unions; partial-week repeat is unavailable.')
        return result(f"Night repeat for {', '.join(selected)}: {rr['repeat']:,}/{rr['customers']:,} = {100*rr['rate']:.4f}%.",[rr],'dashboard/data/repeat_combinations.csv',scope_text+'; night only','customers; rate fraction',None,'At least two qualifying night orders divided by at least one; exact union counts.')
    rows=filtered(load('cube.csv'),selected,band,weeks,group)
    ranking=bool(re.search(r'rank|compare.*cit|by city|which city|worst|best|highest|lowest|most negative|most profitable',q)) or ('compare' in q and len(cities)>1) or bool(re.search(r'\bcit(?:y|ies)\b',q) and re.search(r'least profitable|biggest loss|loses|loss per order',q))
    if ranking:
        values=[]
        for r in grouped(rows,'city',scenario):
            stat=kpis([x for x in rows if x['city']==r['segment']],scenario,[])
            values.append(dict(city=r['segment'],metric=metric,value=stat[metric],total_contribution=stat['contribution'],contribution_per_order=stat['contribution_per_order']))
        reverse=not bool(re.search(r'worst|lowest|most negative|least|loses|biggest.*loss|most.*loss|loss per order',q))
        values.sort(key=lambda r: r['value'] if r['value'] is not None else float('-inf'),reverse=reverse)
    elif day and night and metric!='night_share':values=[dict(hour_band=r['segment'],value=r[metric]) for r in grouped(rows,'hour_band',scenario)]
    else:values=[dict(metric=metric,value=kpis(rows,scenario,[]) [metric])]
    units='INR' if metric in ['gmv','net_gmv','aov','contribution','contribution_per_order','refunds'] else 'fraction' if metric in ['on_time_rate','refund_rate','night_share'] else 'orders'
    label={'gmv':'Gross GMV','net_gmv':'Net GMV','aov':'Average order value','contribution':'Total contribution','contribution_per_order':'Contribution per order','on_time_rate':'On-time delivery','refund_rate':'Refund rate','night_share':'Night order share','orders':'Delivered orders','refunds':'Refunded GMV'}[metric]
    if ranking and values:
        if metric.startswith('contribution') and values[0]['value'] is not None and values[0]['value']<0:
            message=f"{values[0]['city']} has the {'largest loss' if not reverse else 'smallest loss'} by {label.lower()}: {fmt_metric(metric,values[0]['value'])}. "
            message+=f"Total contribution for this scope is {inr(values[0]['total_contribution'])}; contribution per order is {inr(values[0]['contribution_per_order'])}. "
        else:message=f"{values[0]['city']} has the {'lowest' if not reverse else 'highest'} {label.lower()} at {fmt_metric(metric,values[0]['value'])}. "
        if default_night:message+='Night orders are the default scope for this city-loss question. '
        if default_night and metric=='contribution_per_order' and scenario=='A':
            other=grouped(rows,'city','B')
            match=next((r for r in other if r['segment']==values[0]['city']),None)
            if match:message+=f"For that city, Scenario B is {inr(match['contribution_per_order'])} per night order. "
        message+='City comparison: '+', '.join(f"{v['city']} {fmt_metric(metric,v['value'])}" for v in values)+'.'
    elif metric=='contribution' and day and night:
        by_band={b:kpis([r for r in rows if r['hour_band']==b],scenario,[]) for b in ('night','day')}
        n=by_band['night'];d=by_band['day']
        ns='losing money' if n['contribution']<0 else 'making money';ds='losing money' if d['contribution']<0 else 'making money'
        message=f"Night orders are {ns}: {inr(n['contribution'])} total, {inr(n['contribution_per_order'])} per order; day orders are {ds}: {inr(d['contribution'])} total, {inr(d['contribution_per_order'])} per order."
        values=[dict(hour_band=b,metric='contribution',value=by_band[b]['contribution'],total_contribution=by_band[b]['contribution'],contribution_per_order=by_band[b]['contribution_per_order'],orders=by_band[b]['orders']) for b in ('night','day')]
    elif day and night and metric!='night_share':message=label+': '+', '.join(f"{v['hour_band']} {fmt_metric(metric,v['value'])}" for v in values)+'.'
    elif metric=='contribution':
        stats=kpis(rows,scenario,[])
        kind='making money' if stats['contribution']>=0 else 'losing money'
        period='late-night' if band=='night' else 'daytime' if band=='day' else 'selected'
        message=f"{period.capitalize()} orders are {kind} overall: total contribution is {inr(stats['contribution'])} across {int(stats['orders']):,} orders, or {inr(stats['contribution_per_order'])} per order."
        values=[dict(metric='contribution',value=stats['contribution'],total_contribution=stats['contribution'],contribution_per_order=stats['contribution_per_order'],orders=stats['orders'])]
    else:message=f"{label}: {fmt_metric(metric,values[0]['value'])}."
    return result(message,values,'dashboard/data/cube.csv; dashboard/logic.py',scope_text,units,
                  scenario if metric.startswith('contribution') else None,
                  'Weighted totals/denominators; cleaned delivered orders. Hour/arm fixed expenses are reporting allocations, not avoidable or causal costs. A is literal revenue; B reduces goods base by refunds.')
