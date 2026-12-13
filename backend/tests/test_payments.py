import json,hmac,hashlib,copy
from datetime import timedelta
import pytest
from sqlalchemy.orm import Session
from sqlalchemy import select
from backend.domain import now
from backend.payment_storage import PaymentEvent,PaymentConnection,PaymentReconciliation
from backend.payment_routes import normalize_event,ledger
from backend.tests.conftest import post
from backend.tests.test_commercial import registration,ref

SECRET='fictional-m6-test-secret-with-32-characters'
@pytest.fixture
def connection(app,client):
    app.state.settings.razorpay_test_enabled=True;app.state.settings.razorpay_test_account='acc_Fictional';app.state.settings.razorpay_test_secret=SECRET
    r=post(client,'/payments/connections',{'account_ref':'acc_Fictional','test_mode_acknowledged':True});assert r.status_code==200,r.text
    return r.json()
def event(kind='payment.captured',payment='pay_One',entity=None,amount=10000,**kw):
    refund=kind.startswith('refund.');status={'refund.created':'pending'}.get(kind,kind.split('.')[1]);e={'entity':'refund' if refund else 'payment','id':entity or ('rfnd_One' if refund else payment),'amount':amount,'currency':'INR','status':status,'captured':True,'email':'private@example.test','contact':'9999999999','notes':{'private':'omit'}}
    if refund:e['payment_id']=payment
    return {'entity':'event','account_id':'acc_Fictional','event':kind,'created_at':int(now().timestamp()),'payload':{'refund' if refund else 'payment':{'entity':e}}}|kw
def send(client,body,id='evt_One',secret=SECRET,raw=None):
    raw=raw if raw is not None else json.dumps(body,separators=(',',':')).encode();signature=hmac.new(secret.encode(),raw,hashlib.sha256).hexdigest()
    return client.post('/api/v1/webhooks/razorpay',content=raw,headers={'x-razorpay-signature':signature,'x-razorpay-event-id':id})
def statement(**kw):return {'cutoff_at':(now()+timedelta(seconds=-.001)).isoformat(),'statement_ref':'fixture:test-statement','source_checked':True,'complete_through_cutoff':True,'payments':[{'payment_ref':'pay_One','amount':10000,'currency':'INR'}],'refunds':[]}|kw

def test_disabled_by_default(client):
    assert client.get('/api/v1/payments/status').json()['configured'] is False
    assert send(client,event()).status_code==503
    assert post(client,'/payments/connections',{'account_ref':'acc_Fictional','test_mode_acknowledged':True}).status_code==503

def test_raw_signature_and_replay(client,connection,app):
    p=event();assert send(client,p,secret='wrong').status_code==401
    assert send(client,p).json()['duplicate'] is False
    assert send(client,p).json()['duplicate'] is True
    assert send(client,event(amount=999)).status_code==409
    with Session(app.state.engine) as db:
        records=db.scalars(select(PaymentEvent)).all();assert len(records)==1;assert 'private' not in json.dumps(records[0].payload);assert '9999999999' not in json.dumps(records[0].payload)
    raw=json.dumps(p,indent=2).encode();bad=client.post('/api/v1/webhooks/razorpay',content=raw,headers={'x-razorpay-signature':hmac.new(SECRET.encode(),json.dumps(p,separators=(',',':')).encode(),hashlib.sha256).hexdigest(),'x-razorpay-event-id':'evt_Two'});assert bad.status_code==401

@pytest.mark.parametrize('change,status',[
 ({'account_id':'acc_Wrong'},403),({'created_at':int((now()+timedelta(days=1)).timestamp())},422),({'created_at':int((now()-timedelta(days=91)).timestamp())},422),({'event':'order.paid'},422),({'entity':'payment'},422)])
def test_bad_envelopes(client,connection,change,status):assert send(client,event(**change)).status_code==status

@pytest.mark.parametrize('field,value',[('amount',True),('amount',-1),('amount',1.5),('currency','USD'),('status','authorized'),('captured',False),('id','pay_bad@email.test')])
def test_bad_entities(client,connection,field,value):
    p=event();p['payload']['payment']['entity'][field]=value;assert send(client,p).status_code==422

def test_missing_event_id_and_malformed_signed_json(client,connection):
    assert send(client,event(),id='').status_code==422
    assert send(client,{},raw=b'{').status_code==422
    assert send(client,{},raw=b'['+b' '*270000).status_code==413

def test_out_of_order_partial_duplicate_full_refunds(client,connection):
    id=connection['id'];assert send(client,event('refund.processed',amount=2500),id='evt_Refund').status_code==200
    l=client.get('/api/v1/payments/'+id+'/ledger').json();assert l['blockers']==['ORPHAN_REFUND:rfnd_One']
    assert send(client,event(),id='evt_Capture').status_code==200
    assert send(client,event(),id='evt_DuplicateCapture').status_code==200
    assert send(client,event('refund.processed',amount=2500),id='evt_DuplicateRefund').status_code==200
    l=client.get('/api/v1/payments/'+id+'/ledger').json();assert (l['captured_minor'],l['processed_refunds_minor'],l['net_cash_minor'])==(10000,2500,7500);assert not l['blockers']
    assert send(client,event('refund.processed',entity='rfnd_Two',amount=7500),id='evt_Rest').status_code==200
    assert client.get('/api/v1/payments/'+id+'/ledger').json()['net_cash_minor']==0

def test_overrefund_and_conflicting_entity(client,connection):
    send(client,event());send(client,event(amount=20000),id='evt_Conflict');send(client,event('refund.processed',amount=15000),id='evt_Refund')
    l=client.get('/api/v1/payments/'+connection['id']+'/ledger').json();assert 'OVER_REFUND:pay_One' in l['blockers'];assert 'CONFLICTING_ENTITY:pay_One' in l['blockers']

@pytest.mark.parametrize('kind',['payment.authorized','payment.failed','refund.created','refund.failed'])
def test_nonfinal_events_never_count(client,connection,kind):
    assert send(client,event(kind)).status_code==200
    l=client.get('/api/v1/payments/'+connection['id']+'/ledger').json();assert l['captured_minor']==l['processed_refunds_minor']==0

def test_binding_reconciliation_late_refund_and_immutability(client,connection,offer,app):
    e=post(client,'/experiments',registration(offer)).json();send(client,event())
    b={'connection_id':connection['id'],'cohort_id':e['cohort_id'],'payment_ref':'pay_One','buyer_ref':ref(1),'order_ref':'order_One'}
    bound=post(client,'/payments/bindings',b);assert bound.status_code==200,bound.text
    assert post(client,'/payments/bindings',b).status_code==409
    endpoint='/payments/'+connection['id']+'/reconciliations';r=post(client,endpoint,statement(cutoff_at=now().isoformat()));assert r.status_code==200,r.text;assert r.json()['payload']['reconciled']
    history=client.get('/api/v1'+endpoint).json();assert history['items'][0]['source_current']
    send(client,event('refund.processed',amount=2500),id='evt_Late')
    assert not client.get('/api/v1'+endpoint).json()['items'][0]['source_current']
    r=post(client,endpoint,statement(cutoff_at=now().isoformat()));assert not r.json()['payload']['reconciled'];assert 'REFUND_STATEMENT_MISMATCH' in r.json()['payload']['blockers']
    s=statement(cutoff_at=now().isoformat(),refunds=[{'refund_ref':'rfnd_One','payment_ref':'pay_One','amount':2500,'currency':'INR'}]);r=post(client,endpoint,s);assert r.json()['payload']['reconciled'];assert r.json()['payload']['ledger']['net_cash_minor']==7500
    assert post(client,endpoint,s|{'payments':s['payments']*2}).status_code==422
    with Session(app.state.engine) as db:
        row=db.get(PaymentReconciliation,r.json()['id']);row.payload={'tampered':True}
        with pytest.raises(ValueError):db.flush()
    exported=client.get('/api/v1/export').json();assert exported['data']['payment_events'][0]['connection_id']==connection['id'];assert exported['data']['payment_reconciliations'];assert 'email' not in json.dumps(exported['data']['payment_events'])

def test_ownership_csrf_connection_scope(client,connection,app):
    assert client.get('/api/v1/payments/not-owned/ledger').status_code==404
    assert post(client,'/payments/connections',{'account_ref':'acc_Wrong','test_mode_acknowledged':True}).status_code==422
    assert post(client,'/payments/connections',{'account_ref':'acc_Fictional','test_mode_acknowledged':True}).status_code==409
    assert client.post('/api/v1/payments/connections',json={'account_ref':'acc_Fictional','test_mode_acknowledged':True},headers={'x-csrf-token':''}).status_code==403
    client.cookies.clear();assert client.get('/api/v1/payments/connections').status_code==401

def test_unmatched_and_no_commercial_promotion(client,connection):
    send(client,event());r=post(client,'/payments/'+connection['id']+'/reconciliations',statement(cutoff_at=now().isoformat()));assert 'UNMATCHED_PAYMENTS' in r.json()['payload']['blockers'];assert r.json()['payload']['not_commercial_evidence']
    assert client.post('/api/v1/payments/'+r.json()['id']+'/evidence',json={}).status_code==404

def test_provider_read_disabled(client,connection):
    assert post(client,'/payments/'+connection['id']+'/provider-check',{}).status_code==503

def test_readonly_provider_adapter_and_key_guard():
    import httpx
    from backend.payment_provider import fetch_test_entities
    from backend.research_core import ResearchError
    requests=[]
    def handler(request):
        requests.append(request);assert request.method=='GET';assert request.url.host=='api.razorpay.com'
        if '/refunds' in request.url.path:return httpx.Response(200,json={'items':[event('refund.processed',amount=2500)['payload']['refund']['entity']]})
        return httpx.Response(200,json=event()['payload']['payment']['entity'])
    with pytest.raises(ResearchError):fetch_test_entities('rzp_live_Forbidden','secret',['pay_One'],httpx.MockTransport(handler))
    assert not requests
    r=fetch_test_entities('rzp_test_Fictional','fictional-api-secret',['pay_One'],httpx.MockTransport(handler));assert len(requests)==2;assert r['payments'][0]['amount']==10000;assert r['refunds'][0]['amount']==2500;assert not r['complete_account_statement'];assert 'private' not in json.dumps(r)

@pytest.mark.parametrize('mode',['redirect','failure','wrong_id','wrong_refund','full_pages'])
def test_provider_response_fail_closed(mode):
    import httpx
    from backend.payment_provider import fetch_test_entities
    from backend.research_core import ResearchError
    def handler(request):
        if mode=='redirect':return httpx.Response(302,headers={'Location':'https://evil.example.test/'})
        if mode=='failure':raise httpx.ConnectError('fictional network failure')
        if '/refunds' in request.url.path:
            e=event('refund.processed')['payload']['refund']['entity']
            if mode=='wrong_refund':e['payment_id']='pay_Other'
            return httpx.Response(200,json={'items':[e]*100 if mode=='full_pages' else [e]})
        e=event()['payload']['payment']['entity']
        if mode=='wrong_id':e['id']='pay_Other'
        return httpx.Response(200,json=e)
    with pytest.raises(ResearchError):fetch_test_entities('rzp_test_Fictional','fake',['pay_One'],httpx.MockTransport(handler))

def test_test_payment_cannot_bind_real_cohort(client,connection,offer,app):
    from backend.commercial_storage import Experiment,Cohort
    from backend.research_core import add
    from backend.storage import Owner,Offer
    with Session(app.state.engine) as db:
        owner=db.scalar(select(Owner));off=db.get(Offer,offer['offer']['id']);exp=add(db,Experiment,owner,{'fixture':False},[off],offer_id=off.id);cohort=add(db,Cohort,owner,{'fixture':False},[exp],offer_id=off.id,experiment_id=exp.id);db.commit();id=cohort.id
    r=post(client,'/payments/bindings',{'connection_id':connection['id'],'cohort_id':id,'payment_ref':'pay_One','buyer_ref':ref(1),'order_ref':'order_One'});assert r.status_code==422

def test_retention_purge_and_immutable_events(app,client,connection):
    from backend.storage import purge_expired
    send(client,event())
    with Session(app.state.engine) as db:
        row=db.scalar(select(PaymentEvent));row.payload={'bad':True}
        with pytest.raises(ValueError):db.flush()
    with Session(app.state.engine) as db:
        row=db.scalar(select(PaymentEvent));assert row.expires_at<=db.get(PaymentConnection,connection['id']).expires_at
        db.delete(row)
        with pytest.raises(ValueError):db.flush()
    # The purge contract remains child-first across M6/M5 and all older tables.
    with Session(app.state.engine) as db:
        counts=purge_expired(db,now()-timedelta(days=1));assert counts['payment_events']==0

def test_provider_route_is_explicit_readonly_and_source_bounded(app,client,connection):
    import httpx
    send(client,event());settings=app.state.settings;settings.razorpay_test_api_enabled=True;settings.razorpay_test_key_id='rzp_test_Fictional';settings.razorpay_test_key_secret='fake'
    calls=[]
    def handler(request):
        calls.append(request);assert request.method=='GET'
        return httpx.Response(200,json={'items':[]} if '/refunds' in request.url.path else event()['payload']['payment']['entity'])
    app.state.payment_test_transport=httpx.MockTransport(handler)
    path='/payments/'+connection['id']+'/provider-check';r=post(client,path,{},key='provider-read');assert r.status_code==200,r.text;assert r.json()['provider_api_verified_for_requested_ids'];assert 'expires_at' in r.json()
    assert post(client,path,{},key='provider-read').json()==r.json();assert len(calls)==2

def test_cross_owner_and_expired_payment_records(app,client,connection):
    from backend.storage import Owner,purge_expired
    from backend.research_core import add
    with Session(app.state.engine) as db:
        other=Owner(email='other@example.test',password_hash='unused');db.add(other);db.flush();foreign=add(db,PaymentConnection,other,{'test_only':True},account_ref='acc_Other');foreign_id=foreign.id
        account=db.scalar(select(Owner).where(Owner.email=='owner@example.test'));conn=db.get(PaymentConnection,connection['id']);expired=add(db,PaymentEvent,account,normalize_event(event())|{'raw_sha256':'0'*64},[conn],connection_id=conn.id,event_ref='evt_Expired',expires_at=now()-timedelta(seconds=1));db.commit();expired_id=expired.id
    assert client.get('/api/v1/payments/'+foreign_id+'/ledger').status_code==404
    assert client.get('/api/v1/payments/'+connection['id']+'/ledger').json()['captured_minor']==0
    with Session(app.state.engine) as db:
        counts=purge_expired(db);assert counts['payment_events']==1;assert db.get(PaymentEvent,expired_id) is None
