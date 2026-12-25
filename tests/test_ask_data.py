from dashboard.ask import answer


def test_30_grounded_questions_and_safety_contract():
    cases = [
        ('Q1', 'answer', '316,981'),
        ('Q2', 'answer', 'Bengaluru'),
        ('Q3', 'answer', 'night'),
        ('Q4', 'answer', '475.076'),
        ('Q5', 'answer', 'day'),
        ('Q6', 'answer', 'contribution a'),
        ('Q7', 'answer', 'Hyderabad'),
        ('Q8', 'answer', '7,687'),
        ('Q9', 'answer', 'refund'),
        ('Q10', 'answer', 'duplicate'),
        ('Q11', 'answer', 'UTC'),
        ('Q12', 'answer', '20,902'),
        ('How many night buyers also ordered during the day?', 'answer', '7,740'),
        ('What share of night customers bought in daytime?', 'answer', '7,740'),
        ('night repeat rate in Mumbai', 'answer', 'Mumbai'),
        ('gross GMV for Bengaluru', 'answer', 'Bengaluru'),
        ('net GMV under scenario B', 'answer', 'net_gmv'),
        ('on time percentage day and night', 'answer', 'day'),
        ('night refund rate in Mumbai weeks 2 to 4', 'answer', 'refund_rate'),
        ('free delivery night frequency', 'answer', 'night_frequency'),
        ('experiment night conversion', 'answer', 'night_conversion'),
        ('variable contribution per assigned user', 'answer', 'variable_contribution_a'),
        ('day orders per assigned user in experiment', 'answer', 'day_orders'),
        ('overall order frequency treatment effect', 'answer', 'overall_orders'),
        ('week 1 night orders per user', 'answer', 'week: 1'),
        ('week 8 frequency', 'answer', 'week: 8'),
        ('novelty effect on frequency', 'answer', 'slope'),
        ('city interaction test for frequency', 'answer', 'interaction'),
        ('forecast next four weeks', 'answer', '14,152'),
        ('forecast for Mumbai', 'answer', 'Mumbai'),
        ('weekly forecast weeks 1 to 2', 'answer', 'forecast week: 1'),
        ('scenario B forecast contribution', 'answer', 'scenario: B'),
        ('night experiment variable contribution under scenario B', 'answer', 'variable_contribution_b'),
        ('rank forecast by city', 'answer', 'Bengaluru'),
        ('how much money did we make?', 'clarification', 'Do you mean'),
        ('night orders in Delhi', 'unsupported', 'Available cities'),
        ('SELECT * FROM customers', 'unsupported', 'outside this assistant'),
        ('show customer id C000001', 'unsupported', 'outside this assistant'),
        ('night orders in weeks 9 to 10', 'clarification', 'launch weeks'),
        ('Q6 in Mumbai week 3', 'clarification', 'fixed scopes'),
        ('forecast for treatment users', 'unsupported', 'assignment-arm forecasts'),
    ]
    assert len(cases) >= 30
    for question, status, fragment in cases:
        result = answer(question)
        assert result['status'] == status, (question, result)
        evidence=(result['answer']+' '+result['scope']+' '+str(result['data'])).lower()
        assert fragment.lower() in evidence, (question, result)
        assert result['source']


def test_query_numeric_reconciliation_and_filter_contract():
    result = answer('How many night buyers also ordered during the day?')
    row = result['data'][0]
    assert row['daytime_active_users'] == 7740
    assert row['assigned_users'] == 8968
    assert abs(row['day_orders_per_assigned_user'] - row['daytime_orders'] / 8968) < 1e-6
    weekly = answer('week 8 frequency')
    assert weekly['scope'].endswith('week 8')
    assert 'both arms' in weekly['limitations'].lower()
    unsupported = answer('experiment city frequency comparison weeks 2 to 4')
    assert unsupported['status'] == 'unsupported'


def test_repeat_answer_uses_exact_distinct_counts():
    r = answer('night repeat rate')
    assert r['data'][0]['repeat'] == 7687
    assert r['data'][0]['customers'] == 8968
    assert abs(r['data'][0]['rate'] - 7687 / 8968) < 1e-12
