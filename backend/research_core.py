from __future__ import annotations
from datetime import timedelta,datetime
from decimal import Decimal
from zoneinfo import ZoneInfo
import hashlib,json
from sqlalchemy import select,update,func
from sqlalchemy.orm import Session
from pydantic import ValidationError
from backend.domain import now,utc,digest,Brief,EvidenceInput
from backend.storage import Owner,Offer,Evidence,Review,Idea,Audit,uid,dump
from backend.research_storage import ResearchBudget,ResearchRun,ResearchReservation,ResearchCost,ResearchClaim,IdeaSuggestion,SuggestionReview,ResearchCache,ResearchDocument,CallbackReceipt
from backend.research_contracts import SourceArtifact,AgentClaim,AgentSuggestion,AgentResult,source_identity
from backend.research_providers import GeminiAdapter,OpenAIAdapter,ProviderFailure

CAP=150000;IDEA_TARGET=10000;MAX_ATTEMPTS=3
TERMINAL={'succeeded','partial','failed','cancelled','review'}

class ResearchError(Exception):
    def __init__(self,code,status=409):self.code=code;self.status=status;super().__init__(code)

def expiration(*records):return min([now()+timedelta(days=90)]+[utc(r.expires_at) for r in records if r is not None])
def add(db,cls,owner,payload,parents=(),**kw):
    exp=min(expiration(owner,*parents),kw.pop('expires_at',now()+timedelta(days=90)))
    row=cls(owner_id=owner.id,payload=payload,expires_at=exp,**kw);db.add(row);db.flush();return row
def log(db,owner,action,row):add(db,Audit,owner,{'action':action,'entity_id':row.id,'metadata':{}},[row])
def get_owned(db,cls,id_,owner):
    row=db.get(cls,id_)
    if not row or row.owner_id!=owner.id or utc(row.expires_at)<=now():raise ResearchError('RECORD_UNAVAILABLE',404)
    return row
def month_key():return now().astimezone(ZoneInfo('Asia/Kolkata')).strftime('%Y-%m')

def budget_for(db,owner):
    month=month_key();id_=uid();exp=expiration(owner)
    values=dict(id=id_,owner_id=owner.id,month_key=month,cap_minor=CAP,reserved_minor=0,settled_minor=0,payload={'category':'AI_and_research','currency':'INR','month_timezone':'Asia/Kolkata'},created_at=now(),expires_at=exp)
    if db.bind.dialect.name=='postgresql':from sqlalchemy.dialects.postgresql import insert
    else:from sqlalchemy.dialects.sqlite import insert
    db.execute(insert(ResearchBudget).values(**values).on_conflict_do_nothing(index_elements=['owner_id','month_key']))
    return db.scalar(select(ResearchBudget).where(ResearchBudget.owner_id==owner.id,ResearchBudget.month_key==month).with_for_update())

def create_run(db,owner,body,settings):
    offer=get_owned(db,Offer,body.offer_id,owner)
    if body.mode=='live' or (body.mode=='n8n' and settings.allow_n8n_dispatch and settings.allow_paid_research):
        if not settings.allow_paid_research or settings.model_max_attempt_minor<=0:raise ResearchError('LIVE_RESEARCH_DISABLED',403)
        if body.ceiling_inr_minor<settings.model_max_attempt_minor*MAX_ATTEMPTS:raise ResearchError('CEILING_BELOW_CONFIGURED_MAXIMUM_JOB_COST',422)
    if body.mode=='n8n' and len(settings.callback_secret)<32:raise ResearchError('CALLBACK_SECRET_NOT_CONFIGURED',503)
    sources=[];parents=[offer];source_ids=[];documents=[]
    for eid in body.evidence_ids:
        e=get_owned(db,Evidence,eid,owner)
        if e.offer_id!=offer.id:raise ResearchError('CONTEXT_OFFER_MISMATCH',422)
        review=db.scalar(select(Review).where(Review.evidence_id==eid,Review.expires_at>now()).order_by(Review.created_at.desc(),Review.id.desc()))
        if not review or review.payload.get('action')!='approve':raise ResearchError('CONTEXT_EVIDENCE_NOT_APPROVED',422)
        p=e.payload
        source=SourceArtifact(source_ref=p['source_ref'],label=p['source'],artifact_text=p['excerpt'],observed_at=p['observed_at'],geography=p['geography'],audience=p['audience'],metric=p['metric'],criterion=p['criterion'],measurement=p['measurement'],limitations=p['limitations'])
        sources.append(source.model_dump(mode='json'));parents.append(e);source_ids.append(e.id)
    for did in body.document_ids:
        document=get_owned(db,ResearchDocument,did,owner)
        if document.payload['offer_id']!=offer.id:raise ResearchError('DOCUMENT_OFFER_MISMATCH',422)
        sources.extend(document.payload.get('sources',[]));parents.append(document)
        documents.append({'id':document.id,'artifact_sha256':document.payload['artifact_sha256'],'report_text':document.payload['text'],'export_result':document.payload.get('export_result')})
    sources.extend(s.model_dump(mode='json') for s in body.source_artifacts)
    if len(sources)>20 or sum(len(s['artifact_text']) for s in sources)>60000:raise ResearchError('SOURCE_CONTEXT_TOO_LARGE',422)
    if sum(len(d['report_text']) for d in documents)>60000:raise ResearchError('RESEARCH_DOCUMENT_CONTEXT_TOO_LARGE',422)
    for source in sources:
        if source['geography']!=offer.payload['geography'] or source['audience']!=offer.payload['audience']:raise ResearchError('SOURCE_SCOPE_MISMATCH',422)
    budget=budget_for(db,owner)
    parents.append(budget)
    # Reusing a known artifact does not restart its privacy lifetime, even if queries differ.
    source_fingerprints={digest({'ref':source_identity(s['source_ref']),'text':s['artifact_text']}) for s in sources}
    if source_fingerprints:
        for prior in db.scalars(select(ResearchRun).where(ResearchRun.owner_id==owner.id,ResearchRun.offer_id==offer.id,ResearchRun.expires_at>now())).all():
            if any(digest({'ref':source_identity(s['source_ref']),'text':s['artifact_text']}) in source_fingerprints for s in prior.payload.get('sources',[])):parents.append(prior)
    rows=db.scalars(select(ResearchReservation).where(ResearchReservation.owner_id==owner.id,ResearchReservation.idea_ref==offer.idea_id,ResearchReservation.expires_at>now())).all()
    idea_total=sum(r.ceiling_minor if r.status in {'held','uncertain'} else r.actual_minor or 0 for r in rows)
    if idea_total+body.ceiling_inr_minor>IDEA_TARGET and not body.idea_budget_override_reason.strip():raise ResearchError('IDEA_TARGET_OVERRIDE_REQUIRED',422)
    result=db.execute(update(ResearchBudget).where(ResearchBudget.id==budget.id,ResearchBudget.reserved_minor+ResearchBudget.settled_minor+body.ceiling_inr_minor<=ResearchBudget.cap_minor).values(reserved_minor=ResearchBudget.reserved_minor+body.ceiling_inr_minor))
    if result.rowcount!=1:raise ResearchError('MONTHLY_BUDGET_EXCEEDED',409)
    payload=body.model_dump(mode='json')|{'offer':offer.payload,'offer_version':offer.version,'sources':sources,'research_documents':documents,'source_evidence_ids':source_ids,'approved_by':owner.id,'approved_at':now().isoformat(),'max_attempts':MAX_ATTEMPTS}
    payload.pop('source_artifacts',None)
    exp=min([expiration(owner,*parents)]+[utc(datetime.fromisoformat(s['origin_expires_at'])) for s in sources if s.get('origin_expires_at')])
    run=add(db,ResearchRun,owner,payload,parents,offer_id=offer.id,status='reserved',attempts=0,result_summary={},expires_at=exp)
    # This is an original financial authorization, not a copy of research excerpts.
    reservation=add(db,ResearchReservation,owner,{'approval_at':payload['approved_at'],'override_reason':body.idea_budget_override_reason,'currency':'INR'},[budget],budget_id=budget.id,run_ref=run.id,idea_ref=offer.idea_id,ceiling_minor=body.ceiling_inr_minor,status='held')
    log(db,owner,'research.approved_and_reserved',run)
    return run

def reservation_for(db,run,lock=True):
    stmt=select(ResearchReservation).where(ResearchReservation.run_ref==run.id)
    return db.scalar(stmt.with_for_update() if lock else stmt)

def release(db,owner,reservation,reason):
    if reservation.status not in {'held','uncertain'}:return
    db.execute(update(ResearchBudget).where(ResearchBudget.id==reservation.budget_id).values(reserved_minor=ResearchBudget.reserved_minor-reservation.ceiling_minor))
    reservation.status='released';reservation.actual_minor=0
    log(db,owner,'research.reservation_released',reservation)

def settle(db,owner,reservation,body):
    if reservation.status not in {'held','uncertain'}:raise ResearchError('COST_ALREADY_RECONCILED')
    add(db,ResearchCost,owner,body.model_dump(mode='json'),[reservation],reservation_id=reservation.id,billing_ref=body.billing_ref,amount_minor=body.amount_inr_minor)
    db.execute(update(ResearchBudget).where(ResearchBudget.id==reservation.budget_id).values(reserved_minor=ResearchBudget.reserved_minor-reservation.ceiling_minor,settled_minor=ResearchBudget.settled_minor+body.amount_inr_minor))
    reservation.status='settled';reservation.actual_minor=body.amount_inr_minor
    log(db,owner,'research.cost_reconciled',reservation)

def usage(db,owner):
    b=db.scalar(select(ResearchBudget).where(ResearchBudget.owner_id==owner.id,ResearchBudget.month_key==month_key(),ResearchBudget.expires_at>now()))
    settled=b.settled_minor if b else 0;reserved=b.reserved_minor if b else 0
    return {'currency':'INR','month_key':month_key(),'timezone':'Asia/Kolkata','monthly_cap_minor':CAP,'idea_target_minor':IDEA_TARGET,'settled_minor':settled,'reserved_minor':reserved,'remaining_minor':CAP-settled-reserved,'overrun':settled+reserved>CAP,'note':'Admission is atomically capped; delayed external billing can still overrun. Mock runs cost zero. Unconfirmed live charges retain reservations.'}

def normalize_result(db,owner,run,result):
    result=AgentResult.model_validate(result);sources=run.payload['sources']
    claims=[];suggestions=[];rejected=[]
    for raw in result.claims:
        try:
            claim=AgentClaim.model_validate(raw);key=source_identity(claim.source_ref)
            matches=[s for s in sources if source_identity(s['source_ref'])==key and s['criterion']==claim.criterion and s['metric']==claim.metric and utc(datetime.fromisoformat(s['observed_at']))==utc(claim.observed_at) and s['geography']==claim.geography and s['audience']==claim.audience]
            if not matches:raise ValueError('SOURCE_NOT_IN_APPROVED_CATALOG')
            if len({digest({k:s['measurement'].get(k) for k in ['value','unit','denominator']}) for s in matches})>1:raise ValueError('CONFLICTING_CATALOG_VALUES')
            source=next((s for s in matches if ' '.join(claim.excerpt.split()) in ' '.join(s['artifact_text'].split())),matches[0])
            if claim.criterion in {'willingness','economics','repeatability'}:raise ValueError('COMMERCIAL_RECORDS_REQUIRE_MANUAL_IMPORT')
            cm=claim.measurement.model_dump(mode='json');sm=source['measurement']
            if claim.criterion!=source['criterion'] or claim.metric!=source['metric'] or any(cm.get(k)!=sm.get(k) for k in ['value','unit','denominator']):raise ValueError('METRIC_NOT_SUPPORTED_BY_SOURCE')
            if utc(claim.observed_at)!=utc(datetime.fromisoformat(source['observed_at'])) or claim.geography!=source['geography'] or claim.audience!=source['audience']:raise ValueError('SOURCE_DATE_OR_SCOPE_MISMATCH')
            if ' '.join(claim.excerpt.split()) not in ' '.join(source['artifact_text'].split()):raise ValueError('EXCERPT_NOT_IN_SOURCE_ARTIFACT')
            measurement=dict(sm);measurement['verified']=False
            evidence=EvidenceInput(offer_id=run.offer_id,criterion=claim.criterion,source=source['label'],source_ref=source['source_ref'],observed_at=claim.observed_at,retrieved_at=now(),geography=claim.geography,audience=claim.audience,metric=claim.metric,measurement=measurement,excerpt=claim.excerpt,limitations=claim.limitations,extraction_method=run.payload['provider']+'_'+run.payload['mode'],origin_expires_at=run.expires_at)
            source_key=digest({'ref':key,'metric':claim.metric,'criterion':claim.criterion,'observed_at':utc(claim.observed_at).isoformat()})
            fp=digest({'source_key':source_key,'value':sm['value'],'unit':sm['unit'],'denominator':sm.get('denominator')})
            prior=db.scalar(select(ResearchClaim).where(ResearchClaim.owner_id==owner.id,ResearchClaim.offer_id==run.offer_id,ResearchClaim.fingerprint==fp,ResearchClaim.expires_at>now()))
            if prior:
                claims.append(prior.id);continue
            conflict=db.scalar(select(ResearchClaim).where(ResearchClaim.owner_id==owner.id,ResearchClaim.offer_id==run.offer_id,ResearchClaim.source_key==source_key,ResearchClaim.expires_at>now()))
            if conflict:raise ValueError('CONFLICTING_SOURCE_METRIC_REQUIRES_REVIEW')
            row=add(db,ResearchClaim,owner,{'evidence':evidence.model_dump(mode='json'),'extraction_confidence':str(claim.extraction_confidence),'artifact_sha256':hashlib.sha256(source['artifact_text'].encode()).hexdigest(),'source_identity':key,'validation_status':'needs_original_source_review','provider':run.payload['provider'],'mode':run.payload['mode']},[run],run_id=run.id,offer_id=run.offer_id,source_key=source_key,fingerprint=fp)
            claims.append(row.id)
        except (ValidationError,ValueError):rejected.append({'kind':'claim','code':'UNSUPPORTED_CLAIM_OR_SOURCE_CONFLICT'})
    for raw in result.suggestions:
        try:
            if run.payload['purpose']!='idea_refinement':raise ValueError('Wrong purpose')
            suggestion=AgentSuggestion.model_validate(raw)
            validate_changes(run.payload['offer'],suggestion.suggestion_type,suggestion.changes)
            if not set(suggestion.supporting_evidence_ids)<=set(run.payload['source_evidence_ids']):raise ValueError('Unsupported evidence references')
            row=add(db,IdeaSuggestion,owner,suggestion.model_dump(mode='json')|{'validation_status':'unvalidated_hypothesis','provider':run.payload['provider'],'mode':run.payload['mode']},[run],run_id=run.id,offer_id=run.offer_id)
            suggestions.append(row.id)
        except (ValidationError,ValueError):rejected.append({'kind':'suggestion','code':'INVALID_OR_UNSUPPORTED_SUGGESTION'})
    return {'claim_ids':list(dict.fromkeys(claims)),'suggestion_ids':suggestions,'rejected':rejected,'gaps':result.gaps,'limitations':result.limitations}

def validate_changes(brief,kind,changes):
    allowed=set(Brief.model_fields)-{'original_text'}
    if not set(changes)<=allowed:raise ValueError('Unknown fields or attempted original-text replacement')
    if kind=='wording' and changes:raise ValueError('Wording must not change structured offer fields')
    if kind=='idea_variant' and not changes:raise ValueError('Idea variants must identify changed fields')
    return Brief.model_validate({**brief,**changes}).model_dump(mode='json')

def cache_key(run):return digest({k:run.payload[k] for k in ['provider','mode','purpose','queries','offer','sources','research_documents','mock_scenario']})

def finish(db,owner,run,result,cache_hit=False):
    db.scalar(select(Owner).where(Owner.id==owner.id).with_for_update())
    if run.status=='cancel_requested':
        run.status='cancelled';run.error_code='CANCELLED_AFTER_DISPATCH'
    else:
        summary=normalize_result(db,owner,run,result)
        run.result_summary=summary;run.status='partial' if summary['rejected'] else 'succeeded';run.error_code=None
        if not cache_hit:
            add(db,ResearchCache,owner,{'result':result},[run],cache_key=cache_key(run),fresh_until=now()+timedelta(hours=1))
    reservation=reservation_for(db,run)
    if run.payload['mode'] in {'mock','manual'} or cache_hit:release(db,owner,reservation,'zero_cost_mock_manual_or_cache')
    else:reservation.status='uncertain'
    log(db,owner,'research.'+run.status,run)

def process_run(engine,settings,run_id):
    with Session(engine) as db:
        run=db.scalar(select(ResearchRun).where(ResearchRun.id==run_id).with_for_update())
        if not run or utc(run.expires_at)<=now() or run.status not in {'queued','retry_wait'}:return
        if run.next_attempt_at and utc(run.next_attempt_at)>now():return
        owner=db.get(Owner,run.owner_id)
        if not owner or utc(owner.expires_at)<=now():return
        cached=db.scalar(select(ResearchCache).where(ResearchCache.owner_id==owner.id,ResearchCache.cache_key==cache_key(run),ResearchCache.expires_at>now(),ResearchCache.fresh_until>now()).order_by(ResearchCache.created_at.desc()))
        if cached and run.payload['mode']!='n8n':
            finish(db,owner,run,cached.payload['result'],True);db.commit();return
        if run.attempts>=MAX_ATTEMPTS:
            run.status='review';run.error_code='RETRY_LIMIT_REACHED';db.commit();return
        run.status='running';run.attempts+=1;run.started_at=now();run.next_attempt_at=None
        job=run.payload|{'run_id':run.id,'created_at':utc(run.created_at).isoformat()}
        db.commit()
    try:
        if job['mode']=='n8n':raise ProviderFailure('EXTERNAL_DISPATCH_REQUIRES_PREPARED_JOB')
        if job['mode']=='manual':
            exports=[d['export_result'] for d in job['research_documents'] if d.get('export_result')]
            result={'claims':[c for e in exports for c in e.get('claims',[])],'suggestions':[],'gaps':[g for e in exports for g in e.get('gaps',[])],'limitations':'Owner-provided consumer research export. Not independently verified; no API call.'}
            if not exports:result['gaps']=['Raw report retained as context. Quantitative facts require a source/date/metric catalog before promotion; no claims fabricated.']
        else:
            adapter=GeminiAdapter(settings) if job['provider']=='gemini' else OpenAIAdapter(settings)
            result=adapter.generate(job)
        result=AgentResult.model_validate(result).model_dump(mode='json');failure=None
    except ProviderFailure as exc:result=None;failure=exc
    except Exception:result=None;failure=ProviderFailure('INVALID_OUTPUT')
    with Session(engine) as db:
        run=db.scalar(select(ResearchRun).where(ResearchRun.id==run_id).with_for_update())
        if not run or utc(run.expires_at)<=now():return
        owner=db.get(Owner,run.owner_id)
        if run.status not in {'running','cancel_requested'}:return
        if failure:
            run.error_code=failure.code
            if run.status=='cancel_requested':run.status='cancelled'
            elif failure.retryable and run.attempts<MAX_ATTEMPTS:
                run.status='retry_wait';run.next_attempt_at=now()+timedelta(seconds=max(2**run.attempts,failure.retry_after))
            else:run.status='failed' if job['mode'] in {'mock','manual'} else 'review'
            reservation=reservation_for(db,run)
            if run.status in TERMINAL:
                if job['mode'] in {'mock','manual'} or not failure.charge_possible:release(db,owner,reservation,'known_no_charge_failure')
                else:reservation.status='uncertain'
            log(db,owner,'research.'+run.status,run)
        else:finish(db,owner,run,result)
        db.commit()

def tick(engine,settings):
    with Session(engine) as db:
        ids=db.scalars(select(ResearchRun.id).where(ResearchRun.status.in_(['queued','retry_wait']),ResearchRun.expires_at>now()).order_by(ResearchRun.created_at).limit(5)).all()
        interrupted=db.scalars(select(ResearchRun).where(ResearchRun.status.in_(['running','cancel_requested']),ResearchRun.started_at<now()-timedelta(minutes=2),ResearchRun.expires_at>now())).all()
        for run in interrupted:
            run.status='review';run.error_code='DISPATCH_INTERRUPTED_COST_REVIEW';reservation_for(db,run).status='uncertain'
        db.commit()
    for id_ in ids:process_run(engine,settings,id_)

def purge_research(db,cutoff):
    runs=db.scalars(select(ResearchRun).where(ResearchRun.expires_at<=cutoff)).all()
    for run in runs:
        reservation=reservation_for(db,run)
        if reservation and reservation.status in {'held','uncertain'}:
            if run.status in {'reserved','queued'} or run.payload['mode'] in {'mock','manual'}:
                owner=db.get(Owner,run.owner_id)
                if owner:release(db,owner,reservation,'unissued_expired_run')
            else:reservation.status='uncertain'
    counts={}
    for cls in [CallbackReceipt,SuggestionReview,IdeaSuggestion,ResearchClaim,ResearchCache,ResearchDocument,ResearchRun,ResearchCost,ResearchReservation,ResearchBudget]:
        rows=db.scalars(select(cls).where(cls.expires_at<=cutoff)).all();counts[cls.__tablename__]=len(rows)
        for row in rows:db.delete(row)
        db.flush()
    return counts
