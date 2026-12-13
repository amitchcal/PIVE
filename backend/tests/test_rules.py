import csv
from datetime import timedelta
from decimal import Decimal
import json
from pathlib import Path
import pytest
from pydantic import ValidationError
from backend.domain import Measurement,level_for,score,now,WEIGHTS,recommendation,digest

with (Path(__file__).parents[2]/'docs/m0/docs/qa/test-cases.csv').open(encoding='utf-8-sig') as f:
    boundary_rows=[r for r in csv.DictReader(f) if r['kind'] in {'count_boundary','ratio_boundary'}]

def commercial(**kw):
    return dict(test_registered=True,qualified_visitors=200,target_accounts=20,discoveries=10,proposals=5,reconciled_through=now()+timedelta(seconds=1),**kw)

@pytest.mark.parametrize('case',boundary_rows,ids=lambda r:r['test_id'])
def test_all_original_numeric_boundaries(case):
    c=case['criterion'];i=json.loads(case['input']);b2b=i.get('type')=='b2b';v=i.get('value',i.get('ratio',i.get('qualified_cost_ratio',i.get('contribution_ratio'))))
    data={'value':str(v),'unit':'monthly_searches','verified':True}
    if c=='demand':data.update(unit='reachable_accounts' if b2b else 'monthly_searches',deduplicated=True)
    elif c=='willingness':
        data.update(unit='buyers',independent_buyers=int(v),buyer_refs=[f'b{x}' for x in range(int(v))],**commercial())
    elif c in {'pain','urgency','existing_spend','differentiation'}:
        data.update(value=str(Decimal(str(v))*10000),denominator='10000',sample_size=10000,unit='share',qualified=True,neutral_comparison=True)
    elif c=='market_size':data.update(unit='ratio',denominator='1',credible_cost_model=True,matched_annual_horizon=True)
    elif c=='reachability':data.update(unit='cost_ratio',denominator='1',sample_size=20,qualified=True,acquisition_unit='visits',attributable_costs_complete=True)
    elif c=='economics':
        data.update(value='0',unit='contribution_ratio',net_revenue='1000',contribution=str(Decimal(str(v))*1000),independent_buyers=5,buyer_refs=list('abcde'),costs_documented=True,**commercial())
    result,_=level_for(c,Measurement(**data),b2b,now())
    assert result==int(case['expected'])

@pytest.mark.parametrize('c',list(WEIGHTS))
def test_unknown_never_zero(c):
    s=score({'geography':'India','audience':'A','product_type':'digital'},[],now(),{})
    row=next(x for x in s['criteria'] if x['criterion']==c)
    assert row['level'] is None and row['earned']=='0'
    assert s['pcvi']=='0' and s['eci']=='0' and s['coverage']==0 and s['upper_bound']=='100' and s['recommendation']=='PARK'

@pytest.mark.parametrize('n,expected',[(0,None),(1,None),(4,None),(5,5)])
def test_economics_requires_five_distinct_buyers(n,expected):
    m=Measurement(value='0',unit='contribution_ratio',verified=True,independent_buyers=n,buyer_refs=[str(x) for x in range(n)],net_revenue='100',contribution='40',costs_documented=True,**commercial())
    assert level_for('economics',m,False,now())[0]==expected

def test_duplicate_buyer_identity_invalid():
    with pytest.raises(ValidationError):Measurement(value=5,unit='buyers',independent_buyers=5,buyer_refs=['a']*5)

@pytest.mark.parametrize('sample,expected',[(9,None),(10,5)])
def test_interview_minimum(sample,expected):
    m=Measurement(value=sample,denominator=sample,sample_size=sample,unit='share',verified=True,qualified=True)
    assert level_for('pain',m,False,now())[0]==expected

@pytest.mark.parametrize('tested,successful,expected',[(0,0,None),(1,0,None),(1,1,1),(2,0,0),(2,1,2),(2,2,3),(3,0,0),(3,1,2),(3,2,3),(3,3,4),(4,4,5),(5,5,5)])
def test_repeatability_cases(tested,successful,expected):
    ids=[str(x) for x in range(tested)];wins=ids[:successful]
    m=Measurement(value=tested,unit='cohorts',verified=True,cohort_ids=ids,successful_cohort_ids=wins,cohort_buyer_refs={cid:[f'{cid}-{x}' for x in range(5)] for cid in wins},cohort_contributions={cid:Decimal(10) if cid in wins else Decimal(0) for cid in ids},cohort_exposures={cid:200 for cid in ids},success_policy='5 buyers and positive contribution',**commercial())
    assert level_for('repeatability',m,False,now())[0]==expected

@pytest.mark.parametrize('age,expected',[(0,'1'),(67.5,'1'),(67.5001,'0.5'),(90,'0.5'),(90.0001,'0')])
def test_recency_boundaries(age,expected):
    cutoff=now();offer={'geography':'India','audience':'A','product_type':'digital'}
    e={'id':'e','expires_at':(cutoff+timedelta(days=1)).isoformat(),'payload':{'criterion':'demand','observed_at':(cutoff-timedelta(days=age)).isoformat(),'audience':'A','geography':'India','measurement':{'value':2000,'unit':'monthly_searches','verified':True,'deduplicated':True}},'review':{'action':'approve','p':1,'t':1,'a':1}}
    s=score(offer,[e],cutoff,{})
    assert s['criteria'][0]['r']==expected
    assert (s['criteria'][0]['level'] is None)==(age>90)

def test_quality_not_probability_and_partial_totals():
    cutoff=now();offer={'geography':'India','audience':'A','product_type':'digital'}
    e={'id':'e','expires_at':(cutoff+timedelta(days=1)).isoformat(),'payload':{'criterion':'demand','observed_at':cutoff.isoformat(),'audience':'A','geography':'India','measurement':{'value':2000,'unit':'monthly_searches','verified':True,'deduplicated':True}},'review':{'action':'approve','p':1,'t':1,'a':1}}
    s=score(offer,[e],cutoff,{})
    assert (s['pcvi'],s['eci'],s['coverage'],s['upper_bound'])==('8','10',10,'98')
    assert score({**offer,'description':'Better tagline'},[e],cutoff,{})==s
    assert score(offer,[e,e],cutoff,{})['criteria'][0]['reason_codes']==['CONFLICT_REVIEW_REQUIRED']

def test_zero_revenue_is_unknown_economics():
    m=Measurement(value=0,unit='contribution_ratio',verified=True,independent_buyers=5,buyer_refs=list('abcde'),net_revenue=0,contribution=-5,costs_documented=True,**commercial())
    assert level_for('economics',m,False,now())[0] is None

def test_share_invalid_population():
    with pytest.raises(ValueError):level_for('pain',Measurement(value=11,denominator=10,sample_size=10,unit='share',verified=True,qualified=True),False,now())

base_context=dict(critical_missing=False,successful_paid_cohort=True,reconciled=True,delivery_ready=True,legal_ready=True,realized_positive_contribution=True)
base_levels=dict(willingness=4,economics=3,repeatability=3)
@pytest.mark.parametrize('pcvi,eci,coverage,expected',[(74.9999,70,90,'PIVOT'),(75,69.9999,90,'PIVOT'),(75,70,89,'PIVOT'),(75,70,90,'GO_PILOT_ELIGIBLE'),(85,80,100,'GO_SCALE_ELIGIBLE'),(84.9999,80,100,'GO_PILOT_ELIGIBLE'),(85,79.9999,100,'GO_PILOT_ELIGIBLE'),(85,80,99,'GO_PILOT_ELIGIBLE'),(100,100,79,'PARK')])
def test_decision_thresholds(pcvi,eci,coverage,expected):
    assert recommendation(Decimal(str(pcvi)),Decimal(str(eci)),coverage,base_levels,base_context)[0]==expected
@pytest.mark.parametrize('gate',['critical_missing','successful_paid_cohort','reconciled','delivery_ready','legal_ready'])
def test_gate_conjunctions(gate):
    ctx={**base_context,gate:True if gate=='critical_missing' else False}
    expected='PARK' if gate=='critical_missing' else 'PIVOT'
    assert recommendation(Decimal(100),Decimal(100),100,base_levels,ctx)[0]==expected
def test_no_go_order_and_known_failure():
    c={**base_context,'failed_test_count':2,'no_feasible_change':True}
    assert recommendation(Decimal(30),Decimal(85),85,{'willingness':0,'economics':None},c)[0]=='NO_GO_ELIGIBLE'
    assert recommendation(Decimal(100),Decimal(100),100,base_levels,{**c,'critical_missing':True})[0]=='PARK'

@pytest.mark.parametrize('value',['NaN','Infinity','-Infinity'])
def test_nonfinite_invalid(value):
    with pytest.raises(ValidationError):Measurement(value=value,unit='share')
