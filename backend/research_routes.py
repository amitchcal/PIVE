import asyncio,hashlib,json
from datetime import timedelta
from fastapi import Depends,Request,BackgroundTasks,UploadFile,File,Form
from fastapi.responses import JSONResponse
from pydantic import ValidationError
from sqlalchemy import select,func
from sqlalchemy.orm import Session
from backend.domain import EvidenceInput,Brief,now,utc
from backend.storage import Owner,Offer,Idea,Evidence,Review,dump
from backend.research_storage import ResearchRun,ResearchReservation,ResearchCost,ResearchBudget,ResearchClaim,IdeaSuggestion,SuggestionReview,ResearchDocument,CallbackReceipt
from backend.research_contracts import RunInput,CallbackInput,PromoteInput,SuggestionDecision,CostReconciliation
from backend.research_core import (ResearchError,create_run,get_owned,add,log,usage,process_run,tick,release,settle,reservation_for,finish,validate_changes,TERMINAL)
from backend.research_documents import parse_export
from backend.research_signing import verify_headers
from backend.research_gateway import prepare_job,send_job
from backend.research_providers import ProviderFailure

def reservation_view(row):return dump(row)|{'run_ref':row.run_ref,'budget_id':row.budget_id,'ceiling_minor':row.ceiling_minor,'status':row.status,'actual_minor':row.actual_minor}
def run_view(db,row):
    result=dump(row)|{'status':row.status,'attempts':row.attempts,'next_attempt_at':utc(row.next_attempt_at).isoformat() if row.next_attempt_at else None,'error_code':row.error_code,'result_summary':row.result_summary}
    reservation=reservation_for(db,row,False)
    result['reservation']=reservation_view(reservation) if reservation else None
    return result

def research_health(settings):
    return [{'provider':p,'status':'unavailable','mock_available':True,'live_enabled':settings.allow_paid_research,'secret_reference':f'env:PIVE_{p.upper()}_API_KEY' if settings.allow_paid_research else None} for p in ['gemini','openai']]+[{'provider':'n8n','status':'configured' if len(settings.callback_secret)>=32 else 'unavailable','live_enabled':settings.allow_n8n_dispatch,'secret_reference':'env:PIVE_N8N_CALLBACK_SECRET' if settings.callback_secret else None,'existing_workflows_modified':False}]

def install_research(app,settings,engine,db_session,owner,mutation,page,add_evidence):
    db_dep=Depends(db_session,scope='function')
    @app.exception_handler(ResearchError)
    async def error(request,exc):return JSONResponse({'error':{'code':exc.code,'message':exc.code.replace('_',' ').capitalize(),'correlation_id':getattr(request.state,'correlation_id','')}},status_code=exc.status)

    @app.post('/api/v1/research-runs')
    def create(body:RunInput,request:Request,account=Depends(owner),db:Session=db_dep):
        return mutation(request,db,account,body.model_dump(mode='json'),lambda:run_view(db,create_run(db,account,body,settings)))

    @app.get('/api/v1/research-runs')
    def runs(offer_id:str|None=None,limit:int=25,cursor:str|None=None,account=Depends(owner),db:Session=db_dep):
        result=page(db,ResearchRun,account,limit,cursor,offer_id)
        result['items']=[run_view(db,db.get(ResearchRun,x['id'])) for x in result['items']]
        return result

    @app.get('/api/v1/research-runs/{id}')
    def run_get(id:str,account=Depends(owner),db:Session=db_dep):return run_view(db,get_owned(db,ResearchRun,id,account))

    @app.post('/api/v1/research-runs/{id}/dispatch')
    def dispatch(id:str,request:Request,tasks:BackgroundTasks,account=Depends(owner),db:Session=db_dep):
        def op():
            run=get_owned(db,ResearchRun,id,account)
            db.scalar(select(ResearchRun).where(ResearchRun.id==id).with_for_update())
            if run.payload['mode']=='n8n':raise ResearchError('USE_PREPARED_CONNECTOR_JOB',422)
            if run.status not in {'reserved','retry_wait'}:raise ResearchError('RUN_NOT_DISPATCHABLE')
            if run.next_attempt_at and utc(run.next_attempt_at)>now():raise ResearchError('RETRY_WINDOW_NOT_REACHED',429)
            run.status='queued';log(db,account,'research.queued',run)
            tasks.add_task(process_run,engine,settings,id)
            return run_view(db,run)
        return mutation(request,db,account,{'id':id},op)

    @app.post('/api/v1/research-runs/{id}/prepare-connector-job')
    def connector_job(id:str,request:Request,account=Depends(owner),db:Session=db_dep):
        def op():
            run=get_owned(db,ResearchRun,id,account)
            db.scalar(select(ResearchRun).where(ResearchRun.id==id).with_for_update())
            if run.payload['mode']!='n8n' or run.status not in {'reserved','waiting_callback'}:raise ResearchError('CONNECTOR_JOB_NOT_PREPARABLE')
            try:envelope=prepare_job(run,settings)
            except ProviderFailure as exc:raise ResearchError(exc.code,503)
            run.status='waiting_callback';run.attempts=max(1,run.attempts);run.started_at=now()
            log(db,account,'research.connector_job_prepared',run)
            return {'run':run_view(db,run),'job':envelope,'expires_at':utc(run.expires_at).isoformat()}
        return mutation(request,db,account,{'id':id},op)

    @app.post('/api/v1/research-runs/{id}/send-connector-job')
    def connector_send(id:str,request:Request,tasks:BackgroundTasks,account=Depends(owner),db:Session=db_dep):
        def send_after_commit(run_id):
            with Session(engine) as session:
                run=session.get(ResearchRun,run_id)
                if not run or run.status!='waiting_callback':return
                envelope=prepare_job(run,settings)
            try:send_job(envelope,settings)
            except ProviderFailure as exc:
                with Session(engine) as session:
                    run=session.get(ResearchRun,run_id)
                    if run and run.status=='waiting_callback':run.status='review';run.error_code=exc.code;reservation_for(session,run).status='uncertain';session.commit()
        def op():
            if not settings.allow_n8n_dispatch:raise ResearchError('N8N_DISPATCH_DISABLED',403)
            run=get_owned(db,ResearchRun,id,account)
            if run.payload['mode']!='n8n' or run.status!='reserved':raise ResearchError('RUN_NOT_DISPATCHABLE')
            run.status='waiting_callback';run.attempts=1;run.started_at=now()
            tasks.add_task(send_after_commit,id);log(db,account,'research.connector_dispatch_requested',run)
            return run_view(db,run)
        return mutation(request,db,account,{'id':id},op)

    @app.post('/api/v1/research-runs/{id}/cancel')
    def cancel(id:str,request:Request,account=Depends(owner),db:Session=db_dep):
        def op():
            run=get_owned(db,ResearchRun,id,account)
            db.scalar(select(ResearchRun).where(ResearchRun.id==id).with_for_update())
            if run.status in TERMINAL:raise ResearchError('RUN_ALREADY_TERMINAL')
            if run.status in {'reserved','queued'}:
                release(db,account,reservation_for(db,run),'cancelled_before_issue');run.status='cancelled'
            else:
                run.status='cancel_requested';reservation_for(db,run).status='uncertain'
            log(db,account,'research.cancel_requested',run);return run_view(db,run)
        return mutation(request,db,account,{'id':id},op)

    @app.get('/api/v1/research-budget')
    def budget(account=Depends(owner),db:Session=db_dep):return usage(db,account)|{'paid_connectors_enabled':settings.allow_paid_research,'connectors':research_health(settings)}

    @app.get('/api/v1/research-reservations')
    def reservations(account=Depends(owner),db:Session=db_dep):
        rows=db.scalars(select(ResearchReservation).where(ResearchReservation.owner_id==account.id,ResearchReservation.expires_at>now()).order_by(ResearchReservation.created_at.desc()).limit(100)).all()
        return {'items':[reservation_view(r)|{'research_content_expired':not bool(db.scalar(select(ResearchRun.id).where(ResearchRun.id==r.run_ref,ResearchRun.expires_at>now())))} for r in rows]}

    @app.post('/api/v1/research-reservations/{id}/reconcile')
    def reconcile(id:str,body:CostReconciliation,request:Request,account=Depends(owner),db:Session=db_dep):
        def op():
            r=get_owned(db,ResearchReservation,id,account)
            db.scalar(select(ResearchReservation).where(ResearchReservation.id==id).with_for_update())
            run=db.get(ResearchRun,r.run_ref)
            if run and run.status not in TERMINAL:raise ResearchError('WAIT_FOR_TERMINAL_JOB_BEFORE_FINAL_BILLING')
            settle(db,account,r,body);return reservation_view(r)
        return mutation(request,db,account,body.model_dump(mode='json'),op)

    @app.get('/api/v1/research-claims')
    def claims(offer_id:str|None=None,limit:int=25,cursor:str|None=None,account=Depends(owner),db:Session=db_dep):return page(db,ResearchClaim,account,limit,cursor,offer_id)

    @app.post('/api/v1/research-claims/{id}/promote')
    def promote(id:str,body:PromoteInput,request:Request,account=Depends(owner),db:Session=db_dep):
        def op():
            if not body.original_source_checked:raise ResearchError('ORIGINAL_SOURCE_CHECK_REQUIRED',422)
            claim=get_owned(db,ResearchClaim,id,account)
            p=dict(claim.payload['evidence']);p['measurement']=dict(p['measurement']);p['measurement']['verified']=True
            p['origin_expires_at']=utc(claim.expires_at).isoformat()
            p['limitations']=(p['limitations']+' | Owner original-source check: '+body.review_notes)[:3000]
            row=add_evidence(db,account,EvidenceInput.model_validate(p),claim.payload['artifact_sha256'])
            log(db,account,'research.claim_promoted_pending_evidence_review',row)
            return dump(row)
        return mutation(request,db,account,body.model_dump(),op)

    @app.get('/api/v1/idea-suggestions')
    def suggestions(offer_id:str|None=None,limit:int=25,cursor:str|None=None,account=Depends(owner),db:Session=db_dep):
        result=page(db,IdeaSuggestion,account,limit,cursor,offer_id)
        for row in result['items']:
            review=db.scalar(select(SuggestionReview).where(SuggestionReview.suggestion_id==row['id'],SuggestionReview.expires_at>now()))
            row['review']=dump(review) if review else None
        return result

    @app.post('/api/v1/idea-suggestions/{id}/review')
    def suggestion_review(id:str,body:SuggestionDecision,request:Request,account=Depends(owner),db:Session=db_dep):
        def op():
            suggestion=get_owned(db,IdeaSuggestion,id,account)
            # Serialize reviews via the mutable owner row; immutable suggestions deliberately have no UPDATE privilege.
            db.scalar(select(Owner).where(Owner.id==account.id).with_for_update())
            if db.scalar(select(SuggestionReview).where(SuggestionReview.suggestion_id==id)):raise ResearchError('SUGGESTION_ALREADY_REVIEWED')
            offer=get_owned(db,Offer,suggestion.offer_id,account)
            text=body.edited_text or suggestion.payload['proposed_text']
            changes=body.edited_changes if body.edited_changes is not None else suggestion.payload['changes']
            target=offer
            if body.action=='accept':
                try:brief=validate_changes(offer.payload,suggestion.payload['suggestion_type'],changes)
                except (ValueError,ValidationError):raise ResearchError('INVALID_SUGGESTION_CHANGE_FIELDS',422)
                if suggestion.payload['suggestion_type']=='idea_variant':
                    if len(text)>160:raise ResearchError('IDEA_NAME_MAXIMUM_160_CHARACTERS',422)
                    brief['name']=text
                    idea=get_owned(db,Idea,offer.idea_id,account)
                    db.scalar(select(Idea).where(Idea.id==idea.id).with_for_update())
                    version=(db.scalar(select(func.max(Offer.version)).where(Offer.idea_id==idea.id)) or 0)+1
                    target=add(db,Offer,account,Brief.model_validate(brief).model_dump(mode='json'),[idea,suggestion],idea_id=idea.id,version=version)
            row=add(db,SuggestionReview,account,{'action':body.action,'reason':body.reason,'accepted_text':text if body.action=='accept' else None,'accepted_changes':changes if body.action=='accept' else {},'source_offer_id':offer.id,'result_offer_id':target.id,'suggestion_type':suggestion.payload['suggestion_type'],'owner_approved_at':now().isoformat(),'score_changed':False},[suggestion,target],suggestion_id=id)
            log(db,account,'idea_suggestion.'+body.action,row)
            return {'review':dump(row),'offer':dump(target),'presentation_tagline':text if body.action=='accept' and suggestion.payload['suggestion_type']=='wording' else None,'expires_at':utc(row.expires_at).isoformat()}
        return mutation(request,db,account,body.model_dump(),op)

    @app.post('/api/v1/research-documents')
    async def document(request:Request,file:UploadFile=File(...),offer_id:str=Form(...),provider_label:str=Form('consumer_research_export'),account=Depends(owner),db:Session=db_dep):
        if len(provider_label)>100:raise ResearchError('PROVIDER_LABEL_TOO_LONG',422)
        offer=get_owned(db,Offer,offer_id,account);raw=b''
        while chunk:=await file.read(65536):
            raw+=chunk
            if len(raw)>10*1024*1024:raise ResearchError('RESEARCH_EXPORT_TOO_LARGE',413)
        payload=parse_export(file.filename or 'export.txt',raw)|{'offer_id':offer.id,'provider_label':provider_label}
        def op():
            row=add(db,ResearchDocument,account,payload,[offer],offer_id=offer.id);log(db,account,'research.document_imported',row)
            return {'id':row.id,'filename':payload['filename'],'references':payload['references'],'mapped_sources':len(payload['sources']),'expires_at':utc(row.expires_at).isoformat(),'status':'unverified_research_report'}
        return mutation(request,db,account,{'offer_id':offer_id,'provider_label':provider_label,'artifact_sha256':payload['artifact_sha256']},op)

    @app.get('/api/v1/research-documents')
    def documents(offer_id:str|None=None,limit:int=25,cursor:str|None=None,account=Depends(owner),db:Session=db_dep):
        result=page(db,ResearchDocument,account,limit,cursor,offer_id)
        return result

    @app.post('/api/v1/webhooks/n8n')
    async def callback(request:Request,db:Session=db_dep):
        raw=await request.body()
        if len(raw)>1024*1024:raise ResearchError('CALLBACK_TOO_LARGE',413)
        if not verify_headers(raw,request.headers,settings):raise ResearchError('INVALID_CALLBACK_AUTHENTICATION',401)
        try:body=CallbackInput.model_validate_json(raw)
        except ValidationError:raise ResearchError('INVALID_CALLBACK_SCHEMA',422)
        key_id=request.headers['x-pive-key-id'];nonce=request.headers['x-pive-nonce'];body_hash=hashlib.sha256(raw).hexdigest()
        previous=db.scalar(select(CallbackReceipt).where(CallbackReceipt.key_id==key_id,CallbackReceipt.event_id==body.event_id,CallbackReceipt.expires_at>now()))
        if previous:
            if previous.body_hash!=body_hash or previous.run_id!=body.run_id:raise ResearchError('CALLBACK_EVENT_BODY_CONFLICT')
            return {'accepted':True,'duplicate':True,'run_id':body.run_id}
        if db.scalar(select(CallbackReceipt).where(CallbackReceipt.key_id==key_id,CallbackReceipt.nonce==nonce)):raise ResearchError('CALLBACK_NONCE_REPLAY')
        run=db.scalar(select(ResearchRun).where(ResearchRun.id==body.run_id).with_for_update())
        if not run or utc(run.expires_at)<=now():raise ResearchError('CALLBACK_RUN_UNAVAILABLE',404)
        if run.payload['mode']!='n8n' or run.payload['provider']!=body.provider:raise ResearchError('CALLBACK_RUN_SOURCE_MISMATCH',403)
        if run.status not in {'waiting_callback','cancel_requested'}:raise ResearchError('CALLBACK_RUN_NOT_WAITING')
        account=db.get(Owner,run.owner_id)
        if not account or utc(account.expires_at)<=now():raise ResearchError('CALLBACK_OWNER_UNAVAILABLE',404)
        if body.status!='failed' and body.result is None:raise ResearchError('CALLBACK_RESULT_REQUIRED',422)
        if body.status=='failed':
            run.status='cancelled' if run.status=='cancel_requested' else 'review';run.error_code=body.error_code or 'INVALID_OUTPUT';reservation_for(db,run).status='uncertain'
        else:
            finish(db,account,run,body.result.model_dump(mode='json'))
            if body.status=='partial' and run.status=='succeeded':run.status='partial'
        add(db,CallbackReceipt,account,{'accepted':True,'status':run.status},[run],run_id=run.id,key_id=key_id,event_id=body.event_id,nonce=nonce,body_hash=body_hash)
        log(db,account,'research.callback_accepted',run)
        return {'accepted':True,'duplicate':False,'run_id':run.id,'status':run.status}

    return {'tick':lambda:tick(engine,settings),'health':lambda:research_health(settings),'usage':lambda db,account:usage(db,account)}
