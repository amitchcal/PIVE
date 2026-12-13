from datetime import timedelta
from decimal import Decimal
import json
from backend.domain import Measurement,now,score,digest,WEIGHTS

def test_full_worked_example_is_72_and_75_with_identical_inputs():
    cutoff=now();offer={'geography':'India','audience':'Fixture buyers','product_type':'digital'}
    common=dict(verified=True,test_registered=True,qualified_visitors=200,reconciled_through=cutoff,independent_buyers=10,buyer_refs=[f'b{x}' for x in range(10)])
    measurements={
      'demand':Measurement(value=2000,unit='monthly_searches',verified=True,deduplicated=True),
      'pain':Measurement(value=6,denominator=10,sample_size=10,unit='share',verified=True,qualified=True),
      'urgency':Measurement(value=4,denominator=10,sample_size=10,unit='share',verified=True,qualified=True),
      'existing_spend':Measurement(value=4,denominator=10,sample_size=10,unit='share',verified=True,qualified=True),
      'market_size':Measurement(value=100,denominator=10,unit='ratio',verified=True,credible_cost_model=True,matched_annual_horizon=True),
      'differentiation':Measurement(value=4,denominator=10,sample_size=10,unit='share',verified=True,qualified=True,neutral_comparison=True),
      'reachability':Measurement(value=100,denominator=100,unit='cost_ratio',verified=True,qualified=True,sample_size=20,acquisition_unit='visits',attributable_costs_complete=True),
      'willingness':Measurement(value=10,unit='buyers',**common),
      'economics':Measurement(value=0,unit='contribution_ratio',net_revenue=1000,contribution=300,costs_documented=True,cost_basis='actual',**common),
      'repeatability':Measurement(value=2,unit='cohorts',cohort_ids=['a','b'],successful_cohort_ids=['a','b'],cohort_buyer_refs={'a':[f'a{x}' for x in range(5)],'b':[f'b{x}' for x in range(5)]},cohort_contributions={'a':10,'b':20},cohort_exposures={'a':200,'b':200},success_policy='5 buyers and contribution >0',**common)
    }
    evidence=[]
    for c,m in measurements.items():
        commercial=c in ['willingness','economics','repeatability']
        window=180 if c in ['pain','urgency','existing_spend','differentiation'] else 90
        observed=cutoff if commercial else cutoff-timedelta(days=window*.8)
        review={'action':'approve','p':.5,'t':.5 if commercial else 1,'a':1}
        evidence.append({'id':c,'expires_at':(cutoff+timedelta(days=1)).isoformat(),'review':review,'payload':{'criterion':c,'measurement':m.model_dump(mode='json'),'observed_at':observed.isoformat(),'geography':'India','audience':'Fixture buyers'}})
    s=score(offer,evidence,cutoff,{'critical_missing':False})
    assert [r['level'] for r in s['criteria']]==[4,4,3,3,4,3,3,4,4,3]
    assert Decimal(s['pcvi'])==72 and Decimal(s['eci'])==75 and s['coverage']==100
    assert s['recommendation']=='PIVOT'
    # A frozen serialized round trip and paraphrase produce the same actual outputs.
    assert score(offer,json.loads(json.dumps(evidence)),cutoff,{'critical_missing':False})==s
    assert score({**offer,'original_text':'A different tagline'},evidence,cutoff,{'critical_missing':False})==s

def test_full_zero_level_formula_does_not_relabel_unknowns():
    # Independent arithmetic audit of the original rule example.
    assert sum(Decimal(w)*l/5 for w,l in zip(WEIGHTS.values(),[4,4,3,3,4,3,3,4,4,3]))==72
    assert sum(Decimal(w)*Decimal('.75') for w in WEIGHTS.values())==75
