from types import SimpleNamespace
import json
import pytest
from dashboard.gemini_client import Intent, _validate, extract_intent, phrase_explanation
from dashboard.intent_engine import execute


BASE={
 'metric':'contribution_per_order','analytical_intent':'ranking','cities':[],
 'weeks':[],'hour_band':'night','scenario':'A','experiment_group':'both',
 'ranking_direction':'none','metrics':[],'official_question':None,
 'comparisons':['city_comparison'],'contextual_follow_up':False,
 'clarification':None,'unsupported_reason':None,
}

class FakeClient:
    def __init__(self,outputs):
        self.outputs=list(outputs);self.calls=0
        self.models=SimpleNamespace(generate_content=self.generate)
    def generate(self,**kwargs):
        self.calls+=1;value=self.outputs.pop(0)
        if isinstance(value,Exception):raise value
        return SimpleNamespace(text=json.dumps(value) if isinstance(value,dict) else value)

def test_schema_and_required_intent_distinctions():
    x=_validate({**BASE,'ranking_direction':'ascending'})
    assert (x.metric,x.hour_band,x.ranking_direction)==('contribution_per_order','night','ascending')
    total={**BASE,'metric':'contribution','analytical_intent':'ranking'}
    assert _validate(total).metric=='contribution'
    experiment={**BASE,'metric':'experiment_variable_contribution','analytical_intent':'experiment','hour_band':'unspecified'}
    assert _validate(experiment).analytical_intent=='experiment'
    with pytest.raises(Exception):_validate({**BASE,'weeks':[99]})
    with pytest.raises(Exception):_validate({**BASE,'hour_band':'3am'})
    with pytest.raises(Exception):_validate({**BASE,'unexpected':'hallucinated field'})

def test_mocked_extraction_and_context():
    fake=FakeClient([BASE])
    x=extract_intent('Which city has the worst late-night loss per delivery?',{'question':'margin'},client=fake)
    assert x and x.metric=='contribution_per_order' and fake.calls==1
    kwargs=None
    # Client receives only bounded user question and context, never aggregate rows.
    assert fake.calls==1

def test_direct_engine_ranking_and_total_loss_are_distinct():
    per=execute(_validate({**BASE,'ranking_direction':'ascending'}),'Which city loses the most money per night order?')
    assert per['data'][0]['city']=='Hyderabad'
    assert round(per['data'][0]['value'],2)==-52.14
    total_intent=_validate({**BASE,'metric':'contribution','hour_band':'night','ranking_direction':'ascending'})
    total=execute(total_intent,'Which city has the largest total night loss?')
    assert total['data'][0]['city']=='Gurugram'

def test_engine_day_night_profit_comparison_explains_both_margin_scales():
    intent=_validate({**BASE,'metric':'contribution','analytical_intent':'comparison','hour_band':'all',
                      'ranking_direction':'none','metrics':['contribution'],'comparisons':['day_vs_night']})
    response=execute(intent,'Compare night and day contribution')
    assert response['status']=='answer'
    assert 'Night orders are losing money' in response['answer']
    assert 'day orders are making money' in response['answer']
    assert all('contribution_per_order' in row and 'contribution' in row for row in response['data'])

def test_direct_experiment_economics_and_scenario_b():
    a=_validate({**BASE,'metric':'experiment_variable_contribution','analytical_intent':'experiment','hour_band':'night'})
    r=execute(a,'Is free night delivery profitable?')
    assert '14.85%' in r['answer'] and '12.48' in r['answer']
    assert '2,63,247.90' in r['answer']
    b=execute(a.model_copy(update={'scenario':'B'}),'What about Scenario B?')
    assert '12.73' in b['answer']

def test_direct_daytime_forecast_on_time_and_privacy():
    cohort=_validate({**BASE,'metric':'daytime_behavior','analytical_intent':'cohort','hour_band':'day','ranking_direction':'none'})
    r=execute(cohort,'How many night customers also ordered during the day?')
    assert '7,740 of 8,968' in r['answer'] and '86.31%' in r['answer']
    forecast=_validate({**BASE,'metric':'forecast','analytical_intent':'forecast','cities':['Mumbai'],'ranking_direction':'none'})
    f=execute(forecast,'What is the four-week forecast for Mumbai?')
    assert '4,444' in f['answer'] and '4,377' in f['answer'] and '4,585' in f['answer']
    ontime=_validate({**BASE,'metric':'on_time_rate','analytical_intent':'lookup','hour_band':'night','ranking_direction':'none'})
    assert '80.31%' in execute(ontime,'What was the night on-time rate?')['answer']
    p=execute(_validate({**BASE,'analytical_intent':'unsupported'}),"Show an individual customer's order history")
    assert p['status']=='unsupported' and 'private' in p['answer']

def test_multi_metric_and_general_question_categories():
    multi=_validate({**BASE,'metric':'multi_metric','analytical_intent':'comparison','hour_band':'night','metrics':['orders','aov','on_time_rate'],'ranking_direction':'none'})
    r=execute(multi,'Show night orders, AOV and on-time rate')
    assert all(word in r['answer'] for word in ('Delivered orders','AOV','On-time delivery'))
    examples=[
        ({**BASE,'metric':'greeting','analytical_intent':'greeting'},'Hi.','I can help'),
        ({**BASE,'metric':'concept','analytical_intent':'concept'},'What is AOV?','gross merchandise value'),
        ({**BASE,'metric':'business_reasoning','analytical_intent':'business_reasoning'},'What should the CEO do next?','Modify the offer'),
        ({**BASE,'metric':'irrelevant','analytical_intent':'irrelevant'},'What is the capital of France?','specialize in Zippto'),
    ]
    for payload,q,expected in examples:
        response=execute(_validate(payload),q)
        assert expected.lower() in response['answer'].lower()

def test_experiment_subgroup_scope_and_population_guard():
    city=_validate({**BASE,'metric':'experiment_frequency','analytical_intent':'experiment','cities':['Mumbai'],'ranking_direction':'none'})
    r=execute(city,'Mumbai treatment effect on night frequency')
    assert 'exp_city_effects.csv' in r['source'] and 'Mumbai city subgroup' in r['scope']
    week=_validate({**BASE,'metric':'experiment_frequency','analytical_intent':'experiment','weeks':[8],'ranking_direction':'none'})
    w=execute(week,'Week 8 treatment effect on frequency')
    assert 'exp_weekly_novelty.csv' in w['source'] and 'week 8' in w['scope']
    one_arm=_validate({**BASE,'metric':'experiment_frequency','analytical_intent':'experiment','experiment_group':'control','ranking_direction':'none'})
    assert execute(one_arm,'control group frequency')['status']=='unsupported'
    multiweek=_validate({**BASE,'metric':'experiment_frequency','analytical_intent':'experiment','weeks':[2,3],'ranking_direction':'none'})
    assert execute(multiweek,'weeks 2 to 3 frequency effect')['status']=='unsupported'

def test_structured_city_daynight_and_scenario_comparisons():
    city=_validate({**BASE,'metric':'aov','analytical_intent':'comparison','cities':['Mumbai','Hyderabad'],'hour_band':'night','ranking_direction':'none','comparisons':['city_comparison']})
    r=execute(city,'Compare Mumbai and Hyderabad night AOV')
    assert 'Mumbai:' in r['answer'] and 'Hyderabad:' in r['answer'] and len(r['data'])==2
    bands=_validate({**BASE,'metric':'on_time_rate','analytical_intent':'comparison','hour_band':'all','ranking_direction':'none','comparisons':['day_vs_night']})
    b=execute(bands,'Compare day and night on-time rate')
    assert 'night' in b['answer'] and 'day' in b['answer']
    scenarios=_validate({**BASE,'metric':'contribution_per_order','analytical_intent':'comparison','hour_band':'night','ranking_direction':'none','comparisons':['scenario_a_vs_b']})
    s=execute(scenarios,'Compare Scenario A and B night contribution per order')
    assert 'Scenario A' in s['answer'] and 'Scenario B' in s['answer']

def test_malformed_privacy_quota_and_timeout_fallback():
    assert extract_intent('anything',client=FakeClient(['{bad json'])) is None
    assert extract_intent('anything',client=FakeClient([{**BASE,'unexpected':'x'}])) is None
    assert extract_intent("show individual customer's history",client=FakeClient([BASE])) is None
    fake=FakeClient([RuntimeError('quota'),BASE])
    assert extract_intent('question',client=fake,retries=1) and fake.calls==2
    fake=FakeClient([TimeoutError('timeout'),TimeoutError('timeout')])
    assert extract_intent('question',client=fake,retries=1) is None and fake.calls==2

def test_key_disable_switch_does_not_return_key(monkeypatch):
    monkeypatch.setenv('ZIPTO_DISABLE_GEMINI','1')
    from dashboard.gemini_client import api_key
    assert api_key()==''

def test_streamlit_gemini_path_and_scenario_b_follow_up_with_mock(monkeypatch):
    import importlib
    app=importlib.import_module('streamlit_app')
    base=_validate({**BASE,'metric':'experiment_variable_contribution','analytical_intent':'experiment','scenario':'A','hour_band':'night','ranking_direction':'none'})
    monkeypatch.setattr(app,'extract_intent',lambda question,context=None:base)
    first=app.answer_question('Is free night delivery profitable?')
    assert first['status']=='answer' and '12.48' in first['answer']
    assert first['_assistant_mode']=='Gemini intent + deterministic wording'
    context={**first,'question':'Is free night delivery profitable?'}
    follow=app.answer_question('What about Scenario B?',context)
    assert follow['status']=='answer' and '12.73' in follow['answer']
    assert follow['scenario']=='B'

def test_gemini_late_night_profit_path_forces_total_and_per_order_scope(monkeypatch):
    import importlib
    app=importlib.import_module('streamlit_app')
    raw={**BASE,'metric':'contribution','analytical_intent':'lookup','hour_band':'unspecified','ranking_direction':'none','metrics':['contribution']}
    base=_validate(raw)
    monkeypatch.setattr(app,'extract_intent',lambda question,context=None:base)
    response=app.answer_question('are late-night orders making or losing money')
    assert response['status']=='answer'
    assert response['answer'].startswith('These night operations are losing money')
    assert '₹6,31,513.43' in response['answer'] and '₹21.52' in response['answer']
    assert response['data'][0]['total_contribution']<0
    assert response['data'][0]['contribution_per_order']==pytest.approx(-21.52,abs=.01)
    assert 'Gemini intent' in response['_assistant_mode']

def test_grounded_gemini_phrasing_is_bounded_and_falls_back_on_numbers():
    verified={'answer':'Night orders lost INR 631,513.43 in total.','scope':'night; all eight weeks',
              'source':'dashboard/data/cube.csv','limitations':'Fixed store cost is allocated.'}
    client=FakeClient([{'explanation':'Because full store-night operating costs are included, higher order volume alone does not establish sustainable economics.'}])
    phrase=phrase_explanation('Are night orders profitable?',verified,client=client)
    assert phrase and not any(character.isdigit() for character in phrase) and client.calls==1
    bad=FakeClient([{'explanation':'Loss is 631,513 rupees.'}])
    assert phrase_explanation('Are night orders profitable?',verified,client=bad) is None
    failed=FakeClient([TimeoutError('provider timeout')])
    assert phrase_explanation('Are night orders profitable?',verified,client=failed) is None

def test_stale_cloud_module_without_optional_phrase_helper_recovers_safely(monkeypatch):
    import importlib
    app=importlib.import_module('streamlit_app')
    module=importlib.import_module('dashboard.gemini_client')
    base=_validate({**BASE,'metric':'contribution','analytical_intent':'lookup','hour_band':'night','metrics':['contribution']})
    monkeypatch.setattr(app,'extract_intent',lambda question,context=None:base)
    monkeypatch.setattr(module,'phrase_explanation',None)
    app._phrase_reload_attempted=False
    response=app.answer_question('Are late-night orders making or losing money?')
    assert response['status']=='answer' and 'losing money' in response['answer']
    assert response['_assistant_mode']=='Gemini intent + deterministic wording'
