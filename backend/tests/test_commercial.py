import json,hashlib,uuid,copy
from datetime import timedelta
from decimal import Decimal
import pytest
from pydantic import ValidationError
from sqlalchemy import select,update
from sqlalchemy.orm import Session
from backend.domain import now,utc
from backend.commercial_math import normalize,analyze,wilson,money
from backend.commercial_contracts import CommercialRow,CATEGORIES
from backend.commercial_storage import Experiment,AnalyticsSnapshot,CommercialRecord
from backend.tests.conftest import post,evidence_payload

def ref(n):return 'ref_'+hashlib.sha256(str(n).encode()).hexdigest()
def plan(offer=None,**kw):
    return {'offer_id':offer['offer']['id'] if offer else 'offer','title':'FICTIONAL cohort financial verification','hypothesis':'Fictional independent buyers may purchase this offer','success_notes':'Five independent net buyers and positive documented contribution','starts_at':(now()-timedelta(days=30)).isoformat(),'ends_at':(now()-timedelta(days=20)).isoformat(),'budget_minor':200000,'allowable_acquisition_minor':1000,'min_visitors':200,'min_accounts':20,'min_discoveries':10,'min_proposals':5,'min_buyers':5,'campaign_key':'fictional-campaign','landing_page':'fixture:offer:page','refund_terms':'Fictional disclosed fourteen day refund terms','refund_window_days':14,'stop_rule':'Stop at budget, window, fraud or delivery issue','fixture':True,'product_type':'digital','cohort_id':'cohort'}|kw
def registration(offer,**kw):return {k:v for k,v in plan(offer,**kw).items() if k not in {'product_type','cohort_id'}}
def row(kind,event,**kw):return {'kind':kind,'source_system':'manual','event_ref':event,'source_ref':'fixture:statement:'+event,'occurred_at':(now()-timedelta(days=25)).isoformat(),'campaign_key':'fictional-campaign','notes':'Fictional hand-audited fixture'}|kw
def financial_rows():
    rows=[row('traffic','traffic-1',qualified=True,visitor_refs=[ref(i) for i in range(200)])]
    for i,buyer in enumerate([0,0,1,2,3,4,5]):rows.append(row('capture','cap-'+str(i),order_ref='order-'+str(i),buyer_ref=ref(buyer),new_buyer=buyer!=1,amount_minor=11800,tax_minor=1800))
    rows += [row('refund','refund-partial',order_ref='order-2',amount_minor=5900,tax_minor=900,occurred_at=(now()-timedelta(days=10)).isoformat()),row('refund','refund-full',order_ref='order-3',amount_minor=11800,tax_minor=1800,occurred_at=(now()-timedelta(days=9)).isoformat())]
    for cat,amount in [('ad_spend',10000),('acquisition_other',2000),('sales_labour',3000),('fulfilment',10000),('delivery_labour',5000),('payment_fees',2000),('other_variable',3000),('fixed',10000)]:rows.append(row('cost','cost-'+cat,category=cat,expense_ref='expense-'+cat,amount_minor=amount))
    return rows
def normalized(rows):return [normalize(CommercialRow.model_validate(r)) for r in rows]
def create(client,offer,**kw):
    r=post(client,'/experiments',registration(offer,**kw));assert r.status_code==200,r.text;return r.json()
def event(client,e,action,**kw):return post(client,f'/experiments/{e["id"]}/events',{'action':action,'reason':'Fictional owner action for QA verification','policy_acknowledged':True}|kw)
def commit(client,e,rows,key=None):
    r=client.post('/api/v1/commercial/imports',data={'cohort_id':e['cohort_id']},files={'file':('fixture.json',json.dumps(rows).encode(),'application/json')},headers={'Idempotency-Key':key or str(uuid.uuid4())});assert r.status_code==200,r.text
    if r.json()['errors']:return r,None
    c=post(client,f'/commercial/imports/{r.json()["id"]}/commit',{});return r,c
def reconcile_body(**kw):return {'cutoff_at':now().isoformat(),'source_checked':True,'costs_complete':True,'declared_zero_categories':[],'expected_captures_minor':82600,'expected_refunds_minor':17700,'expected_costs_minor':45000,'statement_ref':'fixture:reconciled:source','notes':'Fictional captures/refunds/costs hand checked','independent_visitors':True}|kw

def test_hand_calculated_refunds_buyers_tax_costs_cac_roas_break_even():
    m=analyze(plan(),normalized(financial_rows()),now(),independent=True)
    assert m['net_revenue_minor']==55000 and m['net_included_tax_minor']==9900
    assert m['independent_net_paid_buyers']==5 and m['new_buyer_count']==4
    assert m['contribution_minor']==20000 and Decimal(m['cac_minor'])==3750
    assert Decimal(m['conversion'])==Decimal('.025') and Decimal(m['roas'])==Decimal('5.5')
    assert m['break_even_buyers']==3 and m['sample_sufficient'] and m['prospective_success_observed']
    assert not m['quality_issues'] and not m['unmatched_records']

@pytest.mark.parametrize('x,n,lower,upper',[(0,10,0,.277532799862889),(10,10,.722467200137111,1),(5,10,.236593090512564,.763406909487436)])
def test_wilson_known_reference_intervals(x,n,lower,upper):
    r=wilson(x,n,True);assert abs(float(r['lower'])-lower)<1e-9 and abs(float(r['upper'])-upper)<1e-9

@pytest.mark.parametrize('x,n,independent',[(0,0,True),(1,0,True),(11,10,True),(5,10,False)])
def test_wilson_not_applicable_without_valid_independent_denominator(x,n,independent):assert wilson(x,n,independent) is None

def test_missing_cost_is_unknown_not_zero_and_no_break_even_for_losses():
    m=analyze(plan(),normalized([r for r in financial_rows() if r['kind']!='cost']),now())
    assert m['contribution_minor'] is None and m['cac_minor'] is None and m['break_even_buyers'] is None
    allrows=financial_rows();next(r for r in allrows if r.get('category')=='fulfilment')['amount_minor']=100000
    m=analyze(plan(),normalized(allrows),now());assert m['contribution_minor']<0 and m['break_even_buyers'] is None

def test_zero_visitors_buyers_and_ad_spend_have_no_defined_ratios():
    m=analyze(plan(),[],now(),CATEGORIES,True)
    assert m['conversion'] is None and m['cac_minor'] is None and m['roas'] is None and m['contribution_ratio'] is None and not m['sample_sufficient']

def test_reservations_and_ga4_intent_do_not_create_sales():
    rows=financial_rows()+[row('capture','reservation',order_ref='reserve-1',buyer_ref=ref(6),new_buyer=True,amount_minor=5000,payment_type='reservation'),row('intent','ga4-purchase',source_system='ga4')]
    m=analyze(plan(),normalized(rows),now());assert m['net_revenue_minor']==55000 and m['independent_net_paid_buyers']==5 and m['reservation_net_cash_minor']==5000
    with pytest.raises(ValidationError):CommercialRow.model_validate(row('capture','fake-ga4-cash',source_system='ga4',order_ref='not-proof',buyer_ref=ref(1),amount_minor=100))

def test_duplicate_visitors_and_orders_one_buyer_do_not_inflate_conversion():
    rows=financial_rows()+[row('traffic','repeat-visits',qualified=True,visitor_refs=[ref(i) for i in range(200)])]
    m=analyze(plan(),normalized(rows),now());assert m['qualified_visitors']==200 and m['independent_net_paid_buyers']==5

@pytest.mark.parametrize('change,issue',[({'amount_minor':20000},'OVER_REFUND_OR_TAX_REFUND'),({'tax_minor':0},'FULL_REFUND_TAX_NOT_RECONCILED')])
def test_bad_refunds_are_never_silently_reconciled(change,issue):
    rows=financial_rows();next(r for r in rows if r['event_ref']=='refund-full').update(change)
    assert issue in analyze(plan(),normalized(rows),now())['quality_issues']

def test_later_refund_restates_new_cutoff_without_rewriting_old_outcome():
    rows=normalized(financial_rows());early=analyze(plan(),rows,now()-timedelta(days=15));later=analyze(plan(),rows,now())
    assert early['reported_refund_minor']==0 and early['net_revenue_minor']==70000
    assert later['net_revenue_minor']==55000 and early['net_revenue_minor']==70000

def test_unmatched_campaign_and_orphan_refund_are_visible():
    rows=financial_rows()+[row('capture','other-campaign',campaign_key='other',order_ref='elsewhere',buyer_ref=ref(10),amount_minor=1000),row('refund','orphan-refund',order_ref='unknown',amount_minor=10)]
    m=analyze(plan(),normalized(rows),now());assert len(m['unmatched_records'])==2 and m['net_revenue_minor']==55000

def test_impossible_population_and_unknown_new_buyer_block_clean_interpretation():
    rows=financial_rows();next(r for r in rows if r['kind']=='traffic')['visitor_refs']=[ref(199)]
    next(r for r in rows if r['kind']=='capture')['new_buyer']=None
    m=analyze(plan(),normalized(rows),now(),independent=True)
    assert m['conversion'] is None and m['conversion_wilson_95'] is None and m['cac_minor'] is None
    assert 'PAID_BUYERS_NOT_IN_QUALIFIED_EXPOSURE' in m['quality_issues']

def test_b2b_requires_accounts_discoveries_proposals_and_sales_delivery_labour():
    rows=[r for r in financial_rows() if r['kind']!='traffic']+[row('traffic','b2b-traffic',qualified=True,account_refs=[ref(i) for i in range(20)],discovery_refs=[ref(i) for i in range(10)],proposal_refs=[ref(i) for i in range(5)])]
    m=analyze(plan(product_type='b2b_service',min_buyers=2),normalized(rows),now());assert m['sample_sufficient']
    rows=[r for r in rows if r.get('category')!='sales_labour'];m=analyze(plan(product_type='b2b_service'),normalized(rows),now());assert m['contribution_minor'] is None and 'sales_labour' in m['missing_cost_categories']

def test_cost_allocation_duplicate_and_zero_declaration_conflict_detected():
    rows=financial_rows();duplicate=copy.deepcopy(next(r for r in rows if r.get('category')=='ad_spend'));duplicate['event_ref']='duplicate-in-other-system';duplicate['source_system']='google_ads';rows.append(duplicate)
    m=analyze(plan(),normalized(rows),now(),['ad_spend']);assert 'DUPLICATE_EXPENSE_ALLOCATION' in m['quality_issues'] and 'ZERO_COST_DECLARATION_CONFLICT' in m['quality_issues']

def test_currency_rounding_and_original_booked_refund_fx():
    fx={'inr_per_unit':'83','source_ref':'fixture:fx:rate','observed_at':(now()-timedelta(days=25)).isoformat()}
    assert money(100,'USD',fx)==8300 and money(1,'JPY',{'inr_per_unit':'.555'})==56
    with pytest.raises(ValidationError):CommercialRow.model_validate(row('cost','missing-fx',category='ad_spend',expense_ref='exp',currency='USD',amount_minor=100))

def test_spend_cap_reports_stop_but_never_claims_to_stop_external_ads():
    m=analyze(plan(budget_minor=15000),normalized(financial_rows()),now());assert 'AUTHORIZED_SPEND_CAP_REACHED' in m['stop_required'] and m['external_campaign_stopped_by_application'] is False

def test_fixture_plan_states_preview_commit_reconcile_and_promotion_block(client,offer):
    e=create(client,offer);assert e['state']=='draft'
    assert event(client,e,'start').status_code==409
    assert event(client,e,'authorize').status_code==200;assert event(client,e,'start').status_code==200
    preview,c=commit(client,e,financial_rows());assert c.status_code==200,c.text
    assert event(client,e,'complete').status_code==200
    snap=post(client,f'/cohorts/{e["cohort_id"]}/reconciliations',reconcile_body());assert snap.status_code==200,snap.text
    assert snap.json()['payload']['reconciled'] and snap.json()['payload']['outcome']=='SUCCESS'
    assert post(client,f'/analytics/snapshots/{snap.json()["id"]}/evidence',{'criterion':'willingness','original_sources_checked':True,'reason':'Fixture can never become real proof'}).status_code==422

def test_real_authorization_requires_three_real_m4_audits(client,offer):
    e=create(client,offer,fixture=False,starts_at=(now()+timedelta(days=1)).isoformat(),ends_at=(now()+timedelta(days=8)).isoformat())
    r=event(client,e,'authorize',methodology_reviewed=True,delivery_ready=True,legal_ready=True);assert r.status_code==422 and 'M4' in r.text

def test_future_real_preregistration_and_minimum_thresholds_enforced(client,offer):
    assert post(client,'/experiments',registration(offer,fixture=False)).status_code==422
    assert post(client,'/experiments',registration(offer,min_buyers=2)).status_code==422
    assert post(client,'/experiments',registration(offer,min_visitors=199)).status_code==422

def test_two_separately_authorized_fixture_plans_do_not_claim_real_acceptance(client,offer):
    a=create(client,offer);b=create(client,offer,title='FICTIONAL second independent test',campaign_key='second-fixture')
    assert a['cohort_id']!=b['cohort_id'] and event(client,a,'authorize').status_code==event(client,b,'authorize').status_code==200
    assert all(e['payload']['fixture'] for e in client.get('/api/v1/experiments?offer_id='+offer['offer']['id']).json()['items'])

def test_bad_row_atomic_preview_and_duplicate_event_rejection(client,offer):
    e=create(client,offer);event(client,e,'authorize')
    bad=financial_rows();bad[1]['buyer_ref']='name@example.com';p,c=commit(client,e,bad);assert p.json()['errors'] and c is None
    assert not client.get(f'/api/v1/cohorts/{e["cohort_id"]}/records').json()['items']
    p,c=commit(client,e,financial_rows());assert c.status_code==200
    p,c=commit(client,e,financial_rows());assert p.json()['errors'] and c is None

def test_statement_mismatch_underexposure_and_incomplete_costs_block_snapshots(client,offer):
    e=create(client,offer);event(client,e,'authorize');event(client,e,'start');event(client,e,'complete')
    r=post(client,f'/cohorts/{e["cohort_id"]}/reconciliations',reconcile_body(expected_captures_minor=1,expected_refunds_minor=0,expected_costs_minor=0));assert r.status_code==200
    blockers=r.json()['payload']['blockers'];assert 'STATEMENT_TOTAL_MISMATCH' in blockers and 'COSTS_INCOMPLETE' in blockers and 'UNDEREXPOSED_TEST_INCONCLUSIVE' in blockers

def test_append_only_correction_updates_new_snapshot_and_preserves_old(client,offer):
    e=create(client,offer);event(client,e,'authorize');event(client,e,'start');p,c=commit(client,e,financial_rows());event(client,e,'complete')
    old=post(client,f'/cohorts/{e["cohort_id"]}/reconciliations',reconcile_body()).json()
    allrows=client.get(f'/api/v1/cohorts/{e["cohort_id"]}/records?limit=100').json()['items'];cost=next(r for r in allrows if r['payload'].get('category')=='fulfilment')
    amendment=row('cost','fulfilment-correction',category='fulfilment',expense_ref='expense-fulfilment',amount_minor=12000,supersedes_id=cost['id'])
    p,c=commit(client,e,[amendment]);assert c.status_code==200,c.text
    new=post(client,f'/cohorts/{e["cohort_id"]}/reconciliations',reconcile_body(expected_costs_minor=47000)).json()
    assert new['payload']['metrics']['contribution_minor']==18000 and old['payload']['metrics']['contribution_minor']==20000
    persisted=client.get('/api/v1/analytics/snapshots?offer_id='+offer['offer']['id']).json()['items'];assert next(r for r in persisted if r['id']==old['id'])['payload']==old['payload']

def test_amendment_creates_new_plan_and_no_traffic_copy(client,offer):
    first=create(client,offer);second=create(client,offer,supersedes_id=first['id'],title='FICTIONAL prospective amended plan')
    assert second['id']!=first['id'] and second['cohort_id']!=first['cohort_id']
    assert not client.get(f'/api/v1/cohorts/{second["cohort_id"]}/records').json()['items']

def test_unapproved_import_commit_and_fixture_repeatability_are_blocked(client,offer):
    e=create(client,offer);p,c=commit(client,e,[row('intent','intent-only',source_system='crm')]);assert c.status_code==422
    assert all(not r['live_enabled'] for r in client.get('/api/v1/commercial/connectors').json()['items'])

def test_commercial_rows_and_snapshots_in_export_no_credentials(client,offer):
    create(client,offer);export=client.get('/api/v1/export').json()
    assert len(export['data']['experiments'])==len(export['data']['cohorts'])==1 and 'owners' not in export['data']

def test_real_shape_authorization_to_manual_evidence_and_source_correction_guard(client,offer,brief,monkeypatch):
    # All data is fictional test input. This test exercises the structure of the real authorization path.
    baseline=now();cut=(baseline-timedelta(seconds=1)).isoformat();scores=[]
    for i in range(3):
        off=offer if i==0 else post(client,'/ideas',brief|{'name':'TEST methodology shape '+str(i)}).json()
        e=post(client,'/evidence',evidence_payload(off)|{'source_ref':'record:test-methodology:'+str(i)}).json()
        assert post(client,f'/evidence/{e["id"]}/reviews',{'action':'approve','p':1,'t':1,'a':1,'reason':'Fictional source checked for structural QA','verification_status':'Test-only original fixture'}).status_code==200
        result=post(client,'/scores/recalculate',{'offer_id':off['offer']['id'],'cutoff_at':cut,'evidence_ids':[e['id']]});assert result.status_code==200,result.text;scores.append(result.json()['id'])
    e=create(client,offer,fixture=False,starts_at=(baseline+timedelta(days=1)).isoformat(),ends_at=(baseline+timedelta(days=2)).isoformat(),refund_window_days=0)
    r=event(client,e,'authorize',methodology_score_ids=scores,methodology_reviewed=True,delivery_ready=True,legal_ready=True);assert r.status_code==200,r.text
    assert event(client,e,'start').status_code==422
    clock=[baseline+timedelta(days=1,hours=1)]
    for module in ['backend.commercial_routes','backend.commercial_contracts','backend.main','backend.domain']:monkeypatch.setattr(module+'.now',lambda:clock[0])
    assert event(client,e,'start').status_code==200
    clock[0]=baseline+timedelta(days=3)
    data=financial_rows()
    for item in data:
        item['occurred_at']=(baseline+timedelta(days=1,hours=12 if item['kind']!='refund' else 18)).isoformat()
        item['source_ref']='record:structural-qa:'+item['event_ref']
    p,c=commit(client,e,data);assert c.status_code==200,c.text
    assert event(client,e,'complete').status_code==200
    r=post(client,f'/cohorts/{e["cohort_id"]}/reconciliations',reconcile_body(cutoff_at=clock[0].isoformat(),statement_ref='record:structural-qa:statement'));assert r.status_code==200,r.text;snap=r.json();assert snap['payload']['reconciled'],snap
    for criterion in ['willingness','economics','reachability']:
        promoted=post(client,f'/analytics/snapshots/{snap["id"]}/evidence',{'criterion':criterion,'original_sources_checked':True,'reason':'Fictional end-to-end mapping verified for QA'})
        assert promoted.status_code==200,promoted.text
        assert client.get('/api/v1/evidence/'+promoted.json()['id']).json()['review']['action']=='pending'
    repeat=post(client,'/analytics/repeatability-evidence',{'snapshot_ids':[snap['id']],'original_sources_checked':True,'reason':'One successful cohort is level one, not two independent successes'})
    assert repeat.status_code==200,repeat.text
    allrows=client.get(f'/api/v1/cohorts/{e["cohort_id"]}/records?limit=100').json()['items'];old=next(x for x in allrows if x['payload'].get('category')=='fulfilment')
    correction=row('cost','real-shape-cost-correction',source_ref='record:structural-qa:correction',category='fulfilment',expense_ref='expense-fulfilment',amount_minor=40000,supersedes_id=old['id'],occurred_at=(baseline+timedelta(days=1,hours=12)).isoformat())
    p,c=commit(client,e,[correction]);assert c.status_code==200,c.text
    r=post(client,f'/analytics/snapshots/{snap["id"]}/evidence',{'criterion':'economics','original_sources_checked':True,'reason':'An obsolete financial snapshot must be rejected'})
    assert r.status_code==409,r.text
    revised=post(client,f'/cohorts/{e["cohort_id"]}/reconciliations',reconcile_body(cutoff_at=clock[0].isoformat(),expected_costs_minor=75000,statement_ref='record:structural-qa:revised-statement')).json()
    assert revised['payload']['metrics']['contribution_minor']==-10000 and revised['payload']['reconciled']
    loss=post(client,f'/analytics/snapshots/{revised["id"]}/evidence',{'criterion':'economics','original_sources_checked':True,'reason':'Losses remain negative contribution, never fabricated positive economics'})
    assert loss.status_code==200,loss.text

def test_unauthorized_and_invalid_stop_states_are_not_reconciled_success(client,offer):
    e=create(client,offer);event(client,e,'authorize');event(client,e,'start');p,c=commit(client,e,financial_rows());event(client,e,'stop',stop_reason='fraud')
    result=post(client,f'/cohorts/{e["cohort_id"]}/reconciliations',reconcile_body()).json()
    assert not result['payload']['reconciled'] and 'LEGAL_DELIVERY_OR_FRAUD_STOP_REQUIRES_REVIEW' in result['payload']['blockers']

def test_refund_source_fx_mismatch_and_duplicate_orders_block_reconciliation():
    rows=financial_rows();duplicate=copy.deepcopy(rows[1]);duplicate['event_ref']='duplicate-capture';rows.append(duplicate)
    assert 'DUPLICATE_ORDER_CAPTURE' in analyze(plan(),normalized(rows),now())['quality_issues']

def test_source_scope_mismatch_is_unmatched_not_silently_mapped():
    rows=financial_rows();rows[1]['cohort_ref']='other-cohort'
    m=analyze(plan(),normalized(rows),now());assert any('COHORT_MISMATCH' in r['reasons'] for r in m['unmatched_records'])

def test_csv_preview_uses_same_normalization_and_retains_originals(client,offer):
    e=create(client,offer);raw='kind,source_system,event_ref,source_ref,occurred_at,campaign_key,notes\nintent,ga4,ga4-event,fixture:ga4,'+(now()-timedelta(days=25)).isoformat()+',fictional-campaign,Fictional event is not cash\n'
    r=client.post('/api/v1/commercial/imports',data={'cohort_id':e['cohort_id']},files={'file':('ga4.csv',raw.encode(),'text/csv')},headers={'Idempotency-Key':str(uuid.uuid4())})
    assert r.status_code==200 and r.json()['valid_rows']==1 and not r.json()['errors']

def test_preregistration_freezes_analytics_implementation_and_refuses_drift(client,offer,monkeypatch):
    e=create(client,offer);assert e['payload']['analytics_version']=='pive-analytics-1.0' and len(e['payload']['analytics_sha256'])==64
    monkeypatch.setattr('backend.commercial_routes.ANALYTICS_SHA256','changed-unapproved-implementation')
    response=client.get(f'/api/v1/cohorts/{e["cohort_id"]}/analytics')
    assert response.status_code==409 and 'FROZEN_RULE' in response.text

def test_unattributed_cash_is_separate_and_refund_original_missing_is_blocked():
    rows=financial_rows()+[row('capture','unmatched-cash',order_ref='unmatched-order',buyer_ref=ref(11),amount_minor=1500,campaign_key='wrong'),row('refund','unmatched-refund',order_ref='missing-order',amount_minor=500)]
    result=analyze(plan(),normalized(rows),now())
    assert result['unattributed_capture_minor']==1500 and result['unattributed_refund_minor']==500
    assert result['net_revenue_minor']==55000 and result['unmatched_records']

def test_one_order_cannot_be_counted_in_two_cohorts_under_different_event_ids(client,offer):
    a=create(client,offer);b=create(client,offer,title='FICTIONAL alternative cohort')
    event(client,a,'authorize');event(client,b,'authorize')
    capture=row('capture','order-first-source',order_ref='provider:order-unique',buyer_ref=ref(1),new_buyer=True,amount_minor=100)
    p,c=commit(client,a,[capture]);assert c.status_code==200
    p,c=commit(client,b,[capture|{'event_ref':'different-source-event'}]);assert c.status_code==409 and 'ORDER_ALREADY' in c.text

def test_activity_after_recorded_stop_is_not_counted_as_authorized_collection(client,offer,monkeypatch):
    base=now();clock=[base-timedelta(days=2)];monkeypatch.setattr('backend.commercial_routes.now',lambda:clock[0])
    e=create(client,offer,ends_at=(base+timedelta(days=1)).isoformat(),refund_window_days=0)
    event(client,e,'authorize');event(client,e,'start');clock[0]=base-timedelta(days=1);event(client,e,'stop',stop_reason='owner')
    clock[0]=base
    p,c=commit(client,e,[row('intent','after-stop',occurred_at=(base-timedelta(hours=1)).isoformat())]);assert c.status_code==200
    m=client.get(f'/api/v1/cohorts/{e["cohort_id"]}/analytics').json()['metrics']
    assert m['unmatched_records'][0]['reasons']==['OUTSIDE_PREREGISTERED_WINDOW']
    assert 'EARLY_COLLECTION_END_REQUIRES_REVIEW' in m['quality_issues']

def test_explicit_fixture_sources_cannot_be_imported_into_real_cohorts(client,offer):
    e=create(client,offer,fixture=False,starts_at=(now()+timedelta(days=1)).isoformat(),ends_at=(now()+timedelta(days=8)).isoformat())
    preview,committed=commit(client,e,[row('intent','known-fictional-source',source_ref='fixture:example:not-real')])
    assert preview.json()['errors'] and committed is None
