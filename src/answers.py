"""Execute twelve SQL files and independently check using streamed Python Decimal.

The verifier does not query the financial ledger to calculate expected margins.
It rebuilds totals from canonical order amounts and the source cost dimensions.
"""
import csv
import json
import re
import sqlite3
import hashlib
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from decimal import Decimal as D
import pyarrow.parquet as pq
from .config import ROOT, SOURCE_DIR, DATA_DIR, AUDIT_DIR, TEMP_DIR
from .finance import connect, load_financial_views

OUT=ROOT/'outputs'/'answers'
ZERO=D(0)


def records(name):
    for batch in pq.ParquetFile(DATA_DIR/'processed'/f'{name}.parquet').iter_batches(batch_size=4096):
        yield from batch.to_pylist()


def independent_raw_counts():
    # Disk-backed uniqueness keeps the raw cross-check within the laptop budget.
    path=TEMP_DIR/'independent_duplicates.sqlite'
    if path.exists(): path.unlink()
    db=sqlite3.connect(path); db.execute('CREATE TABLE events(signature BLOB PRIMARY KEY)')
    aliases={'bangalore':'Bengaluru','blr':'Bengaluru','bengaluru':'Bengaluru','mumbai':'Mumbai','bombay':'Mumbai','gurgaon':'Gurugram','gurugram':'Gurugram','hyd':'Hyderabad','hyderabad':'Hyderabad'}
    raw=utc=0
    with (SOURCE_DIR/'orders.csv').open(newline='',encoding='utf-8') as f:
        for r in csv.DictReader(f):
            raw+=1
            is_utc=r['created_at'].endswith('Z'); utc+=is_utc
            ts=datetime.fromisoformat(r['created_at'].replace('Z','+00:00'))
            if is_utc: ts=(ts+timedelta(hours=5,minutes=30)).replace(tzinfo=None)
            signature=[r[k] for k in ['order_id','status','customer_id','store_id','rider_id']]
            signature += [aliases[r['city'].strip().lower()],ts.isoformat()]
            signature += [str(D(r[k]).normalize()) if r[k] else None for k in ['gmv','discount','delivery_fee']]
            signature += [r['promo_code'] or None]
            signature += [str(D(r[k]).normalize()) if r[k] else None for k in ['promised_minutes','delivered_minutes']]
            signature += [r['is_test'].strip().lower() in ('true','1','yes')]
            digest=hashlib.sha256(json.dumps(signature).encode()).digest()
            db.execute('INSERT OR IGNORE INTO events VALUES (?)',(digest,))
    unique=db.execute('SELECT count(*) FROM events').fetchone()[0]; db.close()
    return raw-unique,utc


def independent():
    cost=json.loads((SOURCE_DIR/'cost_sheet.json').read_text(),parse_float=D)
    rate=D(str(cost['gross_margin_on_goods'])); pack=D(str(cost['packaging_cost_per_order'])); fixed=D(str(cost['night_store_cost_per_store_per_night_inr']))
    with (SOURCE_DIR/'cost_rider_by_hour.csv').open() as f: riders={int(r['hour']):D(r['rider_cost_per_order']) for r in csv.DictReader(f)}
    assignments={r['customer_id']:r['experiment_group'] for r in records('experiment_assignment')}
    population=Counter(assignments.values()); arm_orders=Counter(); repeat=Counter()
    def bucket(): return defaultdict(lambda:ZERO)
    bands=defaultdict(bucket); cities=defaultdict(bucket); store_counts=Counter(); n_all=0
    for r in records('cleaned_delivered_orders'):
        n_all+=1
        if r['created_at_ist']<datetime(2026,9,28): continue
        b='night' if r['created_at_ist'].hour<4 else 'day'
        g,refund,discount,fee=[D(str(r[k])).quantize(D('.01')) for k in ['gmv','refunded_gmv','discount','delivery_fee']]
        v_a=rate*(g-discount)+fee-riders[r['created_at_ist'].hour]-pack
        v_b=v_a-rate*refund
        amounts={'orders':D(1),'gmv':g,'refunds':refund,'net':g-refund,'on_time':D(int(r['delivered_minutes']<=r['promised_minutes'])),'a':v_a,'b':v_b}
        for dest in [bands[b],cities[(r['city'],b)]]:
            for k,v in amounts.items(): dest[k]+=v
        if b=='night':
            repeat[r['customer_id']]+=1; arm_orders[assignments[r['customer_id']]]+=1
            store_counts[(r['store_id'],r['order_date_ist'])]+=1
    calendar={}; end=datetime(2026,8,3)+timedelta(weeks=16)-timedelta(days=1)
    stores=[r for r in records('stores') if str(r['night_enabled']).lower()=='true']
    for s in stores:
        date=datetime(2026,9,28)
        while date<=end:
            calendar[(s['store_id'],date.date())]=fixed
            for scenario in ['a','b']:
                bands['night'][scenario]-=fixed; cities[(s['city'],'night')][scenario]-=fixed
            date+=timedelta(days=1)
    expected={1:[{'delivered_orders':n_all}],2:[],3:[],4:[],5:[],6:[],7:[],8:[],9:[],10:[],11:[],12:[]}
    ranked=sorted([(c,sum(v['net'] for (city,b),v in cities.items() if city==c)) for c in {x[0] for x in cities}],key=lambda x:-x[1])
    expected[2]=[{'city_rank':i,'city':c,'net_gmv_inr':v} for i,(c,v) in enumerate(ranked,1)]
    n=sum(v['orders'] for v in bands.values())
    expected[3]=[{'night_orders':bands['night']['orders'],'all_orders':n,'night_share_pct':100*bands['night']['orders']/n}]
    for b,v in sorted(bands.items()):
        expected[4].append({'hour_band':b,'aov_inr':v['gmv']/v['orders']})
        expected[5].append({'hour_band':b,'on_time_orders':v['on_time'],'eligible_orders':v['orders'],'on_time_pct':100*v['on_time']/v['orders']})
        expected[6].append({'hour_band':b,'orders':v['orders'],'contribution_a_inr':v['a'],'contribution_b_inr':v['b'],'margin_per_order_a_inr':v['a']/v['orders'],'margin_per_order_b_inr':v['b']/v['orders']})
        expected[9].append({'hour_band':b,'refunds_inr':v['refunds'],'gmv_inr':v['gmv'],'refund_rate_pct':100*v['refunds']/v['gmv']})
    ranking={scenario:sorted([c for c,b in cities if b=='night'],key=lambda c:cities[c,'night'][scenario]/cities[c,'night']['orders']) for scenario in ['a','b']}
    for c in ranking['a']:
        v=cities[c,'night']; expected[7].append({'city':c,'margin_per_order_a_inr':v['a']/v['orders'],'margin_per_order_b_inr':v['b']/v['orders'],'worst_rank_a':ranking['a'].index(c)+1,'worst_rank_b':ranking['b'].index(c)+1})
    repeated=sum(v>=2 for v in repeat.values())
    expected[8]=[{'repeat_customers':repeated,'night_customers':len(repeat),'repeat_pct':D(100)*repeated/len(repeat)}]
    duplicates,utc=independent_raw_counts()
    expected[10]=[{'duplicate_order_rows_removed':duplicates}];expected[11]=[{'raw_utc_timestamp_rows':utc}]
    rates={g:D(arm_orders[g])/n for g,n in population.items()}; lift=100*(rates['free_delivery']/rates['control']-1)
    for g,n in sorted(population.items()):
        expected[12].append({'experiment_group':g,'assigned_users':n,'night_orders':arm_orders[g],'orders_per_assigned_user':rates[g],'lift_pct':lift})
    return expected,calendar,store_counts,cities


def run():
    OUT.mkdir(parents=True,exist_ok=True)
    expected,calendar,store_counts,cities=independent(); checks=[]; answers={}
    def check(name,actual,target,tolerance=D('0.000001')):
        numeric=not isinstance(actual,bool) and not isinstance(target,bool) and isinstance(actual,(int,float,D)) and isinstance(target,(int,float,D))
        diff=abs(D(str(actual))-D(str(target))) if numeric else None
        passed=diff<=tolerance if numeric else actual==target
        checks.append({'check':name,'status':'PASS' if passed else 'FAIL','actual':str(actual),'independent_expected':str(target),'absolute_difference':str(diff) if numeric else '', 'tolerance':str(tolerance) if numeric else 'exact'})
    with connect() as con:
        load_financial_views(con)
        for q in range(1,13):
            query=(ROOT/'sql'/f'q{q:02d}.sql').read_text(); cur=con.execute(query)
            rows=[dict(zip([c[0] for c in cur.description],r)) for r in cur.fetchall()]; answers[q]=rows
            check(f'Q{q:02d}_row_count',len(rows),len(expected[q]),D(0))
            for i,(a,e) in enumerate(zip(rows,expected[q])):
                for key in e: check(f'Q{q:02d}_row{i}_{key}',a[key],e[key],D(0) if isinstance(e[key],int) else D('0.000001'))
            with (OUT/f'q{q:02d}.csv').open('w',newline='',encoding='utf-8') as f:
                w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
        actual_calendar={(s,d):cost for s,d,cost in con.execute('SELECT store_id,night_date,fixed_cost FROM store_nights').fetchall()}
        check('calendar_exact_keys_and_charges',actual_calendar==calendar,True)
        check('calendar_cardinality',con.execute('SELECT count(*) FROM store_nights').fetchone()[0],len(calendar),D(0))
        check('zero_order_store_nights',con.execute('SELECT count(*) FROM store_nights WHERE order_count=0').fetchone()[0],sum(store_counts[k]==0 for k in calendar),D(0))
        check('full_fixed_cost',con.execute('SELECT sum(fixed_cost) FROM financial_ledger').fetchone()[0],sum(calendar.values()),D(0))
        wrong=con.execute('SELECT count(*) FROM (SELECT s.store_id,s.night_date,s.fixed_cost,sum(l.fixed_cost) allocated FROM store_nights s LEFT JOIN financial_ledger l ON s.store_id=l.store_id AND s.night_date=l.order_date_ist AND l.hour_band=\'night\' GROUP BY 1,2,3 HAVING allocated IS NULL OR allocated<>s.fixed_cost)').fetchone()[0]
        check('each_store_night_allocated_once',wrong,0,D(0))
        for city,band,a,b,n in con.execute('SELECT city,hour_band,sum(contribution_a),sum(contribution_b),sum(order_count) FROM financial_ledger GROUP BY 1,2').fetchall():
            for label,value in [('a',a),('b',b),('orders',n)]:check(f'city_{city}_{band}_{label}',value,cities[city,band][label])
        for field in ['net_gmv-(gmv-refunds)','contribution_a-(goods_contribution_a+delivery_fee-rider_cost-packaging_cost-fixed_cost)','contribution_b-(goods_contribution_b+delivery_fee-rider_cost-packaging_cost-fixed_cost)']:
            check('ledger_identity_'+field,con.execute(f'SELECT max(abs({field})) FROM financial_ledger').fetchone()[0],ZERO,D(0))
        check('valid_delivery_times_for_Q5',con.execute('SELECT count(*) FROM orders WHERE since_launch AND (on_time IS NULL OR promised_minutes IS NULL OR delivered_minutes IS NULL)').fetchone()[0],0,D(0))
        check('assigned_population',sum(r['assigned_users'] for r in answers[12]),42000,D(0))
        check('post_launch_partition',sum(r['orders'] for r in answers[6]),answers[3][0]['all_orders'],D(0))
    expected_a=sum(r['contribution_a_inr'] for r in expected[6])
    expected_b=sum(r['contribution_b_inr'] for r in expected[6])
    for grain in ['band','city','hour','week','experiment','store_night']:
        with (ROOT/'outputs/finance'/f'waterfall_{grain}.csv').open() as f:
            totals=list(csv.DictReader(f))
        for field,target in [('contribution_a',expected_a),('contribution_b',expected_b)]:
            if grain=='store_night': target=next(r[field+'_inr'] for r in expected[6] if r['hour_band']=='night')
            check(f'waterfall_{grain}_{field}',sum(D(r[field]) for r in totals),target)
        check(f'waterfall_{grain}_fixed_cost',sum(D(r['fixed_cost']) for r in totals),sum(calendar.values()),D(0))
    with (ROOT/'outputs/validation/financial_checks.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=checks[0].keys());w.writeheader();w.writerows(checks)
    summary={'passed':sum(c['status']=='PASS' for c in checks),'failed':sum(c['status']=='FAIL' for c in checks),'financial_tolerance_inr':'0.000001','method':'Python streaming Decimal, independent source CSV deduplication using disk-backed SQLite, independently enumerated calendar'}
    (ROOT/'outputs/validation/financial_validation.json').write_text(json.dumps(summary,indent=2))
    (OUT/'answers.json').write_text(json.dumps(answers,default=str,indent=2))
    if summary['failed']:raise AssertionError(summary)
    make_report(answers)
    return summary


def make_report(answers):
    official=(SOURCE_DIR/'questions.md').read_text(encoding='utf-8')
    questions={int(n):s for n,s in re.findall(r'^(\d+)\. (.*)$',official,re.M)}
    interpretations={1:'Validated delivered population across all 16 weeks.',2:'Ranks business volume after linked refunds; not revenue or profit.',3:'Night orders are a minority of post-launch deliveries.',4:'Night baskets are smaller than day baskets.',5:'Night service meets the promise more often than day service (80.31% versus 66.58%).',6:'Night delivery loses money after fixed store costs in both scenarios; day is positive.',7:'Hyderabad is worst per night order in both scenarios.',8:'Repeat is descriptive; it does not prove habit caused by night availability.',9:'Refunds are attributed to the original order and its hour band.',10:'Includes duplicate delivered, cancelled and refund event rows; excludes legitimate refund events.',11:'Counted before any cleaning or exclusion.',12:'Descriptive assigned-user lift; causal inference and statistical uncertainty await Phase 5.'}
    units={1:'orders',2:'INR',3:'percent',4:'INR/order',5:'percent',6:'INR/order and INR total',7:'INR/order',8:'percent',9:'percent and INR',10:'raw rows',11:'raw rows',12:'orders/assigned user; percent lift'}
    table=[]; lines=['# Twelve official business answers','', 'All queries use the canonical cleaned delivered orders. Amounts below retain calculation precision in CSV/JSON; interpretation A is the literal cost sheet, B deducts refunds from the goods contribution base. Both include the complete fixed-cost calendar.','']
    for q,rows in answers.items():
        assumption='A primary: literal cost sheet; B: 22%*(GMV-discount-refunds)+fees. Refund policy remains unspecified.' if q in [6,7] else 'Official time/status definitions; all assigned users retained in Q12.'
        text='; '.join(', '.join(f'{k}={v:.6f}' if isinstance(v,float) else f'{k}={v}' for k,v in r.items()) for r in rows)
        sql=(ROOT/'sql'/f'q{q:02d}.sql').read_text()
        table.append({'question_number':q,'exact_question':questions[q],'numerical_answer':text,'units':units[q],'sql_source_path':f'sql/q{q:02d}.sql','query':sql,'business_interpretation':interpretations[q],'validation_status':'PASS: independent Python cross-check','relevant_assumption':assumption})
        lines += [f'## {q}. {questions[q]}','',text,'',interpretations[q], '',f'Units: {units[q]}. Validation: PASS (independent Python). {assumption}', '',f'Query: [q{q:02d}.sql](../sql/q{q:02d}.sql)','', '```sql',sql.strip(),'```','']
    with (OUT/'answer_table.csv').open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=table[0].keys());w.writeheader();w.writerows(table)
    (ROOT/'reports/12_BUSINESS_ANSWERS.md').write_text('\n'.join(lines),encoding='utf-8')
