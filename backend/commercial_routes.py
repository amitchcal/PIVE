import json,hashlib,csv,io
from datetime import datetime,timedelta
from fastapi import Depends,Request,UploadFile,File,Form
from sqlalchemy import select,func
from sqlalchemy.orm import Session
from pydantic import ValidationError
from backend.domain import now,utc,RULE_VERSION,RULE_SHA256,EvidenceInput,digest
from backend.storage import Owner,Offer,Score,Evidence,Review,Audit,dump
from backend.commercial_storage import Experiment,Cohort,ExperimentEvent,CommercialImport,CommercialRecord,AnalyticsSnapshot
from backend.commercial_contracts import ExperimentInput,ActionInput,CommercialRow,ReconcileInput,PromoteCommercial,RepeatInput
from backend.commercial_math import normalize,analyze,ACQUISITION,ANALYTICS_VERSION,ANALYTICS_SHA256
from backend.research_core import add,log,get_owned,ResearchError
from backend.methodology_audit import audit_snapshot,AuditError

def health():return [{'provider':p,'status':'unavailable','live_enabled':False,'manual_import_available':True,'note':'No credentials or live account test; browser/CRM purchase events are not processor proof'} for p in ['GA4','Google Ads insights','Meta insights','FlexiFunnels','CRM']]
def latest_event(db,experiment):return db.scalar(select(ExperimentEvent).where(ExperimentEvent.experiment_id==experiment.id,ExperimentEvent.expires_at>now()).order_by(ExperimentEvent.created_at.desc(),ExperimentEvent.id.desc()))
def state(db,experiment):
    last=latest_event(db,experiment);return {'authorize':'authorized','start':'running','stop':'stopped','complete':'completed'}.get(last.payload['action'],'draft') if last else 'draft'
def experiment_view(db,experiment):
    cohort=db.scalar(select(Cohort).where(Cohort.experiment_id==experiment.id,Cohort.expires_at>now()))
    return dump(experiment)|{'state':state(db,experiment),'cohort_id':cohort.id if cohort else None}
def active_records(rows,cutoff):
    selected=[r for r in rows if utc(datetime.fromisoformat(r.payload['occurred_at']))<=cutoff]
    superseded={r.payload.get('supersedes_id') for r in selected if r.payload.get('supersedes_id')}
    return [r for r in selected if r.id not in superseded]

def commercial_source_current(db,account,payload):
    ref=payload.get('source_ref','')
    if ref.startswith('record:analytics:'):ids=[ref.removeprefix('record:analytics:')]
    elif ref.startswith('record:repeatability:'):ids=ref.removeprefix('record:repeatability:').split(':')
    else:return
    for id in ids:
        row=get_owned(db,AnalyticsSnapshot,id,account)
        if row.payload.get('fixture') or not row.payload.get('reconciled'):raise ResearchError('COMMERCIAL_SOURCE_NOT_RECONCILED_REAL_EVIDENCE',409)
        newest=db.scalar(select(AnalyticsSnapshot).where(AnalyticsSnapshot.cohort_id==row.cohort_id,AnalyticsSnapshot.owner_id==account.id,AnalyticsSnapshot.expires_at>now()).order_by(AnalyticsSnapshot.created_at.desc(),AnalyticsSnapshot.id.desc()))
        changed=db.scalar(select(CommercialRecord.id).where(CommercialRecord.cohort_id==row.cohort_id,CommercialRecord.owner_id==account.id,CommercialRecord.expires_at>now(),CommercialRecord.created_at>row.created_at).limit(1))
        if newest.id!=row.id or changed:raise ResearchError('COHORT_CHANGED_RECONCILE_AND_REVIEW_NEW_EVIDENCE_BEFORE_DECISION',409)
        for rid in row.payload['record_ids']:get_owned(db,CommercialRecord,rid,account)

def install_commercial(app,db_session,owner,mutation,page,add_evidence):
    dep=Depends(db_session,scope='function')
    def cohort_plan(db,account,id):
        c=get_owned(db,Cohort,id,account);e=get_owned(db,Experiment,c.experiment_id,account)
        return c,e,e.payload|{'cohort_id':c.id}
    def all_rows(db,account,cohort):return db.scalars(select(CommercialRecord).where(CommercialRecord.owner_id==account.id,CommercialRecord.cohort_id==cohort.id,CommercialRecord.expires_at>now()).order_by(CommercialRecord.created_at,CommercialRecord.id)).all()
    def events(db,e):return db.scalars(select(ExperimentEvent).where(ExperimentEvent.experiment_id==e.id,ExperimentEvent.expires_at>now())).all()

    @app.get('/api/v1/commercial/connectors')
    def connectors(account=Depends(owner)):return {'items':health(),'live_enabled':False,'M4_real_idea_acceptance':'not inferred from technical M5 authorization'}

    @app.post('/api/v1/experiments')
    def create(body:ExperimentInput,request:Request,account=Depends(owner),db:Session=dep):
        def op():
            offer=get_owned(db,Offer,body.offer_id,account);parents=[offer];b2b=offer.payload['product_type']=='b2b_service'
            if body.min_buyers<(2 if b2b else 5):raise ResearchError('BUYER_THRESHOLD_BELOW_BASELINE',422)
            if offer.payload['name'].startswith('FICTIONAL — ') and not body.fixture:raise ResearchError('FICTIONAL_OFFER_REQUIRES_EXPLICIT_FIXTURE_MODE',422)
            if body.ends_at+timedelta(days=body.refund_window_days)>=utc(offer.expires_at):raise ResearchError('WINDOW_AND_REFUND_PERIOD_MUST_FIT_SOURCE_RETENTION',422)
            if not body.fixture and utc(account.expires_at)<=body.ends_at:raise ResearchError('PLAN_EXCEEDS_ACCOUNT_RETENTION',422)
            if body.supersedes_id:
                old=get_owned(db,Experiment,body.supersedes_id,account)
                if old.offer_id!=offer.id:raise ResearchError('AMENDMENT_MUST_KEEP_EXPLICIT_OFFER_VERSION',422)
                parents.append(old)
            row=add(db,Experiment,account,body.model_dump(mode='json')|{'offer':offer.payload,'product_type':offer.payload['product_type'],'registered_at':now().isoformat(),'rule_version':RULE_VERSION,'rule_sha256':RULE_SHA256,'analytics_version':ANALYTICS_VERSION,'analytics_sha256':ANALYTICS_SHA256,'eligible_payment_policy':'captured_nonreservation_sales_only','attribution_policy':'exact_campaign_and_original_order_refunds','fx_policy':'original_booked_rate_refunds_half_up_paise','launches_ads':False},parents,offer_id=offer.id)
            cohort=add(db,Cohort,account,{'name':body.title,'fixture':body.fixture,'registered_at':now().isoformat()},[row],offer_id=offer.id,experiment_id=row.id)
            log(db,account,'experiment.preregistered',row);return experiment_view(db,row)
        return mutation(request,db,account,body.model_dump(mode='json'),op)

    @app.get('/api/v1/experiments')
    def experiments(offer_id:str,limit:int=25,cursor:str|None=None,account=Depends(owner),db:Session=dep):
        result=page(db,Experiment,account,limit,cursor,offer_id);result['items']=[experiment_view(db,db.get(Experiment,r['id'])) for r in result['items']];return result

    @app.post('/api/v1/experiments/{id}/events')
    def event(id:str,body:ActionInput,request:Request,account=Depends(owner),db:Session=dep):
        def op():
            db.scalar(select(Owner).where(Owner.id==account.id).with_for_update());e=get_owned(db,Experiment,id,account);s=state(db,e);p=e.payload;parents=[e]
            allowed={'authorize':{'draft'},'start':{'authorized'},'stop':{'authorized','running'},'complete':{'running','stopped'}}
            if s not in allowed[body.action]:raise ResearchError('EXPERIMENT_STATE_TRANSITION_NOT_ALLOWED')
            if body.action=='authorize':
                if not body.policy_acknowledged:raise ResearchError('PROSPECTIVE_PAYMENT_ATTRIBUTION_AND_COST_POLICY_ACK_REQUIRED',422)
                if not p['fixture']:
                    if not body.methodology_reviewed or len(set(body.methodology_score_ids))!=3:raise ResearchError('M4_THREE_REAL_SCORES_AND_OWNER_REPRODUCTION_REQUIRED',422)
                    cutoffs=set();ideas=set();offers=set()
                    for sid in body.methodology_score_ids:
                        score_row=get_owned(db,Score,sid,account)
                        try:audit=audit_snapshot(dump(score_row))
                        except (AuditError,KeyError,TypeError,ValueError):raise ResearchError('M4_SCORE_AUDIT_UNAVAILABLE_OR_MISMATCH',422)
                        snapshot=score_row.payload['input_snapshot'];off=get_owned(db,Offer,score_row.offer_id,account)
                        if audit['fixture_excluded_from_real_M4'] or not snapshot['evidence']:raise ResearchError('M4_REAL_REVIEWED_SOURCES_REQUIRED',422)
                        for item in snapshot['evidence']:
                            actual=get_owned(db,Evidence,item['id'],account)
                            review=db.scalar(select(Review).where(Review.evidence_id==actual.id,Review.expires_at>now()).order_by(Review.created_at.desc(),Review.id.desc()))
                            if not review or review.payload['action']!='approve':raise ResearchError('M4_SOURCE_REVIEW_CHANGED_REVIEW_METHOD_AGAIN',422)
                        cutoffs.add(snapshot['cutoff_at']);ideas.add(off.idea_id);offers.add(off.id);parents.append(score_row)
                    if len(ideas)!=3 or len(cutoffs)!=1 or e.offer_id not in offers:raise ResearchError('M4_COMPARISON_MUST_USE_THREE_IDEAS_COMMON_CUTOFF_AND_THIS_OFFER',422)
                    if not body.delivery_ready or not body.legal_ready:raise ResearchError('OWNER_DELIVERY_AND_LEGAL_READINESS_REQUIRED',422)
                    if now()>utc(datetime.fromisoformat(p['starts_at'])):raise ResearchError('AUTHORIZATION_MUST_PRECEDE_REAL_COLLECTION',422)
            if body.action=='start' and not p['fixture']:
                if not utc(datetime.fromisoformat(p['starts_at']))<=now()<=utc(datetime.fromisoformat(p['ends_at'])):raise ResearchError('OUTSIDE_AUTHORIZED_COLLECTION_WINDOW',422)
            row=add(db,ExperimentEvent,account,body.model_dump(mode='json')|{'owner_recorded_at':now().isoformat(),'fixture':p['fixture'],'automatic_launch':False},parents,experiment_id=e.id)
            log(db,account,'experiment.'+body.action,row);db.flush();return {'id':row.id,'experiment':experiment_view(db,e),'expires_at':utc(row.expires_at).isoformat()}
        return mutation(request,db,account,body.model_dump(mode='json'),op)

    @app.get('/api/v1/cohorts/{id}/records')
    def records(id:str,limit:int=25,cursor:str|None=None,account=Depends(owner),db:Session=dep):
        c,e,p=cohort_plan(db,account,id)
        # Generic owner pagination, narrowed by cohort before serialization.
        if not 1<=limit<=100:raise ResearchError('INVALID_PAGE_SIZE',422)
        stmt=select(CommercialRecord).where(CommercialRecord.cohort_id==c.id,CommercialRecord.owner_id==account.id,CommercialRecord.expires_at>now())
        if cursor:
            marker=get_owned(db,CommercialRecord,cursor,account)
            if marker.cohort_id!=c.id:raise ResearchError('CURSOR_COHORT_MISMATCH',422)
            from sqlalchemy import or_,and_
            stmt=stmt.where(or_(CommercialRecord.created_at>marker.created_at,and_(CommercialRecord.created_at==marker.created_at,CommercialRecord.id>marker.id)))
        rows=db.scalars(stmt.order_by(CommercialRecord.created_at,CommercialRecord.id).limit(limit+1)).all()
        return {'items':[dump(r) for r in rows[:limit]],'next_cursor':rows[limit-1].id if len(rows)>limit else None}

    @app.post('/api/v1/commercial/imports')
    async def preview(request:Request,cohort_id:str=Form(...),file:UploadFile=File(...),account=Depends(owner),db:Session=dep):
        c,e,p=cohort_plan(db,account,cohort_id);raw=bytearray()
        while chunk:=await file.read(65536):
            raw.extend(chunk)
            if len(raw)>10*1024*1024:raise ResearchError('COMMERCIAL_FILE_TOO_LARGE',413)
        try:
            text=bytes(raw).decode('utf-8-sig')
            if '\x00' in text:raise ValueError()
            suffix=(file.filename or '').lower().rsplit('.',1)[-1]
            if suffix=='json':parsed=json.loads(text)
            elif suffix=='csv':parsed=list(csv.DictReader(io.StringIO(text)))
            else:raise ValueError()
            if not isinstance(parsed,list) or not 1<=len(parsed)<=10000:raise ValueError()
        except (ValueError,UnicodeError,csv.Error):raise ResearchError('IMPORT_REQUIRES_UTF8_CSV_OR_JSON_1_TO_10000_ROWS',422)
        def op():
            valid=[];errors=[];seen=set();parents=[c]
            for n,row in enumerate(parsed,1):
                try:
                    row=dict(row)
                    if suffix=='csv':
                        row={k:v for k,v in row.items() if v!='' and v is not None}
                        for k in ['fx','visitor_refs','lead_refs','account_refs','discovery_refs','proposal_refs']:
                            if k in row:row[k]=json.loads(row[k])
                    obj=CommercialRow.model_validate(row);key=(obj.source_system,obj.event_ref)
                    if not p['fixture'] and (obj.source_ref.startswith('fixture:') or obj.fx and obj.fx.source_ref.startswith('fixture:')):raise ValueError('Fictional source cannot enter a real cohort')
                    if key in seen:raise ValueError('Duplicate event within import')
                    seen.add(key)
                    existing=db.scalar(select(CommercialRecord).where(CommercialRecord.owner_id==account.id,CommercialRecord.source_system==obj.source_system,CommercialRecord.event_ref==obj.event_ref))
                    if existing:raise ValueError('Source event already imported')
                    if obj.supersedes_id:
                        old=get_owned(db,CommercialRecord,obj.supersedes_id,account)
                        if old.cohort_id!=c.id or old.payload['kind']!=obj.kind or old.source_system!=obj.source_system:raise ValueError('Correction source/cohort/kind mismatch')
                        parents.append(old)
                    valid.append(normalize(obj))
                except (ValueError,ValidationError,TypeError,ResearchError):errors.append({'row':n,'reason':'Invalid fields, duplicate, correction binding, FX, pseudonyms or source permission; original rows not committed'})
            sha=hashlib.sha256(raw).hexdigest();imp=add(db,CommercialImport,account,{'filename':(file.filename or '')[:200],'raw_utf8':text,'sha256':sha,'rows':valid,'errors':errors,'fixture':p['fixture'],'state':'preview','count':len(parsed)},parents,cohort_id=c.id)
            log(db,account,'commercial.import_preview',imp);return {'id':imp.id,'valid_rows':len(valid),'errors':errors,'expires_at':utc(imp.expires_at).isoformat()}
        return mutation(request,db,account,{'cohort_id':c.id,'sha256':hashlib.sha256(raw).hexdigest()},op)

    @app.post('/api/v1/commercial/imports/{id}/commit')
    def commit(id:str,request:Request,account=Depends(owner),db:Session=dep):
        def op():
            db.scalar(select(Owner).where(Owner.id==account.id).with_for_update());imp=get_owned(db,CommercialImport,id,account);c,e,p=cohort_plan(db,account,imp.cohort_id)
            if imp.payload['errors']:raise ResearchError('FIX_REJECTED_ROWS_AND_PREVIEW_AGAIN')
            if state(db,e) not in {'authorized','running','stopped','completed'}:raise ResearchError('EXPERIMENT_OWNER_AUTHORIZATION_REQUIRED',422)
            if db.scalar(select(Audit).where(Audit.payload['action'].as_string()=='commercial.import_committed',Audit.payload['entity_id'].as_string()==id)):raise ResearchError('IMPORT_ALREADY_COMMITTED')
            existing=db.scalars(select(CommercialRecord).where(CommercialRecord.owner_id==account.id,CommercialRecord.expires_at>now())).all();superseded={r.payload.get('supersedes_id') for r in existing};active=[r for r in existing if r.id not in superseded];ids=[];corrected=set()
            for item in imp.payload['rows']:
                parents=[imp];old=None
                if item.get('supersedes_id'):
                    old=get_owned(db,CommercialRecord,item['supersedes_id'],account)
                    if old.id in superseded or old.id in corrected:raise ResearchError('CORRECTION_MUST_REFERENCE_CURRENT_ROW')
                    parents.append(old);corrected.add(old.id)
                if item['kind']=='cost' and any(r.payload['kind']=='cost' and r.payload['expense_ref']==item['expense_ref'] and r.payload['category']==item['category'] and (old is None or r.id!=old.id) for r in active):raise ResearchError('EXPENSE_ALLOCATION_ALREADY_COUNTED')
                if item['kind']=='capture' and any(r.payload['kind']=='capture' and r.payload['order_ref']==item['order_ref'] and (old is None or r.id!=old.id) for r in active):raise ResearchError('CAPTURE_ORDER_ALREADY_COUNTED_ACROSS_COHORTS')
                row=add(db,CommercialRecord,account,item|{'source_artifact_sha256':imp.payload['sha256']},parents,cohort_id=c.id,import_id=imp.id,source_system=item['source_system'],event_ref=item['event_ref']);ids.append(row.id);active.append(row)
                if old is not None:active=[r for r in active if r.id!=old.id]
            log(db,account,'commercial.import_committed',imp);return {'id':imp.id,'record_ids':ids,'expires_at':utc(imp.expires_at).isoformat()}
        return mutation(request,db,account,{'id':id},op)

    def calculate(db,account,c,e,plan,cutoff,zero=(),independent=False):
        if plan.get('analytics_sha256')!=ANALYTICS_SHA256 or plan.get('rule_sha256')!=RULE_SHA256:raise ResearchError('FROZEN_RULE_IMPLEMENTATION_MISMATCH_REVIEW_REQUIRED',409)
        ev=events(db,e)
        stops=[utc(datetime.fromisoformat(r.payload['owner_recorded_at'])) for r in ev if r.payload['action'] in {'stop','complete'}]
        effective_end=min([utc(datetime.fromisoformat(plan['ends_at']))]+stops)
        effective=plan|{'ends_at':effective_end.isoformat()}
        rows=active_records(all_rows(db,account,c),cutoff);metrics=analyze(effective,[r.payload for r in rows],cutoff,zero,independent)
        metrics['effective_collection_end']=effective_end.isoformat()
        if effective_end<=utc(datetime.fromisoformat(plan['starts_at'])):metrics['quality_issues'].append('STOPPED_BEFORE_AUTHORIZED_COLLECTION')
        if stops and effective_end<utc(datetime.fromisoformat(plan['ends_at'])):
            first=min((r for r in ev if r.payload['action'] in {'stop','complete'}),key=lambda r:r.payload['owner_recorded_at'])
            if first.payload.get('stop_reason')!='budget' or 'AUTHORIZED_SPEND_CAP_REACHED' not in metrics['stop_required']:metrics['quality_issues'].append('EARLY_COLLECTION_END_REQUIRES_REVIEW')
        if any(r.payload['action']=='stop' and r.payload['stop_reason'] in {'legal','delivery','fraud'} for r in ev):metrics['quality_issues'].append('LEGAL_DELIVERY_OR_FRAUD_STOP_REQUIRES_REVIEW')
        metrics['fixture']=plan['fixture'];metrics['experiment_state']=state(db,e);return rows,metrics

    @app.get('/api/v1/cohorts/{id}/analytics')
    def live_metrics(id:str,account=Depends(owner),db:Session=dep):
        c,e,p=cohort_plan(db,account,id);rows,m=calculate(db,account,c,e,p,now())
        return {'cohort_id':c.id,'metrics':m,'reconciled':False,'note':'Read-only progress; missing costs remain unknown. Create a source-checked reconciliation snapshot to evaluate outcomes.'}

    @app.post('/api/v1/cohorts/{id}/reconciliations')
    def reconcile(id:str,body:ReconcileInput,request:Request,account=Depends(owner),db:Session=dep):
        def op():
            db.scalar(select(Owner).where(Owner.id==account.id).with_for_update())
            c,e,p=cohort_plan(db,account,id);rows,m=calculate(db,account,c,e,p,body.cutoff_at,body.declared_zero_categories,body.independent_visitors)
            blockers=list(m['quality_issues'])
            if m['unmatched_records']:blockers.append('UNMATCHED_ATTRIBUTION_OR_ORDER_RECORDS')
            if not body.source_checked:blockers.append('ORIGINAL_STATEMENTS_NOT_CHECKED')
            if not p['fixture'] and body.statement_ref.startswith('fixture:'):blockers.append('FICTIONAL_STATEMENT_CANNOT_VERIFY_REAL_COHORT')
            if not body.costs_complete or not m['costs_documented']:blockers.append('COSTS_INCOMPLETE')
            if (body.expected_captures_minor,body.expected_refunds_minor,body.expected_costs_minor)!=(m['reported_capture_minor'],m['reported_refund_minor'],m['reported_cost_minor']):blockers.append('STATEMENT_TOTAL_MISMATCH')
            if not m['sample_sufficient']:blockers.append('UNDEREXPOSED_TEST_INCONCLUSIVE')
            if not m['refund_window_closed']:blockers.append('REFUND_WINDOW_NOT_CLOSED')
            if state(db,e) not in {'stopped','completed'}:blockers.append('TEST_NOT_ENDED_BY_OWNER')
            ok=not blockers;outcome='SUCCESS' if ok and m['prospective_success_observed'] else 'FAILURE' if ok else 'INCONCLUSIVE_OR_REVIEW_REQUIRED'
            row=add(db,AnalyticsSnapshot,account,{'experiment_id':e.id,'plan':p,'reconciliation':body.model_dump(mode='json'),'metrics':m,'record_ids':[r.id for r in rows],'input_sha256':digest({'plan':p,'records':[dump(r) for r in rows],'reconciliation':body.model_dump(mode='json')}),'analytics_version':ANALYTICS_VERSION,'analytics_sha256':ANALYTICS_SHA256,'reconciled':ok,'blockers':sorted(set(blockers)),'outcome':outcome,'manual_reports_not_processor_verified':True,'fixture':p['fixture']},[c,*rows,*events(db,e)],cohort_id=c.id,offer_id=e.offer_id)
            log(db,account,'analytics.reconciled_snapshot',row);return dump(row)
        return mutation(request,db,account,body.model_dump(mode='json'),op)

    @app.get('/api/v1/analytics/snapshots')
    def snapshots(offer_id:str,limit:int=25,cursor:str|None=None,account=Depends(owner),db:Session=dep):return page(db,AnalyticsSnapshot,account,limit,cursor,offer_id)

    def promotable(db,account,id):
        row=get_owned(db,AnalyticsSnapshot,id,account)
        if row.payload['fixture']:raise ResearchError('FICTIONAL_ANALYTICS_CANNOT_CREATE_COMMERCIAL_EVIDENCE',422)
        if not row.payload['reconciled']:raise ResearchError('RESOLVE_RECONCILIATION_BLOCKERS_BEFORE_EVIDENCE',422)
        commercial_source_current(db,account,{'source_ref':'record:analytics:'+row.id})
        for rid in row.payload['record_ids']:get_owned(db,CommercialRecord,rid,account)
        return row
    def measurement(m,p,cutoff):return {'verified':True,'test_registered':True,'qualified_visitors':m['qualified_visitors'],'target_accounts':m['target_accounts'],'discoveries':m['discoveries'],'proposals':m['proposals'],'independent_buyers':m['independent_net_paid_buyers'],'buyer_refs':m['net_buyer_refs'],'reconciled_through':cutoff,'net_revenue':m['net_revenue_minor'],'contribution':m['contribution_minor'],'costs_documented':m['costs_documented'],'cost_basis':m['cost_basis']}
    @app.post('/api/v1/analytics/snapshots/{id}/evidence')
    def promote(id:str,body:PromoteCommercial,request:Request,account=Depends(owner),db:Session=dep):
        def op():
            if not body.original_sources_checked:raise ResearchError('ORIGINAL_SOURCE_REVIEW_REQUIRED',422)
            row=promotable(db,account,id);p=row.payload['plan'];m=row.payload['metrics'];cut=row.payload['reconciliation']['cutoff_at'];base=measurement(m,p,cut)
            if body.criterion=='willingness':base|={'value':m['independent_net_paid_buyers'],'unit':'buyers'}
            elif body.criterion=='economics':base|={'value':0,'unit':'contribution_ratio'}
            else:
                exposure=m['qualified_visitors'] if p['acquisition_unit']=='visits' else m['qualified_leads']
                if not exposure or m['acquisition_minor'] is None:raise ResearchError('QUALIFIED_ACQUISITION_DENOMINATOR_UNAVAILABLE',422)
                base|={'value':str(__import__('decimal').Decimal(m['acquisition_minor'])/exposure),'denominator':p['allowable_acquisition_minor'],'unit':'cost_ratio','sample_size':exposure,'qualified':True,'acquisition_unit':p['acquisition_unit'],'attributable_costs_complete':True}
            evidence=EvidenceInput(offer_id=row.offer_id,criterion=body.criterion,source='Owner-reconciled manual cohort reports',source_ref='record:analytics:'+row.id,observed_at=cut,retrieved_at=now(),geography=p['offer']['geography'],audience=p['offer']['audience'],metric='Reconciled cohort '+body.criterion,measurement=base,excerpt=json.dumps({k:m[k] for k in ['independent_net_paid_buyers','net_revenue_minor','contribution_minor','qualified_visitors','target_accounts']}),limitations='Manual statement review, not provider webhook verification. '+body.reason,origin_expires_at=utc(row.expires_at),currency='INR')
            result=add_evidence(db,account,evidence);log(db,account,'analytics.pending_evidence',result);return dump(result)
        return mutation(request,db,account,body.model_dump(mode='json'),op)

    @app.post('/api/v1/analytics/repeatability-evidence')
    def repeat(body:RepeatInput,request:Request,account=Depends(owner),db:Session=dep):
        def op():
            if not body.original_sources_checked or len(set(body.snapshot_ids))!=len(body.snapshot_ids):raise ResearchError('ORIGINAL_SOURCES_AND_DISTINCT_SNAPSHOTS_REQUIRED',422)
            rows=[promotable(db,account,id) for id in body.snapshot_ids];first=rows[0];plan=first.payload['plan'];seen=set();cohorts=set()
            if len({r.payload['reconciliation']['cutoff_at'] for r in rows})!=1:raise ResearchError('COHORTS_REQUIRE_COMMON_RECONCILIATION_CUTOFF',422)
            for row in rows:
                if row.offer_id!=first.offer_id or row.cohort_id in cohorts or row.payload['plan']['min_buyers']!=plan['min_buyers']:raise ResearchError('REPEATABILITY_REQUIRES_DISTINCT_COMPARABLE_COHORTS_SAME_OFFER',422)
                buyers=set(row.payload['metrics']['net_buyer_refs'])
                if seen&buyers:raise ResearchError('COHORT_BUYERS_NOT_INDEPENDENT',422)
                seen.update(buyers);cohorts.add(row.cohort_id)
            cutoff=min(utc(datetime.fromisoformat(r.payload['reconciliation']['cutoff_at'])) for r in rows);metrics=first.payload['metrics'];base=measurement(metrics,plan,cutoff.isoformat())
            base|={'value':len(rows),'unit':'cohorts','cohort_ids':[r.cohort_id for r in rows],'successful_cohort_ids':[r.cohort_id for r in rows if r.payload['outcome']=='SUCCESS'],'cohort_buyer_refs':{r.cohort_id:r.payload['metrics']['net_buyer_refs'] for r in rows},'cohort_contributions':{r.cohort_id:r.payload['metrics']['contribution_minor'] for r in rows},'cohort_exposures':{r.cohort_id:r.payload['metrics']['target_accounts' if plan['product_type']=='b2b_service' else 'qualified_visitors'] for r in rows},'cohort_discoveries':{r.cohort_id:r.payload['metrics']['discoveries'] for r in rows},'cohort_proposals':{r.cohort_id:r.payload['metrics']['proposals'] for r in rows},'cohort_min_buyers':plan['min_buyers'],'success_policy':'Preregistered minimum net paid buyers plus positive documented contribution; independent cohorts; owner source reconciliation'}
            e=EvidenceInput(offer_id=first.offer_id,criterion='repeatability',source='Owner-reviewed independent cohort snapshots',source_ref='record:repeatability:'+':'.join(sorted(body.snapshot_ids)),observed_at=cutoff,retrieved_at=now(),geography=plan['offer']['geography'],audience=plan['offer']['audience'],metric='Independent cohort outcomes',measurement=base,excerpt='Cohort outcomes: '+','.join(r.payload['outcome'] for r in rows),limitations=body.reason,origin_expires_at=min(utc(r.expires_at) for r in rows))
            return dump(add_evidence(db,account,e))
        return mutation(request,db,account,body.model_dump(mode='json'),op)
