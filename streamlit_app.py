"""Public aggregate-only Night Operations Command Center."""
import importlib
import inspect
import re
import streamlit as st
import plotly.graph_objects as go
from dashboard.logic import load,filtered,kpis,exact_repeat,grouped
import dashboard.gemini_client as gemini_client
extract_intent=gemini_client.extract_intent
from dashboard.intent_engine import execute as execute_intent

_phrase_reload_attempted=False
def phrase_explanation(question, verified_result):
 """Resolve the optional phrase helper without making app startup depend on it."""
 global _phrase_reload_attempted,gemini_client
 target=getattr(gemini_client,'phrase_explanation',None)
 if not callable(target) and not _phrase_reload_attempted:
  _phrase_reload_attempted=True
  try:
   importlib.invalidate_caches()
   gemini_client=importlib.reload(gemini_client)
   target=getattr(gemini_client,'phrase_explanation',None)
  except Exception:
   target=None
 return target(question,verified_result) if callable(target) else None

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
  # Normalize a late-night profitability request so both margin scales are
  # calculated from the same selected orders, even if the model emitted only
  # the total-contribution metric.
  if re.search(r'late[ -]?night|night',str(question),re.I) and re.search(r'profit|money|making|losing|contribution|margin',str(question),re.I) and intent.metric in ('contribution','contribution_per_order'):
   metrics=list(dict.fromkeys([*intent.metrics,'contribution','contribution_per_order']))
   intent=intent.model_copy(update={'hour_band':'night','metrics':metrics})
  response=execute_intent(intent,question,context)
  explanation=phrase_explanation(question,response) if response.get('status')=='answer' else None
  response['explanation']=explanation or deterministic_explanation(response)
  response['_assistant_mode']='Gemini intent + grounded explanation' if explanation else 'Gemini intent + deterministic wording'
  return response
 response=target(question,context)
 response['explanation']=deterministic_explanation(response)
 response['_assistant_mode']='Deterministic fallback' if calls<40 else 'Deterministic fallback (session usage limit)'
 return response

def deterministic_explanation(response):
 """A short, topic-aware interpretation when AI phrasing is unavailable."""
 text=str(response.get('source','')).lower()+' '+str(response.get('scope','')).lower()
 if 'exp_' in text or 'experiment' in text or 'assigned-user' in text:
  return 'This comparison follows original assignment and keeps zero-order users in the denominator; shared store costs are not treated as caused by the offer.'
 if 'forecast' in text:
  return 'This is a forecast estimate rather than an observed outcome, and its range reflects the limited post-launch history.'
 if 'daytime' in text or 'cohort' in text:
  return 'This describes the selected customer cohort; it does not by itself show that night ordering caused daytime behavior.'
 if 'contribution' in str(response.get('answer','')).lower() or response.get('scenario'):
  return 'Contribution includes the stated accounting scenario; costs allocated to a filtered segment are not necessarily avoidable.'
 if response.get('status')=='answer':
  return 'The figures are calculated from the validated aggregate data for the scope shown below.'
 return ''
st.set_page_config(page_title='Zippto Night Operations',layout='wide')
st.markdown("""<style>
:root {color-scheme:dark}
.stApp {background:radial-gradient(ellipse at 90% 0%,rgba(29,111,113,.16),transparent 42%),radial-gradient(circle,rgba(133,170,190,.045) 1px,transparent 1px),linear-gradient(145deg,#18283c,#1b3040 65%,#193c43);background-size:auto,24px 24px,auto;color:#e7edf4}
.block-container {max-width:1280px;padding:1.4rem clamp(1rem,3.5vw,3rem) 3rem}
h1 {font-size:2.15rem!important;font-weight:650!important;letter-spacing:-.055rem;line-height:1.15!important}
h2 {font-size:1.35rem!important;font-weight:600!important;letter-spacing:-.02rem}
h3 {font-size:1.12rem!important;font-weight:600!important}
p,li {line-height:1.65}
[data-testid="stCaptionContainer"] {color:#a8b5c5}
[data-testid="stSidebar"] {background:#213448;border-right:1px solid #263445}
[data-testid="stSidebar"] .block-container {padding-top:1.5rem}
[data-testid="stSidebar"] [role="radiogroup"] {gap:.2rem}
[data-testid="stSidebar"] [role="radiogroup"] label {padding:.45rem .25rem;font-size:.9rem}
[data-testid="stMetric"] {background:#263b4e;border:1px solid #3b5368;border-radius:12px;padding:1rem 1.1rem;height:116px;box-shadow:0 6px 20px rgba(0,0,0,.12)}
[data-testid="stMetricLabel"] {min-height:1.8rem;color:#a8b5c5;font-size:.8rem;white-space:normal;letter-spacing:.015rem}
[data-testid="stMetricValue"] {font-size:clamp(1rem,1.45vw,1.5rem);font-weight:550;line-height:1.35;font-variant-numeric:tabular-nums;white-space:nowrap;overflow-wrap:normal;letter-spacing:-.035rem}
[data-testid="stMetricValue"]>div {text-overflow:clip;overflow:visible;white-space:nowrap}
[data-testid="stDataFrame"], [data-testid="stPlotlyChart"] {border-radius:5px;overflow:hidden}
[data-testid="stChatMessage"] {background:#263b4e;border:1px solid #3b5368;border-radius:6px;padding:1.2rem;margin-bottom:1rem}
.stButton>button {border-radius:5px;border-color:#354559;background:transparent;white-space:normal;height:auto;min-height:2.5rem;text-align:left}
.stButton>button:hover {border-color:#68b8ad;color:#a6e0d5}
[data-testid="stExpander"] {border-radius:5px;border-color:#2a3849}
[data-testid="stAlert"] {border-radius:5px}
a {color:#8bd2c5}
[data-testid="stSidebar"] label:has(input:checked) {background:rgba(87,178,165,.12);border-left:3px solid #72b9ae;border-radius:5px;color:#b7eee3}
.zippto-hero {padding:1rem 1.3rem;margin-bottom:1rem;border:1px solid #29414e;border-radius:14px;background:radial-gradient(ellipse at top right,rgba(59,153,149,.18),transparent 65%),linear-gradient(110deg,#243d54,#214650);box-shadow:0 10px 35px rgba(0,0,0,.12)}
.zippto-hero .brand {color:#8bd2c5;font-size:.72rem;letter-spacing:.18rem;font-weight:700}
.zippto-hero h1 {margin:.4rem 0!important;padding:0!important}
.zippto-hero p {margin:0;color:#a8b5c5;font-size:.85rem}
@media(min-width:701px) and (max-width:1000px) {[data-testid="stMetricValue"] {font-size:1rem}}

@media(max-width:700px) {
 .block-container {padding:1rem 1rem 3rem}
 h1 {font-size:1.65rem!important}
 [data-testid="stMetric"] {min-height:86px;padding:.85rem}
 [data-testid="stMetricValue"] {font-size:1.45rem}
 [data-testid="stChatMessage"] {padding:.8rem}
}
</style>""",unsafe_allow_html=True)
st.markdown('<div class="zippto-hero"><div class="brand">ZIPPTO / NIGHT OWL</div><h1>Night Operations Command Center</h1><p>28 Sep &ndash; 22 Nov 2026 &middot; Indian Standard Time &middot; Cleaned, delivered orders</p></div>',unsafe_allow_html=True)
NAV_ICONS=dict(zip(['Executive Overview','Profitability Lab','Experiment Lab','Operational Diagnostics','Daytime Customer Behavior','Demand Forecast','Ask the Data'],[chr(n) for n in [0x1F4CA,0x1F4B0,0x1F9EA,0x1F69A,0x1F465,0x1F4C8,0x1F916]]))

def money(v):
 if v is None:return 'Unavailable'
 sign='-' if v<0 else '';a,b=f'{abs(v):.2f}'.split('.');last=a[-3:];a=a[:-3];parts=[]
 while a:parts.insert(0,a[-2:]);a=a[:-2]
 return sign+'₹'+','.join(parts+[last])+'.'+b

def readable_evidence(rows):
 """Convert allowlisted aggregate fields into a compact business-facing table."""
 labels={'city':'City','value':'Result','metric':'Measure','hour_band':'Hour band','repeat':'Repeat customers','customers':'Night customers','rate':'Repeat rate','forecast':'Forecast orders','lower80':'80% lower bound','upper80':'80% upper bound','model':'Forecast model','control':'Control','treatment':'Free delivery','difference':'Difference','ci_low':'95% CI lower','ci_high':'95% CI upper','p_value':'p-value','n_control':'Control users','n_treatment':'Treatment users','orders':'Orders','contribution_per_order':'Contribution / order','total_contribution':'Total contribution','scenario':'Scenario','experiment_group':'Assignment group','night_customers':'Night customers','repeat_customers':'Repeat customers','night_frequency':'Night orders / assigned user','lift_pct':'Frequency lift','gross_gmv':'Gross GMV','net_gmv':'Net GMV','on_time_rate':'On-time rate','refund_rate':'Refund rate','orders_per_assigned_user':'Orders / assigned user','daytime_active_users':'Daytime-active customers','assigned_users':'Assigned users','daytime_orders':'Daytime orders','daytime_aov':'Daytime AOV','daytime_conversion':'Daytime conversion','repeat_day_customers':'Repeat daytime customers','delivered_orders':'Delivered orders','city_rank':'City rank','net_gmv_inr':'Net GMV','night_orders':'Night orders','all_orders':'All delivered orders','night_share_pct':'Night order share','aov_inr':'AOV','on_time_orders':'On-time orders','eligible_orders':'Eligible orders','on_time_pct':'On-time rate','contribution_a_inr':'Contribution, Scenario A','contribution_b_inr':'Contribution, Scenario B','margin_per_order_a_inr':'Contribution/order, Scenario A','margin_per_order_b_inr':'Contribution/order, Scenario B','worst_rank_a':'Worst-city rank, Scenario A','worst_rank_b':'Worst-city rank, Scenario B','repeat_pct':'Night repeat rate','refunds_inr':'Refunded GMV','gmv_inr':'Gross GMV','refund_rate_pct':'Refund rate','duplicate_order_rows_removed':'Duplicate rows removed','raw_utc_timestamp_rows':'Raw UTC timestamp rows','orders_per_assigned_user':'Night orders / assigned user'}
 metric_labels={'contribution':'Fully loaded contribution','contribution_per_order':'Contribution per order','gmv':'Gross GMV','net_gmv':'Net GMV','aov':'Average order value','orders':'Delivered orders','on_time_rate':'On-time delivery','refund_rate':'Refund rate','night_share':'Night order share','night_frequency':'Night order frequency','night_conversion':'Night conversion','variable_contribution_a':'Variable contribution, Scenario A','variable_contribution_b':'Variable contribution, Scenario B'}
 if not rows:return []
 keys=[]
 preferred=['city','metric','hour_band','scenario','value','forecast','lower80','upper80','model','repeat','customers','assigned_users','daytime_active_users','daytime_orders','daytime_aov','daytime_conversion','repeat_day_customers','rate','total_contribution','contribution_per_order','control','treatment','difference','ci_low','ci_high','p_value','orders','n_control','n_treatment','delivered_orders','city_rank','net_gmv_inr','night_orders','all_orders','night_share_pct','aov_inr','on_time_orders','eligible_orders','on_time_pct','contribution_a_inr','contribution_b_inr','margin_per_order_a_inr','margin_per_order_b_inr','worst_rank_a','worst_rank_b','repeat_pct','refunds_inr','gmv_inr','refund_rate_pct','duplicate_order_rows_removed','raw_utc_timestamp_rows','orders_per_assigned_user']
 present={key for row in rows for key in row}
 keys=[key for key in preferred if key in present][:8]
 if any(row.get('metric')=='contribution' and 'total_contribution' in row for row in rows):keys=[key for key in keys if key!='value']
 if not keys:keys=list(rows[0])[:6]
 # Limit dense statistical rows while keeping estimates and uncertainty.
 out=[]
 for row in rows[:16]:
  item={}
  metric=str(row.get('metric','')).lower()
  for key in keys:
   value=row.get(key)
   if value is None:item[labels.get(key,key.replace('_',' ').title())]='Unavailable';continue
   try:number=float(value)
   except (TypeError,ValueError):number=None
   if number is None:shown=metric_labels.get(str(value),str(value)) if key=='metric' else str(value)
   elif key=='p_value':shown=f'{number:.3g}'
   elif key in ('rate','on_time_rate','refund_rate','lift_pct','night_share_pct','on_time_pct','repeat_pct','refund_rate_pct') or 'conversion' in key:shown=f'{number*100:.2f}%' if key in ('rate','on_time_rate','refund_rate') or 'conversion' in key else f'{number:.2f}%'
   elif key=='value' and metric in ('gmv','net_gmv','aov','contribution','contribution_per_order','variable_contribution_a','variable_contribution_b'):shown=money(number)
   elif key=='value' and metric in ('orders','night_orders','overall_orders'):shown=f'{number:,.0f}'
   elif key=='value' and metric in ('on_time_rate','refund_rate','night_share'):shown=f'{number:.2%}'
   elif any(term in key for term in ('gmv','contribution','aov','refund','cost','fee','revenue','inr')) or (key in ('control','treatment','difference','ci_low','ci_high') and any(term in metric for term in ('contribution','gmv','aov'))):shown=money(number)
   elif key in ('orders','repeat','customers','night_customers','repeat_customers','assigned_users','daytime_active_users','daytime_orders','repeat_day_customers','n_control','n_treatment','delivered_orders','city_rank','night_orders','all_orders','on_time_orders','eligible_orders','worst_rank_a','worst_rank_b','duplicate_order_rows_removed','raw_utc_timestamp_rows'):shown=f'{number:,.0f}'
   elif key in ('control','treatment','difference','ci_low','ci_high') and ('frequency' in metric or 'orders' in metric):shown=f'{number:.4f}'
   else:shown=f'{number:,.3f}'
   item[labels.get(key,key.replace('_',' ').title())]=shown
  out.append(item)
 return out

def chart(fig,title):
 fig.update_layout(title=dict(text=title,font=dict(size=17,color='#e7edf4')),template='plotly_dark',
  paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)',height=360,
  colorway=['#72b9ae','#e5ad68','#8ea8d8','#b7a0ce'],
  font=dict(family='Arial, sans-serif',size=12,color='#a8b5c5'),
  margin=dict(t=65,b=50,l=50,r=50),legend=dict(orientation='h',y=-.2,x=0),
  hoverlabel=dict(bgcolor='#1d2b3c',font_size=13),bargap=.36)
 fig.update_xaxes(showgrid=False,zeroline=False,automargin=True)
 fig.update_yaxes(gridcolor='#263445',zerolinecolor='#5a6a7f',automargin=True)
 for trace in fig.data:
  if trace.type=='waterfall':
   trace.update(increasing=dict(marker_color='#72b9ae'),decreasing=dict(marker_color='#dd7d85'),totals=dict(marker_color='#8ea8d8'),connector=dict(line=dict(color='#516174',width=1)))
 st.plotly_chart(fig,width='stretch',config={'displaylogo':False,'displayModeBar':'hover','responsive':True})

try:
 cube=load('cube.csv');hours=load('hour_cube.csv');cities=sorted({r['city'] for r in cube})
except (OSError,ValueError):
 st.error('Public dashboard assets are missing or invalid. Run the offline export and include dashboard/data in the deployment.');st.stop()
with st.sidebar:
 st.markdown('### Workspace')
 page=st.radio('Section',['Executive Overview','Profitability Lab','Experiment Lab','Operational Diagnostics','Daytime Customer Behavior','Demand Forecast','Ask the Data'],label_visibility='collapsed',format_func=lambda name: NAV_ICONS[name]+' '+name)
 st.divider()
 with st.expander('Filter operational results',expanded=page in ['Executive Overview','Profitability Lab','Operational Diagnostics']):
  if st.button('Reset filters'):
   for key in ['cities','weeks','band','group']:st.session_state.pop(key,None)
  selected=st.multiselect('Cities',cities,default=cities,key='cities')
  weeks=st.multiselect('Weeks since launch',list(range(1,9)),default=list(range(1,9)),key='weeks')
  band=st.selectbox('Hour band',['All','night','day'],key='band')
  group=st.selectbox('Assignment arm',['All','control','free_delivery'],key='group')
 st.caption('Night = 00:00–04:00 IST. Financial amounts in INR.')
 st.markdown('[Business report](https://github.com/shashikumar-3/zippto-night-owl/blob/main/reports/Zippto_Night_Owl_Business_Analytics_Report.pdf)  ·  [SQL & methodology](https://github.com/shashikumar-3/zippto-night-owl)')
rows=filtered(cube,selected,band,weeks,group);scenario='A';k=kpis(rows,scenario,[]);suffix=scenario.lower()
st.markdown('## '+NAV_ICONS[page]+' '+page)
if page in ['Executive Overview','Profitability Lab','Operational Diagnostics']:
 st.caption(f"{', '.join(selected) or 'No cities'}  ·  Weeks {', '.join(map(str,weeks)) or 'none'}  ·  {band.title()} hours  ·  {group.replace('_',' ').title()}")
if page not in ['Executive Overview','Profitability Lab','Operational Diagnostics']:
 st.caption('The sidebar above filters operational pages only; this section uses the independent scope controls shown below.')
if page in ['Executive Overview','Profitability Lab','Operational Diagnostics'] and not rows:st.info('No observations match these selections. Select a city and week.');st.stop()
if page=='Executive Overview':
 scenario='A';suffix='a';k=kpis(rows,scenario,[])
 st.markdown('**Eight-week finding:** Night orders cover variable costs, but do not cover the full store operating cost.')
 st.caption('Contribution cards use Scenario A (literal cost-sheet interpretation). Scenario B is available in Profitability Lab. Variable contribution can be positive while fully loaded night contribution is negative.')
 repeat=exact_repeat(selected,weeks,'night' if band=='All' else band,group)
 values=[('Delivered orders',f"{int(k['orders']):,}"),('Gross GMV',money(k['gmv'])),('Net GMV',money(k['net_gmv'])),('AOV',money(k['aov'])),('Total contribution',money(k['contribution'])),('Contribution / order',money(k['contribution_per_order'])),('Night share',f"{k['night_share']:.2%}"),('On-time',f"{k['on_time_rate']:.2%}"),('Refund rate',f"{k['refund_rate']:.2%}"),('Night repeat',f"{repeat['rate']:.2%}" if repeat and repeat['rate'] is not None else 'Unavailable')]
 for start,count in [(0,3),(3,3),(6,4)]:
  if start==6:st.divider();st.caption('SERVICE & CUSTOMER HEALTH')
  for c,(label,value) in zip(st.columns(count),values[start:start+count]):c.metric(label,value)
 st.caption('Repeat counts are exact distinct-customer city-union/arm queries. Night repeat is shown for night or All hour-band scope and all eight weeks; day-only or partial-week selections are unavailable. Rates use their exact denominators.')
 for grain,title in [('launch_week','Weekly demand and contribution'),('hour_band','Day versus night'),('city','City performance')]:
  g=grouped(rows,grain,scenario)
  chart(go.Figure([go.Bar(x=[r['segment'] for r in g],y=[r['orders'] for r in g],name='Orders'),go.Scatter(x=[r['segment'] for r in g],y=[r['contribution_per_order'] for r in g],name='INR / order',yaxis='y2')]).update_layout(yaxis2=dict(overlaying='y',side='right',title='INR / order')),title)
elif page=='Profitability Lab':
 scenario=st.radio('Contribution accounting scenario',['A','B'],horizontal=True,key='profit_scenario',help='A: literal cost-sheet interpretation. B: refund-adjusted goods contribution.')
 suffix=scenario.lower();k=kpis(rows,scenario,[])
 g=grouped(rows,'city',scenario)
 chart(go.Figure(go.Bar(x=[r['segment'] for r in g],y=[r['contribution'] for r in g],marker_color=['#fb7185' if r['contribution']<0 else '#62d8c4' for r in g])),'Selected contribution by city (INR)')
 st.dataframe([{'City':r['segment'],'Delivered orders':f"{int(r['orders']):,}",'Total contribution':money(r['contribution']),'Contribution / order':money(r['contribution_per_order'])} for r in g],hide_index=True,width='stretch')
 wf=k['waterfall'];chart(go.Figure(go.Waterfall(x=[r['component'] for r in wf],y=[r['INR'] for r in wf],measure=['relative']*5+['total'])),'Revenue-to-contribution bridge (INR)')
 left,right=st.columns(2)
 left.metric('Variable contribution',money(sum(float(r['variable_'+suffix]) for r in rows)));right.metric('Allocated fixed expense',money(k['fixed_cost']))
 st.warning('Fixed costs are reporting allocations under arm or hour filters. Closing an hour does not automatically save its allocation. Empty store-night costs remain in the full ledger.')
 st.subheader('Break-even scenarios: full 56-night horizon')
 st.dataframe([r for r in load('break_even.csv') if r['city'] in selected],hide_index=True)
 st.caption('Frozen full-window night scenario; week, band and arm controls do not apply. Holds variable contribution/order and fixed costs constant; no guaranteed demand response. Nonpositive variable contribution has no finite volume break-even.')
 dist=[r for r in load('distribution_'+suffix+'.csv') if r['city'] in selected]
 chart(go.Figure(go.Bar(x=[float(r['bin_lower']) for r in dist],y=[int(r['store_nights']) for r in dist])),'Store-night contribution distribution: full window, selected cities')
 st.dataframe([r for r in load('store_summary.csv') if r['city'] in selected],hide_index=True)
elif page=='Operational Diagnostics':
 scenario='A';suffix='a'
 st.caption('Operational contribution measures use Scenario A. Scenario B is available in Profitability Lab; delivery and refund rates are unchanged by accounting scenario.')
 hr=filtered(hours,selected,band,weeks,group);g=grouped(hr,'hour_ist',scenario);g.sort(key=lambda r:int(r['segment']))
 for metric,title in [('orders','Hourly demand'),('contribution_per_order','Hourly allocated contribution / order'),('on_time_rate','Hourly on-time delivery')]:chart(go.Figure(go.Bar(x=[r['segment'] for r in g],y=[r[metric] for r in g])),title)
 st.caption('Hourly expense is allocated from each store-night and is not independently avoidable.')
 for grain in ['city','hour_band']:
  st.dataframe([{'Segment':r['segment'],'Orders':f"{int(r['orders']):,}",'On-time delivery':f"{r['on_time_rate']:.2%}",'Refund rate':f"{r['refund_rate']:.2%}"} for r in grouped(rows,grain,scenario)],hide_index=True,width='stretch')
 st.subheader('Privacy-safe city/date diagnostic')
 st.caption('Full-window night totals by selected cities; arm/week/band filters do not apply. These are city-date aggregates, not individual stores. Cells require at least five orders.')
 st.dataframe([r for r in load('store_nights.csv') if r['city'] in selected],hide_index=True)
elif page=='Experiment Lab':
 scenario='A';suffix='a'
 st.info('Experiment controls are separate: operational city/week/band/arm filters are ignored. Both assigned arms are always retained. Scenario A/B affects global contribution outcomes only.')
 scope=st.selectbox('Experiment population',['Global ITT']+cities,key='exp_scope')
 core=load('exp_core_metrics.csv');by={r['metric']:r for r in core}
 if scope=='Global ITT':
  pop=load('exp_population.csv')
  c1,c2,c3=st.columns(3)
  c1.metric('Assigned users','42,000');c2.metric('Control','20,902');c3.metric('Free delivery','21,098')
  st.caption('42,000 originally assigned users, including zero-order users; 20,902 control and 21,098 treatment.')
  wanted=['night_conversion','night_frequency','variable_contribution_a','variable_contribution_b','night_aov','gmv','day_orders','overall_orders']
  st.dataframe(readable_evidence([dict(by[x]) for x in wanted]),hide_index=True,width='stretch')
  with st.expander('Full statistical results, including Holm correction'):
   st.dataframe([by[x] for x in wanted],hide_index=True)
  st.caption('Raw p-values and Holm-adjusted primary outcomes are retained. Scenario B is a sensitivity. AOV/active metrics depend on realized ordering; nonsignificance is not proof of no effect.')
  choice=st.selectbox('Effect with 95% interval',wanted);r=by[choice]
  chart(go.Figure(go.Scatter(x=[float(r['difference'])],y=[choice],mode='markers',error_x=dict(type='data',array=[float(r['ci_high'])-float(r['difference'])],arrayminus=[float(r['difference'])-float(r['ci_low'])]))),'Treatment minus control')
  st.subheader('Randomisation diagnostics');st.dataframe(load('exp_randomization_balance.csv'),hide_index=True);st.caption('Balance diagnostics support comparability but cannot prove assignment integrity.')
 else:
  st.caption('City subgroup ITT: full horizon, both arms. Only validated scenario A subgroup economics is available; scenario B subgroup inference is unavailable.')
  st.dataframe([r for r in load('exp_city_effects.csv') if r['level']==scope],hide_index=True)
 st.subheader('Weekly attenuation: global ITT')
 week=st.selectbox('Weekly estimate',['All weeks']+list(range(1,9)),key='exp_week')
 weekly=[r for r in load('exp_weekly_novelty.csv') if r['metric']=='night_orders' and (week=='All weeks' or int(r['week'])==week)]
 fig=go.Figure()
 for arm in ['control','treatment']:fig.add_scatter(x=[int(r['week']) for r in weekly],y=[float(r[arm]) for r in weekly],name=arm,mode='lines+markers')
 chart(fig,'Night orders per assigned user: global weekly estimates');st.dataframe(weekly,hide_index=True)
 st.dataframe([r for r in load('exp_novelty_tests.csv') if r['metric']=='night_orders'],hide_index=True)
 st.caption('Within-user time contrasts account for repeated weeks. Attenuation does not establish a psychological novelty mechanism. Weekly intervals are pointwise; multiweek intervals are not averaged.')
 st.subheader('City heterogeneity tests');st.dataframe(load('exp_heterogeneity_tests.csv'),hide_index=True);st.caption('Subgroup differences do not establish heterogeneity; city frequency interaction p=0.321 and variable contribution p=0.604.')
 econ={r['metric']:float(r['incremental_total'])/float(r['users']) for r in load('exp_incremental_economics.csv') if r['population'].startswith('observed') and int(r['incremental_fixed_cost_assumption'])==0}
 comp=['Goods contribution','Delivery fee','Rider expense','Packaging expense']
 st.subheader('Incremental variable contribution: both accounting scenarios')
 for scenario_name in ['A','B']:
  scenario_suffix=scenario_name.lower()
  variable=float(by['variable_contribution_'+scenario_suffix]['difference'])
  goods=econ['goods_contribution_a'] if scenario_suffix=='a' else variable-econ['delivery_fee']+econ['rider_cost']+econ['packaging_cost']
  ys=[goods,econ['delivery_fee'],-econ['rider_cost'],-econ['packaging_cost']]
  chart(go.Figure(go.Waterfall(x=comp+[f'Variable effect {scenario_name}'],y=ys+[variable],measure=['relative']*4+['total'])),f'Incremental economics: INR per assigned user, Scenario {scenario_name}')
 st.dataframe([r for r in load('exp_incremental_economics.csv') if r['metric'] in ('variable_contribution_a','variable_contribution_b') and r['population'].startswith('observed')],hide_index=True)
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
 st.caption('Ask a business question. Answers use the project’s verified results, with sources and scope attached.')
 if 'ask_history' not in st.session_state:st.session_state.ask_history=[]
 if st.button('Clear conversation',key='clear_ask'):st.session_state.ask_history=[]
 suggestions=['Is free night delivery profitable?','Which city loses the most money per night order?','How many night customers also ordered during the day?','What is the four-week forecast for Mumbai?','What was the night on-time rate?']
 st.caption('Start with a question')
 suggested=None
 for index,(col,prompt) in enumerate(zip(st.columns(2)+st.columns(2)+st.columns(1),suggestions)):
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
   evidence=readable_evidence(response.get('data',[])) if response['status']=='answer' else []
   if evidence:
    st.markdown('**Validated results**')
    st.dataframe(evidence,hide_index=True,width='stretch')
   if response['status']=='answer' and response.get('explanation'):
    st.caption('Why it matters: '+response['explanation'])
   with st.expander('Scope, source and methodology'):
    st.markdown(f"**Scope:** {response['scope']}  \n**Source:** {response['source']}"+(f"  \n**Accounting scenario:** {response['scenario']}" if response.get('scenario') else ''))
    if response.get('limitations'):st.caption(response['limitations'])
 question=st.chat_input('Ask about orders, margin, experiment, daytime behavior or forecast')
 if suggested or question:
  prompt=suggested or question
  previous=st.session_state.ask_history[-1] if st.session_state.ask_history else None
  context=dict(previous['response'],question=previous['question']) if previous else None
  with st.spinner('Understanding your question and checking the validated data…'):
   response=answer_question(prompt,context)
  st.session_state.ask_history.append(dict(question=prompt,response=response))
  st.rerun()
