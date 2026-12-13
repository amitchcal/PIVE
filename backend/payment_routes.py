"""Test-only Razorpay receipts. No payment/capture/refund creation or outbound calls."""
import hashlib,hmac,json,re
from datetime import datetime,timedelta
from typing import Literal
from fastapi import Request,Depends
from pydantic import BaseModel,ConfigDict,Field,StrictInt,field_validator
from sqlalchemy import select
from sqlalchemy.orm import Session
from backend.domain import now,utc
from backend.storage import Owner,dump
from backend.payment_storage import PaymentConnection,PaymentEvent,PaymentBinding,PaymentReconciliation
from backend.commercial_storage import Cohort,Experiment
from backend.research_core import add,get_owned,ResearchError,log

class Contract(BaseModel):
    model_config=ConfigDict(extra='forbid')
class Connect(Contract):
    account_ref:str=Field(pattern=r'^acc_[A-Za-z0-9]{1,80}$')
    test_mode_acknowledged:Literal[True]
class Bind(Contract):
    connection_id:str
    cohort_id:str
    payment_ref:str=Field(pattern=r'^pay_[A-Za-z0-9]{1,80}$')
    buyer_ref:str=Field(pattern=r'^ref_[a-f0-9]{64}$')
    order_ref:str=Field(pattern=r'^[A-Za-z0-9_-]{1,100}$')
class StatementPayment(Contract):
    payment_ref:str=Field(pattern=r'^pay_[A-Za-z0-9]{1,80}$')
    amount:StrictInt=Field(gt=0,le=10**12)
    currency:Literal['INR']
class StatementRefund(Contract):
    refund_ref:str=Field(pattern=r'^rfnd_[A-Za-z0-9]{1,80}$')
    payment_ref:str=Field(pattern=r'^pay_[A-Za-z0-9]{1,80}$')
    amount:StrictInt=Field(gt=0,le=10**12)
    currency:Literal['INR']
class Reconcile(Contract):
    cutoff_at:datetime
    statement_ref:str=Field(min_length=3,max_length=150,pattern=r'^[A-Za-z0-9_:/.-]+$')
    source_checked:Literal[True]
    complete_through_cutoff:Literal[True]
    payments:list[StatementPayment]=Field(max_length=5000)
    refunds:list[StatementRefund]=Field(max_length=10000)
    @field_validator('cutoff_at')
    @classmethod
    def cutoff(cls,v):
        if v.tzinfo is None or v>now():raise ValueError('Past timezone-aware cutoff required')
        return v

def reference(value,prefix):
    if not isinstance(value,str) or not re.fullmatch(prefix+r'_[A-Za-z0-9]{1,80}',value):raise ResearchError('INVALID_PROVIDER_REFERENCE',422)
    return value

def normalize_event(body):
    if not isinstance(body,dict) or body.get('entity')!='event':raise ResearchError('INVALID_EVENT_ENVELOPE',422)
    reference(body.get('account_id'),'acc')
    kind=body.get('event');payload=body.get('payload')
    if kind not in {'payment.captured','refund.processed','refund.created','refund.failed','payment.authorized','payment.failed'}:raise ResearchError('UNSUPPORTED_PAYMENT_EVENT',422)
    key='refund' if kind.startswith('refund.') else 'payment'
    try:e=payload[key]['entity']
    except (KeyError,TypeError):raise ResearchError('INVALID_EVENT_ENTITY',422)
    if not isinstance(e,dict) or e.get('entity')!=key:raise ResearchError('INVALID_EVENT_ENTITY',422)
    entity_ref=reference(e.get('id'),'rfnd' if key=='refund' else 'pay')
    payment_ref=reference(e.get('payment_id'),'pay') if key=='refund' else entity_ref
    amount=e.get('amount')
    if type(amount) is not int or not 0<amount<=10**12 or e.get('currency')!='INR':raise ResearchError('TEST_LEDGER_REQUIRES_POSITIVE_INR_MINOR_UNITS',422)
    expected='pending' if kind=='refund.created' else kind.split('.')[1]
    if e.get('status')!=expected:raise ResearchError('EVENT_STATUS_MISMATCH',422)
    if kind=='payment.captured' and e.get('captured') is not True:raise ResearchError('CAPTURE_CONFIRMATION_REQUIRED',422)
    timestamp=body.get('created_at')
    if type(timestamp) is not int:raise ResearchError('INVALID_EVENT_TIME',422)
    try:at=datetime.fromtimestamp(timestamp,now().tzinfo)
    except (ValueError,OverflowError,OSError):raise ResearchError('INVALID_EVENT_TIME',422)
    if at>now()+timedelta(minutes=5) or at+timedelta(days=90)<=now():raise ResearchError('EVENT_TIME_OUTSIDE_RETENTION_OR_FUTURE',422)
    # Never persist raw provider payloads, contact details, notes, signatures or secrets.
    return {'kind':kind,'entity_ref':entity_ref,'payment_ref':payment_ref,'amount':amount,'currency':'INR','occurred_at':at.isoformat(),'test_only':True}

def ledger(rows,bindings,cutoff):
    payments={};refunds={};blockers=[];ignored=[]
    for r in rows:
        p=r.payload
        if utc(datetime.fromisoformat(p['occurred_at']))>cutoff:continue
        kind=p['kind'];key=p['entity_ref'];target=payments if kind=='payment.captured' else refunds if kind=='refund.processed' else None
        if target is None:ignored.append(r.id);continue
        fact={k:p[k] for k in ['payment_ref','amount','currency']}
        if key in target and target[key]!=fact:blockers.append('CONFLICTING_ENTITY:'+key)
        else:target[key]=fact
    refund_totals={}
    for key,r in refunds.items():
        refund_totals[r['payment_ref']]=refund_totals.get(r['payment_ref'],0)+r['amount']
        if r['payment_ref'] not in payments:blockers.append('ORPHAN_REFUND:'+key)
    for key,amount in refund_totals.items():
        if key in payments and amount>payments[key]['amount']:blockers.append('OVER_REFUND:'+key)
    mapping={r.payment_ref:r.payload for r in bindings}
    unmatched=[key for key in payments if key not in mapping]
    captured=sum(p['amount'] for p in payments.values());refunded=sum(p['amount'] for p in refunds.values())
    return {'test_only':True,'currency':'INR','captured_minor':captured,'processed_refunds_minor':refunded,'net_cash_minor':captured-refunded,'payments':payments,'refunds':refunds,'unmatched_payment_refs':unmatched,'blockers':sorted(set(blockers)),'ignored_nonfinancial_event_ids':ignored,'not_commercial_evidence':True,'net_cash_is_not_tax_adjusted_revenue':True}

def install_payments(app,settings,db_session,owner,mutation):
    dep=Depends(db_session,scope='function')
    def configured():return settings.razorpay_test_enabled and len(settings.razorpay_test_secret)>=32 and bool(re.fullmatch(r'acc_[A-Za-z0-9]{1,80}',settings.razorpay_test_account))
    def rows(db,account,connection):return db.scalars(select(PaymentEvent).where(PaymentEvent.owner_id==account.id,PaymentEvent.connection_id==connection.id,PaymentEvent.expires_at>now()).order_by(PaymentEvent.created_at,PaymentEvent.id)).all()
    def bindings(db,account,connection):return db.scalars(select(PaymentBinding).where(PaymentBinding.owner_id==account.id,PaymentBinding.connection_id==connection.id,PaymentBinding.expires_at>now())).all()
    @app.get('/api/v1/payments/status')
    def status(account=Depends(owner)):
        return {'mode':'test_only','configured':configured(),'live_enabled':False,'outbound_api_enabled':settings.razorpay_test_api_enabled,'payment_creation_enabled':False,'provider_sandbox_verified':False,'raw_payload_storage':False}
    @app.post('/api/v1/payments/connections')
    def connect(body:Connect,request:Request,account=Depends(owner),db:Session=dep):
        def op():
            db.scalar(select(Owner).where(Owner.id==account.id).with_for_update())
            if not configured():raise ResearchError('RAZORPAY_TEST_CALLBACK_DISABLED',503)
            if body.account_ref!=settings.razorpay_test_account:raise ResearchError('TEST_ACCOUNT_NOT_CONFIGURED',422)
            if db.scalar(select(PaymentConnection).where(PaymentConnection.account_ref==body.account_ref)):raise ResearchError('ACCOUNT_ALREADY_BOUND',409)
            row=add(db,PaymentConnection,account,{'test_only':True,'test_mode_acknowledged':True},account_ref=body.account_ref);log(db,account,'payment.test_connection',row)
            return dump(row)|{'account_ref':row.account_ref}
        return mutation(request,db,account,body.model_dump(mode='json'),op)
    @app.get('/api/v1/payments/connections')
    def connections(account=Depends(owner),db:Session=dep):
        return {'items':[dump(r)|{'account_ref':r.account_ref} for r in db.scalars(select(PaymentConnection).where(PaymentConnection.owner_id==account.id,PaymentConnection.expires_at>now())).all()]}
    @app.post('/api/v1/webhooks/razorpay')
    async def webhook(request:Request,db:Session=dep):
        if not configured():raise ResearchError('RAZORPAY_TEST_CALLBACK_DISABLED',503)
        raw=bytearray()
        async for chunk in request.stream():
            raw.extend(chunk)
            if len(raw)>256*1024:raise ResearchError('PAYMENT_EVENT_TOO_LARGE',413)
        signature=request.headers.get('x-razorpay-signature','')
        expected=hmac.new(settings.razorpay_test_secret.encode(),bytes(raw),hashlib.sha256).hexdigest()
        if not re.fullmatch('[a-fA-F0-9]{64}',signature) or not hmac.compare_digest(signature.lower(),expected):raise ResearchError('INVALID_PAYMENT_SIGNATURE',401)
        event_ref=request.headers.get('x-razorpay-event-id','')
        if not re.fullmatch(r'[A-Za-z0-9_-]{1,150}',event_ref):raise ResearchError('EVENT_ID_REQUIRED',422)
        try:body=json.loads(raw)
        except (ValueError,UnicodeError):raise ResearchError('INVALID_PAYMENT_JSON',422)
        p=normalize_event(body)
        if body['account_id']!=settings.razorpay_test_account:raise ResearchError('PAYMENT_ACCOUNT_MISMATCH',403)
        connection=db.scalar(select(PaymentConnection).where(PaymentConnection.account_ref==body['account_id'],PaymentConnection.expires_at>now()))
        if not connection:raise ResearchError('TEST_ACCOUNT_NOT_BOUND',503)
        account=db.scalar(select(Owner).where(Owner.id==connection.owner_id,Owner.expires_at>now()).with_for_update())
        if not account:raise ResearchError('OWNER_EXPIRED',503)
        checksum=hashlib.sha256(raw).hexdigest()
        prior=db.scalar(select(PaymentEvent).where(PaymentEvent.connection_id==connection.id,PaymentEvent.event_ref==event_ref))
        if prior:
            if prior.payload['raw_sha256']!=checksum:raise ResearchError('EVENT_ID_PAYLOAD_CONFLICT',409)
            return {'accepted':True,'duplicate':True,'test_only':True}
        parents=[connection]
        mapping=db.scalar(select(PaymentBinding).where(PaymentBinding.connection_id==connection.id,PaymentBinding.payment_ref==p['payment_ref'],PaymentBinding.expires_at>now()))
        if mapping:parents.append(mapping)
        add(db,PaymentEvent,account,p|{'raw_sha256':checksum},parents,connection_id=connection.id,event_ref=event_ref,expires_at=datetime.fromisoformat(p['occurred_at'])+timedelta(days=90))
        return {'accepted':True,'duplicate':False,'test_only':True}
    @app.post('/api/v1/payments/bindings')
    def bind(body:Bind,request:Request,account=Depends(owner),db:Session=dep):
        def op():
            db.scalar(select(Owner).where(Owner.id==account.id).with_for_update());connection=get_owned(db,PaymentConnection,body.connection_id,account);cohort=get_owned(db,Cohort,body.cohort_id,account);experiment=get_owned(db,Experiment,cohort.experiment_id,account)
            if not experiment.payload['fixture']:raise ResearchError('TEST_PAYMENT_REQUIRES_FIXTURE_COHORT',422)
            if db.scalar(select(PaymentBinding).where(PaymentBinding.connection_id==connection.id,PaymentBinding.payment_ref==body.payment_ref)):raise ResearchError('PAYMENT_ALREADY_BOUND',409)
            parents=[connection,cohort]+[r for r in rows(db,account,connection) if r.payload['payment_ref']==body.payment_ref]
            row=add(db,PaymentBinding,account,body.model_dump()|{'test_only':True},parents,connection_id=connection.id,cohort_id=cohort.id,payment_ref=body.payment_ref);return dump(row)
        return mutation(request,db,account,body.model_dump(),op)
    @app.get('/api/v1/payments/{id}/ledger')
    def current(id:str,account=Depends(owner),db:Session=dep):
        connection=get_owned(db,PaymentConnection,id,account);events=rows(db,account,connection);maps=bindings(db,account,connection)
        return ledger(events,maps,now())|{'event_ids':[r.id for r in events],'bindings':[dump(r) for r in maps]}
    @app.post('/api/v1/payments/{id}/reconciliations')
    def reconcile(id:str,body:Reconcile,request:Request,account=Depends(owner),db:Session=dep):
        def op():
            db.scalar(select(Owner).where(Owner.id==account.id).with_for_update());connection=get_owned(db,PaymentConnection,id,account);events=rows(db,account,connection);maps=bindings(db,account,connection);result=ledger(events,maps,utc(body.cutoff_at));blockers=list(result['blockers'])
            payments={r.payment_ref:{'payment_ref':r.payment_ref,'amount':r.amount,'currency':r.currency} for r in body.payments};refunds={r.refund_ref:{'payment_ref':r.payment_ref,'amount':r.amount,'currency':r.currency} for r in body.refunds}
            if len(payments)!=len(body.payments) or len(refunds)!=len(body.refunds):raise ResearchError('DUPLICATE_STATEMENT_ENTITY',422)
            if payments!=result['payments']:blockers.append('CAPTURE_STATEMENT_MISMATCH')
            if refunds!=result['refunds']:blockers.append('REFUND_STATEMENT_MISMATCH')
            if result['unmatched_payment_refs']:blockers.append('UNMATCHED_PAYMENTS')
            value=body.model_dump(mode='json')|{'ledger':result,'blockers':sorted(set(blockers)),'reconciled':not blockers,'test_only':True,'not_commercial_evidence':True,'provider_api_verified':False,'source_event_ids':[r.id for r in events],'source_binding_ids':[r.id for r in maps]}
            row=add(db,PaymentReconciliation,account,value,[connection,*events,*maps],connection_id=connection.id);log(db,account,'payment.test_reconciliation',row);return dump(row)
        return mutation(request,db,account,body.model_dump(mode='json'),op)
    @app.get('/api/v1/payments/{id}/reconciliations')
    def history(id:str,account=Depends(owner),db:Session=dep):
        connection=get_owned(db,PaymentConnection,id,account);events=rows(db,account,connection);maps=bindings(db,account,connection)
        result=[]
        for r in db.scalars(select(PaymentReconciliation).where(PaymentReconciliation.connection_id==connection.id,PaymentReconciliation.owner_id==account.id,PaymentReconciliation.expires_at>now()).order_by(PaymentReconciliation.created_at.desc(),PaymentReconciliation.id.desc()).limit(100)):
            current=set(r.payload['source_event_ids'])=={x.id for x in events} and set(r.payload['source_binding_ids'])=={x.id for x in maps}
            result.append(dump(r)|{'source_current':current})
        return {'items':result,'limit':100}

    @app.post('/api/v1/payments/{id}/provider-check')
    def provider_check(id:str,request:Request,account=Depends(owner),db:Session=dep):
        def op():
            connection=get_owned(db,PaymentConnection,id,account)
            if not settings.razorpay_test_api_enabled or connection.account_ref!=settings.razorpay_test_account:raise ResearchError('TEST_PROVIDER_API_DISABLED',503)
            refs=sorted({r.payload['payment_ref'] for r in rows(db,account,connection)})
            if not refs or len(refs)>100:raise ResearchError('TEST_PROVIDER_READ_REQUIRES_1_TO_100_RETAINED_PAYMENTS',422)
            from backend.payment_provider import fetch_test_entities
            result=fetch_test_entities(settings.razorpay_test_key_id,settings.razorpay_test_key_secret,refs,getattr(app.state,'payment_test_transport',None))
            result['checked_at']=now().isoformat()
            result['expires_at']=min([utc(connection.expires_at)]+[utc(r.expires_at) for r in rows(db,account,connection)]).isoformat()
            return result
        return mutation(request,db,account,{},op)
