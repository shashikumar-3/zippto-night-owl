"""Public aggregate-only Night Operations Command Center."""
import importlib
import inspect
import re
import streamlit as st
import plotly.graph_objects as go
from dashboard.logic import load,filtered,kpis,exact_repeat,grouped
from dashboard.gemini_client import extract_intent
from dashboard.intent_engine import execute as execute_intent

def answer_question(question, context=None):
 """Refresh a stale Ask module after Streamlit hot reload, preserving context."""
 ask_module=importlib.import_module('dashboard.ask')
 target=ask_module.answer
 try:
  supports_context='context' in inspect.signature(target).parameters
 except (TypeError,ValueError):
  supports_context=False
 if not supports_context:
  ask_module=importlib.reload(ask_module)
  target=ask_module.answer
 calls=st.session_state.get('gemini_calls',0)
 intent=None
 if calls<40:
  try:
   st.session_state['gemini_calls']=calls+1
   intent=extract_intent(question,context)
  except Exception:
   intent=None
 if intent is not None:
  previous_question=str((context or {}).get('question','')) if isinstance(context,dict) else ''
  follow=re.fullmatch(r'\s*(?:and|what about|how about)\s+scenario\s+([ab])\s*\??\s*',str(question),re.I)
  if follow and re.search(r'free|delivery|experiment|contribution|margin|profit',previous_question,re.I):
   intent=intent.model_copy(update={'metric':'experiment_variable_contribution' if re.search(r'free|delivery|experiment',previous_question,re.I) else intent.metric,'analytical_intent':'experiment' if re.search(r'free|delivery|experiment',previous_question,re.I) else intent.analytical_intent,'scenario':follow.group(1).upper(),'experiment_group':'both'})
  response=execute_intent(intent,question,context)
  response['_assistant_mode']='Gemini intent + validated aggregate engine'
  return response
 response=target(question,context)
 response['_assistant_mode']='Deterministic fallback' if calls<40 else 'Deterministic fallback (session usage limit)'
 return response
st.set_page_config(page_title='Zippto Night Operations',layout='wide')
st.markdown('<style>.stApp{background:#071426;color:#edf4ff}.block-container{max-width:1500px}h1,h2,h3{color:#edf4ff}[data-testid="stMetric"]{background:#10233b;border-radius:10px;padding:12px}</style>',unsafe_allow_html=True)
st.caption('ZIP P TO / OPERATIONS INTELLIGENCE');st.title('Night Operations Command Center')
st.caption('28 September - 22 November 2026 | IST | Cleaned delivered orders')
def money(v):
 if v is None:return 'Unavailable'
 sign='-' if v<0 else '';a,b=f'{abs(v):.2f}'.split('.');last=a[-3:];a=a[:-3];parts=[]
 while a:parts.insert(0,a[-2:]);a=a[:-2]
 return sign+'INR '+','.join(parts+[last])+'.'+b

def chart(fig,title):
 fig.update_layout(title=title,template='plotly_dark',paper_bgcolor='#071426',plot_bgcolor='#071426',margin=dict(t=55,b=35,l=25,r=25),legend=dict(orientation='h'))
 st.plotly_chart(fig,width='stretch')
try:
 cube=load('cube.csv');hours=load('hour_cube.csv');cities=sorted({r['city'] for r in cube})
except (OSError,ValueError):
 st.error('Public dashboard assets are missing or invalid. Run the offline export and include dashboard/data in the deployment.');st.stop()
with st.sidebar:
 st.header('Operational filters')
 if st.button('Reset filters'):
  for key in ['cities','weeks','band','group','scenario']:st.session_state.pop(key,None)
 selected=st.multiselect('Cities',cities,default=cities,key='cities')
 weeks=st.multiselect('Weeks since launch',list(range(1,9)),default=list(range(1,9)),key='weeks')
 band=st.selectbox('Hour band',['All','night','day'],key='band')
 group=st.selectbox('Assignment arm',['All','control','free_delivery'],key='group')
 scenario=st.radio('Financial scenario',['A','B'],key='scenario',help='A: literal cost sheet. B: refunds reduce goods revenue base.')
page=st.radio('Section',['Executive Overview','Profitability Lab','Experiment Lab','Operational Diagnostics','Daytime Customer Behavior','Demand Forecast','Ask the Data'],horizontal=True)
rows=filtered(cube,selected,band,weeks,group);k=kpis(rows,scenario,[]);suffix=scenario.lower()
st.caption(f"Operational scope: {', '.join(selected) or 'no cities'} | weeks {', '.join(map(str,weeks)) or 'none'} | {band} | {group} | scenario {scenario}")
if page not in ['Executive Overview','Profitability Lab','Operational Diagnostics']:
 st.caption('The sidebar above filters operational pages only; this section uses the independent scope controls shown below.')
if page in ['Executive Overview','Profitability Lab','Operational Diagnostics'] and not rows:st.info('No observations match these selections. Select a city and week.');st.stop()
if page=='Executive Overview':
 st.subheader('Night variable contribution is positive; full night operations lose money')
 st.caption('Portfolio conclusion across all cities and eight weeks, under both accounting scenarios. Cards below use your selections.')
 repeat=exact_repeat(selected,weeks,band,group)
 values=[('Delivered orders',f"{int(k['orders']):,}"),('Gross GMV',money(k['gmv'])),('Net GMV',money(k['net_gmv'])),('AOV',money(k['aov'])),('Total contribution',money(k['contribution'])),('Contribution / order',money(k['contribution_per_order'])),('Night share',f"{k['night_share']:.2%}"),('On-time',f"{k['on_time_rate']:.2%}"),('Refund rate',f"{k['refund_rate']:.2%}"),('Night repeat',f"{repeat['rate']:.2%}" if repeat and repeat['rate'] is not None else 'Unavailable')]
 for start in [0,5]:
  for c,(label,value) in zip(st.columns(5),values[start:start+5]):c.metric(label,value)
 st.caption('Repeat counts are exact city-union/arm queries and require night-only, all eight weeks. Rates use summed numerators and denominators.')
 for grain,title in [('launch_week','Weekly demand and contribution'),('hour_band','Day versus night'),('city','City performance')]:
  g=grouped(rows,grain,scenario)
  chart(go.Figure([go.Bar(x=[r['segment'] for r in g],y=[r['orders'] for r in g],name='Orders'),go.Scatter(x=[r['segment'] for r in g],y=[r['contribution_per_order'] for r in g],name='INR / order',yaxis='y2')]).update_layout(yaxis2=dict(overlaying='y',side='right',title='INR / order')),title)
elif page=='Profitability Lab':
 g=grouped(rows,'city',scenario)
 chart(go.Figure(go.Bar(x=[r['segment'] for r in g],y=[r['contribution'] for r in g],marker_color=['#fb7185' if r['contribution']<0 else '#62d8c4' for r in g])),'Selected contribution by city (INR)')
 st.dataframe([dict(city=r['segment'],orders=r['orders'],contribution=r['contribution'],per_order=r['contribution_per_order']) for r in g],hide_index=True)
 wf=k['waterfall'];chart(go.Figure(go.Waterfall(x=[r['component'] for r in wf],y=[r['INR'] for r in wf],measure=['relative']*5+['total'])),'Revenue-to-contribution bridge (INR)')
 st.metric('Variable contribution',money(sum(float(r['variable_'+suffix]) for r in rows)));st.metric('Allocated fixed expense',money(k['fixed_cost']))
 st.warning('Fixed costs are reporting allocations under arm or hour filters. Closing an hour does not automatically save its allocation. Empty store-night costs remain in the full ledger.')
 st.subheader('Break-even scenarios: full 56-night horizon')
 st.dataframe([r for r in load('break_even.csv') if r['city'] in selected],hide_index=True)
 st.caption('Frozen full-window night scenario; week, band and arm controls do not apply. Holds variable contribution/order and fixed costs constant; no guaranteed demand response. Nonpositive variable contribution has no finite volume break-even.')
 dist=[r for r in load('distribution_'+suffix+'.csv') if r['city'] in selected]
 chart(go.Figure(go.Bar(x=[float(r['bin_lower']) for r in dist],y=[int(r['store_nights']) for r in dist])),'Store-night contribution distribution: full window, selected cities')
 st.dataframe([r for r in load('store_summary.csv') if r['city'] in selected],hide_index=True)
elif page=='Operational Diagnostics':
 hr=filtered(hours,selected,band,weeks,group);g=grouped(hr,'hour_ist',scenario);g.sort(key=lambda r:int(r['segment']))
 for metric,title in [('orders','Hourly demand'),('contribution_per_order','Hourly allocated contribution / order'),('on_time_rate','Hourly on-time delivery')]:chart(go.Figure(go.Bar(x=[r['segment'] for r in g],y=[r[metric] for r in g])),title)
 st.caption('Hourly expense is allocated from each store-night and is not independently avoidable.')
 for grain in ['city','hour_band']:
  st.dataframe([dict(segment=r['segment'],orders=r['orders'],on_time=r['on_time_rate'],refund_rate=r['refund_rate']) for r in grouped(rows,grain,scenario)],hide_index=True)
 st.subheader('Privacy-safe city/date diagnostic')
 st.caption('Full-window night totals by selected cities; arm/week/band filters do not apply. These are city-date aggregates, not individual stores. Cells require at least five orders.')
 st.dataframe([r for r in load('store_nights.csv') if r['city'] in selected],hide_index=True)
elif page=='Experiment Lab':
 st.info('Experiment controls are separate: operational city/week/band/arm filters are ignored. Both assigned arms are always retained. Scenario A/B affects global contribution outcomes only.')
 scope=st.selectbox('Experiment population',['Global ITT']+cities,key='exp_scope')
 core=load('exp_core_metrics.csv');by={r['metric']:r for r in core}
 if scope=='Global ITT':
  pop=load('exp_population.csv');st.dataframe(pop,hide_index=True);st.caption('42,000 originally assigned users, including zero-order users; 20,902 control and 21,098 treatment.')
  wanted=['night_conversion','night_frequency','variable_contribution_'+suffix,'night_aov','gmv','day_orders','overall_orders']
  st.dataframe([by[x] for x in wanted],hide_index=True)
  st.caption('Raw p-values and Holm-adjusted primary outcomes are retained. Scenario B is a sensitivity. AOV/active metrics depend on realized ordering; nonsignificance is not proof of no effect.')
  choice=st.selectbox('Effect with 95% interval',wanted);r=by[choice]
  chart(go.Figure(go.Scatter(x=[float(r['difference'])],y=[choice],mode='markers',error_x=dict(type='data',array=[float(r['ci_high'])-float(r['difference'])],arrayminus=[float(r['difference'])-float(r['ci_low'])]))),'Treatment minus control')
  st.subheader('Randomisation diagnostics');st.dataframe(load('exp_randomization_balance.csv'),hide_index=True);st.caption('Balance diagnostics support comparability but cannot prove assignment integrity.')
 else:
  st.caption('City subgroup ITT: full horizon, both arms. Only validated scenario A subgroup economics is available; scenario B subgroup inference is unavailable.')
  st.dataframe([r for r in load('exp_city_effects.csv') if r['level']==scope and (suffix=='a' or r['outcome']=='night_orders')],hide_index=True)
 st.subheader('Weekly attenuation: global ITT')
 week=st.selectbox('Weekly estimate',['All weeks']+list(range(1,9)),key='exp_week')
 weekly=[r for r in load('exp_weekly_novelty.csv') if r['metric']=='night_orders' and (week=='All weeks' or int(r['week'])==week)]
 fig=go.Figure()
 for arm in ['control','treatment']:fig.add_scatter(x=[int(r['week']) for r in weekly],y=[float(r[arm]) for r in weekly],name=arm,mode='lines+markers')
 chart(fig,'Night orders per assigned user: global weekly estimates');st.dataframe(weekly,hide_index=True)
 st.dataframe([r for r in load('exp_novelty_tests.csv') if r['metric']=='night_orders'],hide_index=True)
 st.caption('Within-user time contrasts account for repeated weeks. Attenuation does not establish a psychological novelty mechanism. Weekly intervals are pointwise; multiweek intervals are not averaged.')
 st.subheader('City heterogeneity tests');st.dataframe(load('exp_heterogeneity_tests.csv'),hide_index=True);st.caption('Subgroup differences do not establish heterogeneity; city frequency interaction p=0.321 and variable contribution p=0.604.')
 comp=['goods_contribution_a','delivery_fee','rider_cost','packaging_cost'];ys=[float(by[x]['difference'])*(-1 if x in ['rider_cost','packaging_cost'] else 1) for x in comp]
 chart(go.Figure(go.Waterfall(x=comp+['Variable effect A'],y=ys+[float(by['variable_contribution_a']['difference'])],measure=['relative']*4+['total'])),'Global incremental economics: INR per assigned user, scenario A')
 st.dataframe([r for r in load('exp_incremental_economics.csv') if r['metric']=='variable_contribution_'+suffix and r['population'].startswith('observed')],hide_index=True)
 st.caption('Scales to the observed treated population under no interference. Shared fixed costs are not treatment-caused; additional costs shown are explicit sensitivity assumptions.')
 st.success('Modify the offer and test alternative fee levels before expansion. Frequency rises, variable contribution falls, conversion improvement is inconclusive, and initial lift attenuates. Do not close cities based only on descriptive treatment subgroups.')
elif page=='Daytime Customer Behavior':
 st.subheader('Daytime behavior around night adoption')
 st.caption('Descriptive cohorts use the full 56-day pre-launch and post-launch windows. Night customers are selected by a post-launch night order, so this comparison is not causal.')
 city_options=['All']+cities
 daytime_city=st.selectbox('Customer home city',city_options,key='daytime_city')
 cohort_rows=[r for r in load('bonus_daytime_cohorts.csv') if r['city']==daytime_city]
 if not cohort_rows:st.info('No public cohort aggregate is available for this city.')
 else:
  st.dataframe(cohort_rows,hide_index=True)
  plot_rows=[r for r in cohort_rows if r['period'] in ['pre_launch_day','post_launch_day']]
  fig=go.Figure()
  for cohort_name in ['night_customer','no_night_order']:
   subset=[r for r in plot_rows if r['cohort']==cohort_name]
   fig.add_bar(name=cohort_name.replace('_',' '),x=[r['period'].replace('_',' ') for r in subset],y=[float(r['day_orders_per_assigned_user']) for r in subset])
  chart(fig,'Day orders per assigned customer: matched 56-day windows')
  ret=[r for r in load('bonus_retention.csv') if r['city']==daytime_city]
  st.subheader('Daytime repeat and retention');st.dataframe(ret,hide_index=True)
 itt=load('bonus_phase5_itt_daytime.csv');st.subheader('Randomized ITT evidence');st.dataframe(itt,hide_index=True)
 st.caption('ITT includes every originally assigned user, including people with zero orders. Cohort comparisons are descriptive and may reflect selection; the randomized ITT is the causal evidence for the offer.')
elif page=='Demand Forecast':
 st.subheader('Four-week night demand forecast')
 st.caption('Archived forecast-origin exercise: 23 Nov–20 Dec 2026, using data through 22 Nov 2026. The target dates have passed, but no later actuals are in the supplied dataset; these are forecast estimates, not observed results.')
 fc_city=st.selectbox('Forecast geography',['All']+cities,key='forecast_city')
 fc_scenario=st.radio('Forecast accounting scenario',['A','B'],horizontal=True,key='forecast_scenario')
 daily=[r for r in load('forecast_daily.csv') if r['city']==fc_city]
 weekly=[r for r in load('forecast_weekly.csv') if r['city']==fc_city]
 financial=[r for r in load('forecast_financial.csv') if r['city']==fc_city and r['scenario']==fc_scenario]
 if not daily:st.info('No forecast aggregate available for this selection.')
 else:
  fig=go.Figure();fig.add_scatter(x=[r['date'] for r in daily],y=[float(r['forecast']) for r in daily],name='Expected orders',mode='lines')
  fig.add_scatter(x=[r['date'] for r in daily],y=[float(r['upper80']) for r in daily],name='80% upper',line=dict(width=0),showlegend=False)
  fig.add_scatter(x=[r['date'] for r in daily],y=[float(r['lower80']) for r in daily],name='80% interval',fill='tonexty',line=dict(width=0))
  chart(fig,'Expected night orders per day with conditional 80% interval')
  st.dataframe(weekly,hide_index=True);st.subheader(f'Scenario {fc_scenario} forecast economics');st.dataframe(financial,hide_index=True)
  st.caption('Moving average was selected by chronological rolling-origin backtests. Only eight post-launch weeks and four aligned residual blocks are available. Fixed costs assume all eligible stores operate for 28 nights; the interval omits model and policy uncertainty. Scenario A/B are accounting sensitivities, not causal predictions.')
 st.subheader('Backtest comparison');st.dataframe(load('forecast_model_comparison.csv'),hide_index=True)
elif page=='Ask the Data':
 st.subheader('Ask the Data')
 st.caption('Gemini identifies intent when configured; every number comes from validated public aggregates. The assistant falls back to deterministic routing, never executes SQL or exposes private records.')
 if 'ask_history' not in st.session_state:st.session_state.ask_history=[]
 if st.button('Clear conversation',key='clear_ask'):st.session_state.ask_history=[]
 suggestions=['Is free night delivery profitable?','Which city loses the most money per night order?','How many night customers also ordered during the day?','What is the four-week forecast for Mumbai?','What was the night on-time rate?']
 st.caption('Suggested business questions')
 suggested=None
 for index,(col,prompt) in enumerate(zip(st.columns(3)+st.columns(2),suggestions)):
  if col.button(prompt,key=f'suggest_{index}'):suggested=prompt
 for entry in st.session_state.ask_history:
  with st.chat_message('user'):st.markdown(entry['question'])
  with st.chat_message('assistant'):
   response=entry['response']
   st.caption(response.get('_assistant_mode','Deterministic fallback'))
   if response['status']=='answer' and response.get('presentation'):
    display=response['presentation']
    st.markdown(f"**{display['headline']}**")
    left,right=st.columns(2)
    left.metric('Night order frequency uplift',display['frequency_lift'])
    right.metric('Contribution impact / assigned user',display['impact_per_user'])
    st.markdown(f"**Estimated incremental variable-contribution loss:** {display['scaled_loss']}")
    st.markdown(f"**Business recommendation:** {display['recommendation']}")
    st.caption(display['uncertainty'])
   elif response['status']=='answer':st.markdown(response['answer'])
   elif response['status']=='clarification':st.info(response['answer'])
   else:st.warning(response['answer'])
   with st.expander('Scope, source and methodology'):
    st.markdown(f"**Scope:** {response['scope']}  \n**Source:** {response['source']}"+(f"  \n**Accounting scenario:** {response['scenario']}" if response.get('scenario') else ''))
    if response.get('limitations'):st.caption(response['limitations'])
    if len(response.get('data',[]))>1:
     st.dataframe([{key.replace('_',' ').title():value for key,value in row.items()} for row in response['data']],hide_index=True)
 question=st.chat_input('Ask about orders, margin, experiment, daytime behavior or forecast')
 if suggested or question:
  prompt=suggested or question
  previous=st.session_state.ask_history[-1] if st.session_state.ask_history else None
  context=dict(previous['response'],question=previous['question']) if previous else None
  with st.spinner('Understanding your question and checking the validated data…'):
   response=answer_question(prompt,context)
  st.session_state.ask_history.append(dict(question=prompt,response=response))
  st.rerun()
