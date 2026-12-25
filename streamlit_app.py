"""Public aggregate-only Night Operations Command Center."""
import streamlit as st
import plotly.graph_objects as go
from dashboard.logic import load,filtered,kpis,exact_repeat,grouped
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
except (OSError,ValueError) as e:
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
page=st.radio('Section',['Executive Overview','Profitability Lab','Experiment Lab','Operational Diagnostics'],horizontal=True)
rows=filtered(cube,selected,band,weeks,group);k=kpis(rows,scenario,[]);suffix=scenario.lower()
st.caption(f"Operational scope: {', '.join(selected) or 'no cities'} | weeks {', '.join(map(str,weeks)) or 'none'} | {band} | {group} | scenario {scenario}")
if page!='Experiment Lab' and not rows:st.info('No observations match these selections. Select a city and week.');st.stop()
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
else:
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
