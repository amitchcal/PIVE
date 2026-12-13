from datetime import datetime,timedelta
from typing import Literal
from fastapi import Depends,Request
from pydantic import BaseModel,ConfigDict,Field
from sqlalchemy import select,func
from sqlalchemy.orm import Session
from backend.domain import now,utc,digest,RULE_VERSION,RULE_SHA256
from backend.storage import Owner,Offer,Score,dump
from backend.commercial_storage import Experiment,Cohort,AnalyticsSnapshot,CommercialRecord
from backend.calibration_storage import CalibrationForecast,CalibrationOutcome,CalibrationReport
from backend.research_core import add,get_owned,log,ResearchError
from backend.commercial_routes import state
from backend.calibration_math import VERSION,rank_patterns

class Input(BaseModel):model_config=ConfigDict(extra='forbid')
class ForecastInput(Input):
    score_id:str
    experiment_id:str
    reason:str=Field(min_length=10,max_length=2000)
class OutcomeInput(Input):
    forecast_id:str
    snapshot_id:str
    horizon_days:Literal[30,60,90]
    original_sources_checked:Literal[True]
    reason:str=Field(min_length=10,max_length=2000)
class ReportInput(Input):
    offer_id:str
    forecast_ids:list[str]=Field(min_length=1,max_length=200)
    horizon_days:Literal[30,60,90]
    reason:str=Field(min_length=10,max_length=2000)

def horizon(f,days,at=None):
    at=at or now();base=utc(datetime.fromisoformat(f.payload['forecast_at']))+timedelta(days=days)
    due=base.replace(second=0,microsecond=0)+(timedelta(minutes=1) if base.second or base.microsecond else timedelta())
    status='UNAVAILABLE_DUE_TO_RETENTION' if due>=utc(f.expires_at) else 'NOT_DUE' if at<due else 'DUE'
    return {'days':days,'due_at':due.isoformat(),'status':status,'history_notice':'Expired/deleted source history is unavailable and is never reconstructed.'}

def group_key(f,snapshot):
    p=snapshot.payload['plan'];keys=['product_type','budget_minor','allowable_acquisition_minor','stop_rule','refund_terms','min_visitors','min_accounts','min_discoveries','min_proposals','min_buyers','refund_window_days','acquisition_unit','eligible_payment_policy','attribution_policy','fx_policy']
    return digest({'offer_id':f.offer_id,'rule_version':f.payload['rule_version'],'rule_sha256':f.payload['rule_sha256'],'analytics_version':snapshot.payload['analytics_version'],'analytics_sha256':snapshot.payload['analytics_sha256'],'duration_seconds':(datetime.fromisoformat(p['ends_at'])-datetime.fromisoformat(p['starts_at'])).total_seconds(),'policies':{k:p.get(k) for k in keys},'cost_basis':snapshot.payload['metrics']['cost_basis']})

def outcome_sources(db,account,f,outcome):
    s=get_owned(db,AnalyticsSnapshot,outcome.snapshot_id,account);due=utc(datetime.fromisoformat(outcome.payload['due_at']))
    for rid in s.payload['record_ids']:get_owned(db,CommercialRecord,rid,account)
    all_sources=db.scalars(select(CommercialRecord).where(CommercialRecord.owner_id==account.id,CommercialRecord.cohort_id==s.cohort_id,CommercialRecord.expires_at>now(),CommercialRecord.created_at>s.created_at)).all()
    if any(utc(datetime.fromisoformat(r.payload['occurred_at']))<=due for r in all_sources):raise ResearchError('HORIZON_SOURCE_CHANGED_RECONCILE_AND_RESTATE',409)
    candidates=db.scalars(select(AnalyticsSnapshot).where(AnalyticsSnapshot.owner_id==account.id,AnalyticsSnapshot.cohort_id==s.cohort_id,AnalyticsSnapshot.expires_at>now()).order_by(AnalyticsSnapshot.created_at.desc(),AnalyticsSnapshot.id.desc())).all()
    latest=next((r for r in candidates if utc(datetime.fromisoformat(r.payload['reconciliation']['cutoff_at']))==due),None)
    if not latest or latest.id!=s.id:raise ResearchError('HORIZON_RECONCILIATION_SUPERSEDED',409)
    return s

def install_calibration(app,db_session,owner,mutation,page):
    dep=Depends(db_session,scope='function')
    def forecast(db,account,id):
        try:return get_owned(db,CalibrationForecast,id,account)
        except ResearchError:raise ResearchError('HISTORY_UNAVAILABLE_OR_EXPIRED',404)
    def forecast_view(f):return dump(f)|{'horizons':[horizon(f,n) for n in [30,60,90]]}
    def latest_outcome(db,account,f,days):
        return next((r for r in db.scalars(select(CalibrationOutcome).where(CalibrationOutcome.forecast_id==f.id,CalibrationOutcome.owner_id==account.id,CalibrationOutcome.expires_at>now()).order_by(CalibrationOutcome.created_at.desc(),CalibrationOutcome.id.desc())) if r.payload['horizon_days']==days),None)
    @app.post('/api/v1/calibration/forecasts')
    def create(body:ForecastInput,request:Request,account=Depends(owner),db:Session=dep):
        def op():
            db.scalar(select(Owner).where(Owner.id==account.id).with_for_update());s=get_owned(db,Score,body.score_id,account);e=get_owned(db,Experiment,body.experiment_id,account)
            if s.offer_id!=e.offer_id:raise ResearchError('FORECAST_OFFER_VERSION_MISMATCH',422)
            if db.scalar(select(CalibrationForecast).where(CalibrationForecast.experiment_id==e.id)):raise ResearchError('EXPERIMENT_FORECAST_ALREADY_FROZEN',409)
            if e.payload['rule_version']!=s.payload['rule_version'] or e.payload['rule_sha256']!=RULE_SHA256:raise ResearchError('FROZEN_RULE_VERSION_MISMATCH',422)
            fixture=e.payload['fixture']
            if not fixture:
                if state(db,e)!='authorized' or now()>=utc(datetime.fromisoformat(e.payload['starts_at'])):raise ResearchError('FORECAST_MUST_PRECEDE_AUTHORIZED_REAL_COLLECTION',422)
                if 'fictional' in str(s.payload['input_snapshot']['offer']['name']).lower():raise ResearchError('FICTIONAL_SCORE_NOT_REAL_FORECAST',422)
            c=db.scalar(select(Cohort).where(Cohort.experiment_id==e.id,Cohort.owner_id==account.id,Cohort.expires_at>now()))
            if not c:raise ResearchError('COHORT_UNAVAILABLE',404)
            payload={'forecast_at':now().isoformat(),'score_created_at':utc(s.created_at).isoformat(),'score_input_sha256':s.payload['input_sha256'],'pcvi':s.payload['pcvi'],'eci':s.payload['eci'],'recommendation':s.payload['recommendation'],'rule_version':s.payload['rule_version'],'rule_sha256':RULE_SHA256,'cohort_id':c.id,'fixture':fixture,'reason':body.reason,'forecast_is_not_sales_probability':True}
            row=add(db,CalibrationForecast,account,payload,[s,e,c],offer_id=s.offer_id,score_id=s.id,experiment_id=e.id);log(db,account,'calibration.forecast_frozen',row);return forecast_view(row)
        return mutation(request,db,account,body.model_dump(),op)
    @app.get('/api/v1/calibration/forecasts')
    def forecasts(offer_id:str,limit:int=25,cursor:str|None=None,account=Depends(owner),db:Session=dep):
        get_owned(db,Offer,offer_id,account);result=page(db,CalibrationForecast,account,limit,cursor,offer_id);result['items']=[forecast_view(db.get(CalibrationForecast,r['id'])) for r in result['items']];result['history_notice']='Only retained history is shown. Missing or deleted forecasts cannot be reconstructed.';return result
    @app.get('/api/v1/calibration/forecasts/{id}')
    def get_forecast(id:str,account=Depends(owner),db:Session=dep):return forecast_view(forecast(db,account,id))
    @app.post('/api/v1/calibration/outcomes')
    def outcome(body:OutcomeInput,request:Request,account=Depends(owner),db:Session=dep):
        def op():
            db.scalar(select(Owner).where(Owner.id==account.id).with_for_update());f=forecast(db,account,body.forecast_id);window=horizon(f,body.horizon_days)
            if window['status']!='DUE':raise ResearchError(window['status'],422)
            s=get_owned(db,AnalyticsSnapshot,body.snapshot_id,account);e=get_owned(db,Experiment,f.experiment_id,account)
            if s.offer_id!=f.offer_id or s.cohort_id!=f.payload['cohort_id']:raise ResearchError('OUTCOME_FORECAST_COHORT_MISMATCH',422)
            if utc(datetime.fromisoformat(s.payload['reconciliation']['cutoff_at']))!=utc(datetime.fromisoformat(window['due_at'])):raise ResearchError('OUTCOME_REQUIRES_EXACT_HORIZON_CUTOFF',422)
            if not s.payload['reconciled'] or not s.payload['metrics']['costs_documented'] or s.payload['metrics']['contribution_minor'] is None or not s.payload['metrics']['sample_sufficient']:raise ResearchError('COMPLETED_RECONCILED_EXPOSED_OUTCOME_REQUIRED',422)
            if state(db,e)!='completed':raise ResearchError('COMPLETED_EXPERIMENT_REQUIRED',422)
            if bool(s.payload['fixture'])!=bool(f.payload['fixture']):raise ResearchError('TEST_REAL_MODE_MISMATCH',422)
            for rid in s.payload['record_ids']:get_owned(db,CommercialRecord,rid,account)
            old=latest_outcome(db,account,f,body.horizon_days)
            if old and old.snapshot_id==s.id:raise ResearchError('OUTCOME_ALREADY_RECORDED',409)
            m=s.payload['metrics'];payload={'horizon_days':body.horizon_days,'due_at':window['due_at'],'fixture':f.payload['fixture'],'reason':body.reason,'outcome':s.payload['outcome'],'net_revenue_minor':m['net_revenue_minor'],'contribution_minor':m['contribution_minor'],'acquisition_minor':m['acquisition_minor'],'costs_by_category':m['costs_by_category'],'independent_buyers':m['independent_net_paid_buyers'],'group_key':group_key(f,s),'supersedes_id':old.id if old else None}
            row=add(db,CalibrationOutcome,account,payload,[f,s,*([old] if old else [])],forecast_id=f.id,snapshot_id=s.id);outcome_sources(db,account,f,row);log(db,account,'calibration.outcome_recorded',row);return dump(row)
        return mutation(request,db,account,body.model_dump(),op)
    @app.get('/api/v1/calibration/outcomes')
    def outcomes(forecast_id:str,account=Depends(owner),db:Session=dep):
        f=forecast(db,account,forecast_id);rows=db.scalars(select(CalibrationOutcome).where(CalibrationOutcome.forecast_id==f.id,CalibrationOutcome.owner_id==account.id,CalibrationOutcome.expires_at>now()).order_by(CalibrationOutcome.created_at.desc(),CalibrationOutcome.id.desc()).limit(100)).all();result=[]
        for row in rows:
            try:outcome_sources(db,account,f,row);status='CURRENT'
            except ResearchError as error:status=error.code
            result.append(dump(row)|{'source_status':status})
        return {'items':result,'limit':100}
    @app.post('/api/v1/calibration/reports')
    def report(body:ReportInput,request:Request,account=Depends(owner),db:Session=dep):
        def op():
            db.scalar(select(Owner).where(Owner.id==account.id).with_for_update());offer=get_owned(db,Offer,body.offer_id,account)
            if len(set(body.forecast_ids))!=len(body.forecast_ids):raise ResearchError('DISTINCT_FORECASTS_REQUIRED',422)
            parents=[offer];rows=[];groups={};buyers={}
            for id in body.forecast_ids:
                f=forecast(db,account,id)
                if f.offer_id!=offer.id:raise ResearchError('REPORT_REQUIRES_ONE_OFFER_VERSION',422)
                get_owned(db,Score,f.score_id,account);get_owned(db,Experiment,f.experiment_id,account);parents.append(f);window=horizon(f,body.horizon_days);o=latest_outcome(db,account,f,body.horizon_days)
                row={'forecast_id':f.id,'score_id':f.score_id,'forecast_at':f.payload['forecast_at'],'pcvi':f.payload['pcvi'],'eci':f.payload['eci'],'recommendation':f.payload['recommendation'],'fixture':f.payload['fixture'],'horizon':window,'outcome_id':None,'status':window['status'] if not o else 'RECORDED'}
                if o:
                    parents.append(o);s=outcome_sources(db,account,f,o);parents.append(s);row.update(outcome_id=o.id,snapshot_id=s.id,cohort_id=s.cohort_id,outcome=o.payload['outcome'],net_revenue_minor=o.payload['net_revenue_minor'],contribution_minor=o.payload['contribution_minor'],acquisition_minor=o.payload['acquisition_minor'],group_key=o.payload['group_key']);buyers[f.id]=set(s.payload['metrics']['net_buyer_refs'])
                    if not f.payload['fixture']:groups.setdefault(row['group_key'],[]).append(row)
                rows.append(row)
            analyses=[]
            for key,items in groups.items():
                overlap={a['forecast_id'] for a in items for b in items if a!=b and buyers[a['forecast_id']]&buyers[b['forecast_id']]};valid=[r for r in items if r['forecast_id'] not in overlap];analyses.append({'group_key':key,'overlapping_buyer_forecasts_excluded':sorted(overlap),'analysis':rank_patterns(valid)})
            if not analyses:analyses=[{'group_key':None,'analysis':rank_patterns([])}]
            for expired in db.scalars(select(CalibrationReport).where(CalibrationReport.owner_id==account.id,CalibrationReport.offer_id==offer.id,CalibrationReport.expires_at<=now())).all():db.delete(expired)
            db.flush()
            version=(db.scalar(select(func.max(CalibrationReport.version)).where(CalibrationReport.owner_id==account.id,CalibrationReport.offer_id==offer.id)) or 0)+1
            payload={'report_version':VERSION,'horizon_days':body.horizon_days,'reason':body.reason,'rows':rows,'groups':analyses,'fixture_rows_excluded_from_analysis':sum(r['fixture'] for r in rows),'analysis_is_not_predictive':True,'commercialization_status':'OWNER_REVIEW_REQUIRED; real M4/M5/provider/Hostinger acceptance not inferred','score_weights_or_thresholds_changed':False,'forecast_ids':body.forecast_ids,'outcome_ids':[r['outcome_id'] for r in rows if r['outcome_id']],'history_notice':'All report copies inherit earliest source expiry. Deleted history is unavailable; no permanent aggregates.'}
            row=add(db,CalibrationReport,account,payload,parents,offer_id=offer.id,version=version);log(db,account,'calibration.report_frozen',row);return dump(row)
        return mutation(request,db,account,body.model_dump(),op)
    def report_view(db,account,row):
        statuses=[]
        for id in row.payload['forecast_ids']:
            f=forecast(db,account,id);get_owned(db,Score,f.score_id,account)
            oid=next((r['outcome_id'] for r in row.payload['rows'] if r['forecast_id']==id),None)
            if oid:
                o=get_owned(db,CalibrationOutcome,oid,account)
                try:outcome_sources(db,account,f,o);status='CURRENT' if latest_outcome(db,account,f,o.payload['horizon_days']).id==o.id else 'NEW_OUTCOME_VERSION_AVAILABLE'
                except ResearchError as error:status=error.code
                statuses.append({'forecast_id':id,'source_status':status})
            else:
                newer=latest_outcome(db,account,f,row.payload['horizon_days'])
                original=next(r['horizon']['status'] for r in row.payload['rows'] if r['forecast_id']==id)
                status='NEW_OUTCOME_AVAILABLE' if newer else 'HORIZON_STATUS_CHANGED' if horizon(f,row.payload['horizon_days'])['status']!=original else 'CURRENT'
                statuses.append({'forecast_id':id,'source_status':status})
        return dump(row)|{'current_source_checks':statuses,'export_notice':'Delete external copies at expires_at; no expiry reset.'}
    @app.get('/api/v1/calibration/reports')
    def reports(offer_id:str,limit:int=25,cursor:str|None=None,account=Depends(owner),db:Session=dep):
        get_owned(db,Offer,offer_id,account);result=page(db,CalibrationReport,account,limit,cursor,offer_id);result['items']=[report_view(db,account,db.get(CalibrationReport,r['id'])) for r in result['items']];return result
    @app.get('/api/v1/calibration/reports/{id}')
    def read_report(id:str,account=Depends(owner),db:Session=dep):return report_view(db,account,get_owned(db,CalibrationReport,id,account))

    return {'report_view':report_view}
