from __future__ import annotations

import asyncio
from collections import defaultdict, deque
from contextlib import asynccontextmanager
import csv
from datetime import datetime, timedelta
from decimal import Decimal
import io
import json
import secrets
from typing import Literal

from fastapi import FastAPI, Depends, HTTPException, Request, Response, UploadFile, File, Form
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import Field, ValidationError
from sqlalchemy import select, func, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.config import Settings
from backend.body_limit import BodyLimit
from backend.domain import Brief, EvidenceInput, Strict, WEIGHTS, RULE_VERSION, now, utc, digest, canonical, score, level_for
from backend.security import token_hash, secret, password_hash, verify, session_valid
from backend.research_routes import install_research,research_health
from backend.market_routes import install_market,connector_health as market_health
from backend.market_storage import MarketPlan,MarketArtifact,MarketObservation
from backend.calibration_routes import install_calibration
from backend.calibration_storage import CalibrationForecast,CalibrationOutcome,CalibrationReport
from backend.payment_routes import install_payments
from backend.payment_storage import PaymentConnection,PaymentEvent,PaymentBinding,PaymentReconciliation
from backend.commercial_routes import install_commercial,health as commercial_health,commercial_source_current
from backend.commercial_storage import Experiment,Cohort,ExperimentEvent,CommercialImport,CommercialRecord,AnalyticsSnapshot
from backend.research_core import usage as research_usage
from backend.research_storage import ResearchRun,ResearchBudget,ResearchReservation,ResearchCost,ResearchClaim,IdeaSuggestion,SuggestionReview,ResearchCache,ResearchDocument,CallbackReceipt
from backend.storage import (Base,Owner,LoginSession,Idea,Offer,Hypothesis,Evidence,Review,Score,Decision,Audit,Import,Rule,Idempotency,engine_for,dump,purge_expired)

class Login(Strict):
    email: str = Field(min_length=3,max_length=254)
    password: str = Field(min_length=1,max_length=256)
class ReviewInput(Strict):
    action: Literal['approve','reject','withdraw','conflict']
    p: Literal[0,0.5,1]=1
    t: Literal[0,0.5,1]=1
    a: Literal[0,0.5,1]=1
    reason: str = Field(min_length=1,max_length=2000)
    verification_status: str = Field(min_length=1,max_length=200)
class ComputeInput(Strict):
    offer_id: str
    cutoff_at: datetime
    evidence_ids: list[str] = Field(default_factory=list,max_length=100)
    # These are recorded manual owner attestations, never autonomous spending approvals.
    delivery_ready: bool=False
    legal_ready: bool=False
    no_feasible_change: bool=False
    attestation_notes: str=Field(default='',max_length=3000)
class DecisionInput(Strict):
    score_id: str
    action: Literal['PARK','PIVOT','NO_GO','GO_PILOT','GO_SCALE','EXCEPTION']
    reasons: str = Field(min_length=1,max_length=5000)
    exception_reason: str = Field(default='',max_length=5000)
class ArchiveInput(Strict):
    archived: bool
class HypothesisInput(Strict):
    offer_id: str
    criterion: str
    metric: str = Field(min_length=1,max_length=200)
    threshold: str = Field(min_length=1,max_length=1000)
    rationale: str = Field(min_length=1,max_length=2000)

def create_app(settings: Settings | None=None):
    settings=settings or Settings()
    if not settings.secure_cookies and settings.origin not in {'http://localhost:3000','http://127.0.0.1:3000','http://localhost:3100','http://localhost:43100','http://testserver'}:
        raise ValueError('Insecure cookies are allowed only for loopback local M1')
    engine=engine_for(settings.database_url)
    async def maintenance():
        while True:
            await asyncio.sleep(3600)
            await asyncio.to_thread(run_purge)
    async def research_worker():
        while True:
            await asyncio.sleep(5)
            await asyncio.to_thread(research_api['tick'])
    def run_purge():
        with Session(engine) as db:purge_expired(db)
    @asynccontextmanager
    async def lifespan(app):
        task=None;research_task=None
        if settings.maintenance and not settings.testing:
            await asyncio.to_thread(run_purge)
            task=asyncio.create_task(maintenance())
            research_task=asyncio.create_task(research_worker())
        yield
        if task:
            task.cancel()
            try:await task
            except asyncio.CancelledError:pass
        if research_task:
            research_task.cancel()
            try:await research_task
            except asyncio.CancelledError:pass
        engine.dispose()
    app=FastAPI(title='PIVE Experiments and Analytics MVP',version='1.1-M8',lifespan=lifespan,docs_url=None,redoc_url=None,openapi_url=None)
    app.add_middleware(BodyLimit)
    app.state.engine=engine;app.state.settings=settings
    attempts=defaultdict(deque)

    @app.middleware('http')
    async def security_headers(request,call_next):
        request.state.correlation_id=secrets.token_hex(12)
        if request.headers.get('content-length','').isdigit() and int(request.headers['content-length'])>11*1024*1024:
            return JSONResponse({'error':{'code':'UPLOAD_TOO_LARGE','message':'Maximum request 10 MiB plus multipart metadata'}},status_code=413)
        response=await call_next(request)
        response.headers.update({'X-Content-Type-Options':'nosniff','X-Frame-Options':'DENY','Referrer-Policy':'no-referrer','Cache-Control':'no-store','X-Correlation-ID':request.state.correlation_id})
        return response
    @app.exception_handler(HTTPException)
    async def http_error(request,exc):
        return JSONResponse({'error':{'code':str(exc.status_code),'message':str(exc.detail),'correlation_id':request.state.correlation_id}},status_code=exc.status_code,headers=exc.headers)
    @app.exception_handler(RequestValidationError)
    async def validation_error(request,exc):
        return JSONResponse({'error':{'code':'VALIDATION_ERROR','message':'Invalid request','details':[{'field':'.'.join(map(str,e['loc'])),'reason':e['msg']} for e in exc.errors()],'correlation_id':request.state.correlation_id}},status_code=422)
    @app.exception_handler(IntegrityError)
    async def conflict(request,exc):
        return JSONResponse({'error':{'code':'CONFLICT','message':'Concurrent update or duplicate identifier; retry with the same idempotency key'}},status_code=409)

    def db_session():
        with Session(engine) as db:
            try:yield db;db.commit()
            except Exception:db.rollback();raise
    def throttle(key,max_count,seconds):
        if settings.serverless:
            from backend.runtime_limits import consume
            from sqlalchemy.exc import SQLAlchemyError
            try:allowed,retry=consume(engine,key,max_count,seconds)
            except SQLAlchemyError:raise HTTPException(503,'Request limiter unavailable')
            if not allowed:raise HTTPException(429,'Rate limit exceeded',headers={'Retry-After':str(retry)})
            return
        q=attempts[key];stamp=now().timestamp()
        while q and q[0]<=stamp-seconds:q.popleft()
        if len(q)>=max_count:raise HTTPException(429,'Rate limit exceeded',headers={'Retry-After':str(seconds)})
        q.append(stamp)
    def owned(db,model,id_,owner):
        obj=db.get(model,id_)
        if not obj or obj.owner_id!=owner.id or utc(obj.expires_at)<=now():raise HTTPException(404,'Record unavailable or retention expired')
        return obj
    def owner(request: Request,db: Session=Depends(db_session,scope='function')):
        raw=request.cookies.get('pive_session','')
        session=db.get(LoginSession,token_hash(raw)) if raw else None
        if not session or not session_valid(session):raise HTTPException(401,'Sign in required')
        account=db.get(Owner,session.owner_id)
        if not account or utc(account.expires_at)<=now():raise HTTPException(401,'Owner account expired; use local recovery')
        if request.method not in {'GET','HEAD'}:
            if request.headers.get('origin') not in (settings.origin,*settings.additional_origins):raise HTTPException(403,'Same-origin mutation required')
            csrf=request.headers.get('x-csrf-token','')
            if not csrf or not secrets.compare_digest(token_hash(csrf),session.csrf_hash):raise HTTPException(403,'CSRF validation failed')
            throttle(('mutation',account.id),30,60)
        session.last_seen=now()
        request.state.login_session=session
        return account
    def expiry(*objects):
        return min([now()+timedelta(days=90)]+[utc(x.expires_at) for x in objects if x])
    def audit(db,account,action,record=None,metadata=None):
        db.add(Audit(owner_id=account.id,payload={'action':action,'entity_id':record.id if record else None,'metadata':metadata or {}},expires_at=expiry(account,record)))
    def insert(db,cls,account,payload,parents=(),**kw):
        exp=min(utc(account.expires_at),kw.pop('expires_at',expiry(*parents)))
        obj=cls(owner_id=account.id,payload=payload,expires_at=exp,**kw)
        db.add(obj);db.flush();return obj
    def mutation(request,db,account,payload,operation):
        key=request.headers.get('idempotency-key','')
        if not 1<=len(key)<=128:raise HTTPException(422,'Idempotency-Key required (1–128 characters)')
        route=request.method+' '+request.url.path;hashed=digest(payload)
        prior=db.scalar(select(Idempotency).where(Idempotency.owner_id==account.id,Idempotency.key==key,Idempotency.route==route))
        if prior and utc(prior.expires_at)>now():
            if prior.request_hash!=hashed:raise HTTPException(409,'Idempotency key payload differs')
            return prior.payload
        if prior:db.delete(prior);db.flush()
        value=operation()
        exp=utc(datetime.fromisoformat(value['expires_at'])) if value.get('expires_at') else expiry()
        insert(db,Idempotency,account,value,key=key,route=route,request_hash=hashed,expires_at=exp)
        return value
    def page(db,model,account,limit=25,cursor=None,parent=None):
        if not 1<=limit<=100:raise HTTPException(422,'limit must be 1–100')
        stmt=select(model).where(model.owner_id==account.id,model.expires_at>now())
        if parent and hasattr(model,'offer_id'):stmt=stmt.where(model.offer_id==parent)
        elif parent and hasattr(model,'idea_id'):stmt=stmt.where(model.idea_id==parent)
        elif parent and hasattr(model,'score_id'):stmt=stmt.where(model.score_id==parent)
        if cursor:
            marker=owned(db,model,cursor,account)
            from sqlalchemy import or_,and_
            stmt=stmt.where(or_(model.created_at>marker.created_at,and_(model.created_at==marker.created_at,model.id>marker.id)))
        data=db.scalars(stmt.order_by(model.created_at,model.id).limit(limit+1)).all()
        return {'items':[dump(x) for x in data[:limit]],'next_cursor':data[limit-1].id if len(data)>limit else None}
    def latest_review(db,e):
        r=db.scalar(select(Review).where(Review.evidence_id==e.id,Review.expires_at>now()).order_by(Review.created_at.desc(),Review.id.desc()))
        return r.payload if r else {'action':'pending'}
    def add_evidence(db,account,payload,artifact_hash=None):
        offer=owned(db,Offer,payload.offer_id,account)
        if payload.geography!=offer.payload['geography'] or payload.audience!=offer.payload['audience']:
            raise HTTPException(422,'Evidence geography/audience must match the offer version')
        if payload.currency and payload.currency!=offer.payload['currency']:raise HTTPException(422,'Currency mismatch; manual FX normalization required')
        try:level_for(payload.criterion,payload.measurement,offer.payload['product_type']=='b2b_service',now())
        except ValueError as exc:raise HTTPException(422,str(exc))
        parent=None
        if payload.supersedes_id:
            parent=owned(db,Evidence,payload.supersedes_id,account)
            if parent.offer_id!=offer.id or parent.payload['criterion']!=payload.criterion:raise HTTPException(422,'Supersession must stay in the same offer/criterion')
        data=payload.model_dump(mode='json');key=digest({k:data[k] for k in ['offer_id','criterion','source','source_ref','observed_at','metric','measurement','excerpt']})
        duplicate=db.scalar(select(Evidence).where(Evidence.observation_key==key,Evidence.owner_id==account.id,Evidence.expires_at>now()))
        if duplicate:raise HTTPException(409,'Duplicate observation; use the existing evidence record')
        exp=expiry(account,offer,parent)
        if payload.origin_expires_at:exp=min(exp,payload.origin_expires_at)
        if exp<=now():raise HTTPException(422,'Imported record retention already expired')
        e=Evidence(owner_id=account.id,payload=data,offer_id=offer.id,expires_at=exp,artifact_hash=artifact_hash or digest(data),observation_key=key)
        db.add(e);db.flush();audit(db,account,'evidence.created',e)
        return e

    from backend.auth_routes import install_auth
    install_auth(app,settings,db_session,owner,throttle,audit)

    @app.get('/api/v1/health')
    def health():return {'status':'ok','milestone':'M8','rule_version':RULE_VERSION}
    @app.get('/api/v1/ready')
    def ready(db: Session=Depends(db_session,scope='function')):
        try:db.execute(text('SELECT 1'))
        except Exception:raise HTTPException(503,'Database unavailable')
        return {'status':'ready'}

    @app.post('/api/v1/auth/session')
    def login(body: Login,request: Request,response: Response,db: Session=Depends(db_session,scope='function')):
        if request.headers.get('origin') not in (settings.origin,*settings.additional_origins):raise HTTPException(403,'Same-origin login required')
        # One IP+account-independent bucket prevents email enumeration and distributed email guessing.
        throttle(('login',request.client.host if request.client else 'local'),5,900)
        account=db.scalar(select(Owner).where(Owner.email==body.email.strip().lower(),Owner.expires_at>now()).with_for_update())
        valid=verify(body.password,account.password_hash if account else None)
        if not account or not valid:raise HTTPException(401,'Invalid email or password')
        token=secret();csrf=secret()
        db.add(LoginSession(id=token_hash(token),owner_id=account.id,csrf_hash=token_hash(csrf),expires_at=min(now()+timedelta(hours=12),utc(account.expires_at))))
        response.set_cookie('pive_session',token,httponly=True,secure=settings.secure_cookies,samesite='lax',max_age=43200,path='/')
        response.set_cookie('pive_csrf',csrf,httponly=False,secure=settings.secure_cookies,samesite='lax',max_age=43200,path='/')
        audit(db,account,'auth.login')
        return {'email':account.email,'csrf_token':csrf}
    @app.get('/api/v1/auth/session')
    def current(account=Depends(owner)):return {'email':account.email,'rule_version':RULE_VERSION}
    @app.delete('/api/v1/auth/session')
    def logout(request: Request,response: Response,account=Depends(owner),db: Session=Depends(db_session,scope='function')):
        db.delete(request.state.login_session);audit(db,account,'auth.logout')
        response.delete_cookie('pive_session');response.delete_cookie('pive_csrf');return {'ok':True}

    @app.get('/api/v1/portfolio')
    def portfolio(q: str='',product_type: str='',geography: str='',stage: str='',pcvi_min: Decimal | None=None,eci_min: Decimal | None=None,spend_max: int | None=None,archived: bool=False,limit: int=25,cursor: str | None=None,account=Depends(owner),db: Session=Depends(db_session,scope='function')):
        # M1 has no paid calls; spend is exactly zero, not estimated provider usage.
        ideas=db.scalars(select(Idea).where(Idea.owner_id==account.id,Idea.expires_at>now()).order_by(Idea.created_at,Idea.id)).all()
        out=[]
        for idea in ideas:
            offer=db.scalar(select(Offer).where(Offer.idea_id==idea.id,Offer.expires_at>now()).order_by(Offer.version.desc()))
            if not offer or bool(idea.archived)!=archived:continue
            b=offer.payload
            latest=db.scalar(select(Score).where(Score.offer_id==offer.id,Score.expires_at>now()).order_by(Score.created_at.desc(),Score.id.desc()))
            s=latest.payload if latest else None
            if q and q.casefold() not in (b['name']+' '+b['audience']).casefold():continue
            if product_type and b['product_type']!=product_type:continue
            if geography and b['geography']!=geography:continue
            if stage and (s['recommendation'] if s else 'UNSCORED')!=stage:continue
            if pcvi_min is not None and (not s or Decimal(s['pcvi'])<pcvi_min):continue
            if eci_min is not None and (not s or Decimal(s['eci'])<eci_min):continue
            idea_spend=sum(r.actual_minor or 0 for r in db.scalars(select(ResearchReservation).where(ResearchReservation.owner_id==account.id,ResearchReservation.idea_ref==idea.id,ResearchReservation.expires_at>now())).all())
            if spend_max is not None and idea_spend>spend_max:continue
            out.append({'id':idea.id,'offer':dump(offer),'revision':idea.revision,'archived':bool(idea.archived),'score':dump(latest) if latest else None,'spend_inr_minor':idea_spend})
        if cursor:
            indices=[i for i,x in enumerate(out) if x['id']==cursor]
            if not indices:raise HTTPException(422,'Cursor does not match current filters')
            out=out[indices[0]+1:]
        if not 1<=limit<=100:raise HTTPException(422,'limit must be1–100')
        return {'items':out[:limit],'next_cursor':out[limit-1]['id'] if len(out)>limit else None}
    @app.post('/api/v1/ideas')
    def create_idea(body: Brief,request: Request,account=Depends(owner),db: Session=Depends(db_session,scope='function')):
        def op():
            idea=insert(db,Idea,account,{'name':body.name})
            offer=insert(db,Offer,account,body.model_dump(mode='json'),[idea],idea_id=idea.id,version=1)
            audit(db,account,'idea.created',idea);return {'id':idea.id,'offer':dump(offer),'expires_at':utc(idea.expires_at).isoformat()}
        return mutation(request,db,account,body.model_dump(mode='json'),op)
    @app.get('/api/v1/ideas')
    def ideas(limit: int=25,cursor: str | None=None,account=Depends(owner),db: Session=Depends(db_session,scope='function')):return page(db,Idea,account,limit,cursor)
    @app.get('/api/v1/ideas/{id}')
    def idea_get(id: str,account=Depends(owner),db: Session=Depends(db_session,scope='function')):return dump(owned(db,Idea,id,account))
    @app.patch('/api/v1/ideas/{id}')
    def archive(id: str,body: ArchiveInput,request: Request,account=Depends(owner),db: Session=Depends(db_session,scope='function')):
        def op():
            obj=owned(db,Idea,id,account)
            if request.headers.get('if-match')!=str(obj.revision):raise HTTPException(412,'Refresh the idea before editing')
            obj.archived=int(body.archived);obj.revision+=1;db.flush();audit(db,account,'idea.archived' if body.archived else 'idea.restored',obj);return dump(obj)
        return mutation(request,db,account,body.model_dump(),op)
    @app.delete('/api/v1/ideas/{id}')
    def delete_draft(id: str,request: Request,account=Depends(owner),db: Session=Depends(db_session,scope='function')):
        def op():
            obj=owned(db,Idea,id,account)
            offers=db.scalars(select(Offer).where(Offer.idea_id==id)).all()
            if any(db.scalar(select(func.count()).select_from(Evidence).where(Evidence.offer_id==o.id)) or db.scalar(select(func.count()).select_from(Score).where(Score.offer_id==o.id)) for o in offers):raise HTTPException(409,'Referenced ideas can be archived, not deleted')
            # Draft deletion is explicitly permitted; no immutable accepted content is present.
            from sqlalchemy import delete
            for o in offers:db.execute(delete(Hypothesis).where(Hypothesis.offer_id==o.id))
            db.execute(delete(Offer).where(Offer.idea_id==id));db.delete(obj);audit(db,account,'idea.draft_deleted',metadata={'id':id})
            return {'deleted':id}
        return mutation(request,db,account,{'id':id},op)
    @app.get('/api/v1/offers')
    def offers(idea_id: str | None=None,limit: int=25,cursor: str | None=None,account=Depends(owner),db: Session=Depends(db_session,scope='function')):return page(db,Offer,account,limit,cursor,idea_id)
    @app.get('/api/v1/offers/{id}')
    def offer_get(id: str,account=Depends(owner),db: Session=Depends(db_session,scope='function')):return dump(owned(db,Offer,id,account))
    @app.post('/api/v1/ideas/{id}/offers')
    def version_offer(id: str,body: Brief,request: Request,account=Depends(owner),db: Session=Depends(db_session,scope='function')):
        def op():
            idea=owned(db,Idea,id,account)
            # Lock catalog parent, serializing offer-version allocation in PostgreSQL.
            db.scalar(select(Idea).where(Idea.id==id).with_for_update())
            n=db.scalar(select(func.max(Offer.version)).where(Offer.idea_id==id)) or 0
            offer=insert(db,Offer,account,body.model_dump(mode='json'),[idea],idea_id=id,version=n+1)
            audit(db,account,'offer.versioned',offer);return dump(offer)
        return mutation(request,db,account,body.model_dump(mode='json'),op)
    @app.get('/api/v1/hypotheses')
    def hypotheses(offer_id: str | None=None,limit: int=25,cursor: str | None=None,account=Depends(owner),db: Session=Depends(db_session,scope='function')):return page(db,Hypothesis,account,limit,cursor,offer_id)
    @app.post('/api/v1/hypotheses')
    def hypothesis(body: HypothesisInput,request: Request,account=Depends(owner),db: Session=Depends(db_session,scope='function')):
        def op():
            o=owned(db,Offer,body.offer_id,account)
            if body.criterion not in WEIGHTS:raise HTTPException(422,'Unknown criterion')
            h=insert(db,Hypothesis,account,body.model_dump(),[o],offer_id=o.id);audit(db,account,'hypothesis.created',h);return dump(h)
        return mutation(request,db,account,body.model_dump(),op)

    @app.get('/api/v1/evidence')
    def evidence_list(offer_id: str | None=None,limit: int=25,cursor: str | None=None,account=Depends(owner),db: Session=Depends(db_session,scope='function')):
        result=page(db,Evidence,account,limit,cursor,offer_id)
        for item in result['items']:item['review']=latest_review(db,db.get(Evidence,item['id']))
        return result
    @app.get('/api/v1/evidence/{id}')
    def evidence_get(id: str,account=Depends(owner),db: Session=Depends(db_session,scope='function')):
        e=owned(db,Evidence,id,account)
        return {**dump(e),'review':latest_review(db,e)}
    @app.post('/api/v1/evidence')
    def evidence_add(body: EvidenceInput,request: Request,account=Depends(owner),db: Session=Depends(db_session,scope='function')):
        return mutation(request,db,account,body.model_dump(mode='json'),lambda:dump(add_evidence(db,account,body)))
    @app.post('/api/v1/evidence/{id}/reviews')
    def review(id: str,body: ReviewInput,request: Request,account=Depends(owner),db: Session=Depends(db_session,scope='function')):
        def op():
            e=owned(db,Evidence,id,account)
            if body.action=='approve':
                duplicates=db.scalars(select(Evidence).where(Evidence.owner_id==account.id,Evidence.offer_id==e.offer_id,Evidence.id!=id,Evidence.expires_at>now())).all()
                for other in duplicates:
                    samegroup=e.payload.get('duplicate_group') and e.payload.get('duplicate_group')==other.payload.get('duplicate_group')
                    if (e.observation_key==other.observation_key or samegroup) and latest_review(db,other).get('action')=='approve' and e.payload.get('supersedes_id')!=other.id:
                        raise HTTPException(409,'Duplicate group already has approved evidence; supersede or withdraw it')
            r=insert(db,Review,account,{**body.model_dump(),'reviewer':account.id},[e],evidence_id=id)
            audit(db,account,'evidence.'+body.action,r);return dump(r)
        return mutation(request,db,account,body.model_dump(),op)
    @app.delete('/api/v1/evidence/{id}')
    def withdraw(id: str,request: Request,account=Depends(owner),db: Session=Depends(db_session,scope='function')):
        def op():
            e=owned(db,Evidence,id,account);r=insert(db,Review,account,{'action':'withdraw','reason':'Owner withdrawal','reviewer':account.id},[e],evidence_id=id);audit(db,account,'evidence.withdraw',r);return dump(r)
        return mutation(request,db,account,{'id':id},op)
    @app.post('/api/v1/imports')
    async def preview_import(request: Request,file: UploadFile=File(...),account=Depends(owner),db: Session=Depends(db_session,scope='function')):
        suffix=(file.filename or '').lower().rsplit('.',1)[-1]
        if suffix not in {'csv','json'}:raise HTTPException(415,'M1 accepts UTF-8 CSV or JSON only')
        chunks=[];size=0
        while block:=await file.read(65536):
            size+=len(block)
            if size>10*1024*1024:raise HTTPException(413,'Maximum upload10 MiB')
            chunks.append(block)
        raw=b''.join(chunks)
        try:
            text=raw.decode('utf-8-sig')
            parsed=json.loads(text) if suffix=='json' else list(csv.DictReader(io.StringIO(text)))
            if not isinstance(parsed,list) or len(parsed)>10000:raise ValueError('Array of at most10,000 rows required')
        except (ValueError,UnicodeError,csv.Error):raise HTTPException(422,'Invalid UTF-8 JSON array or CSV')
        def op():
            errors=[];valid=[];parents=[];seen=set();origin_expiries=[]
            for n,row in enumerate(parsed,1):
                try:
                    if not isinstance(row,dict):raise ValueError('Row must be an object')
                    if isinstance(row.get('measurement'),str):row={**row,'measurement':json.loads(row['measurement'])}
                    e=EvidenceInput.model_validate(row);o=owned(db,Offer,e.offer_id,account)
                    if e.origin_expires_at:
                        if e.origin_expires_at<=now():raise ValueError('Original record retention expired')
                        origin_expiries.append(e.origin_expires_at)
                    if e.geography!=o.payload['geography'] or e.audience!=o.payload['audience']:raise ValueError('Offer scope mismatch')
                    level_for(e.criterion,e.measurement,o.payload['product_type']=='b2b_service',now())
                    rowhash=digest(e.model_dump(mode='json'))
                    if rowhash in seen:raise ValueError('Duplicate row within file')
                    seen.add(rowhash);valid.append(e.model_dump(mode='json'));parents.append(o)
                except (ValidationError,ValueError,HTTPException) as exc:
                    errors.append({'row':n,'reason':str(exc.detail) if isinstance(exc,HTTPException) else 'Invalid evidence fields: '+str(exc).split('\n')[0]})
            from hashlib import sha256
            exp=min([expiry(*parents)]+origin_expiries)
            imp=insert(db,Import,account,{'filename':file.filename,'raw_utf8':text,'sha256':sha256(raw).hexdigest(),'rows':valid,'errors':errors,'count':len(parsed),'state':'preview'},parents,expires_at=exp)
            audit(db,account,'import.preview',imp)
            return {'id':imp.id,'valid_rows':len(valid),'errors':errors,'expires_at':utc(imp.expires_at).isoformat()}
        return mutation(request,db,account,{'file_sha256':digest(text),'filename':file.filename},op)
    @app.get('/api/v1/imports/{id}')
    def import_get(id: str,account=Depends(owner),db: Session=Depends(db_session,scope='function')):
        obj=owned(db,Import,id,account)
        return {'id':obj.id,'count':obj.payload['count'],'valid_rows':len(obj.payload['rows']),'errors':obj.payload['errors'],'expires_at':utc(obj.expires_at).isoformat()}
    @app.post('/api/v1/imports/{id}/commit')
    def import_commit(id: str,request: Request,account=Depends(owner),db: Session=Depends(db_session,scope='function')):
        def op():
            obj=owned(db,Import,id,account)
            if obj.payload['errors']:raise HTTPException(409,'Fix rejected rows and preview again; partial commits are not implicit')
            existing=db.scalar(select(Audit).where(Audit.owner_id==account.id,Audit.payload['action'].as_string()=='import.committed',Audit.payload['entity_id'].as_string()==id))
            if existing:raise HTTPException(409,'Import already committed')
            ids=[]
            for row in obj.payload['rows']:
                e=EvidenceInput.model_validate(row)
                e.origin_expires_at=min(e.origin_expires_at or utc(obj.expires_at),utc(obj.expires_at))
                ids.append(add_evidence(db,account,e,obj.payload['sha256']).id)
            audit(db,account,'import.committed',obj)
            return {'id':id,'evidence_ids':ids,'expires_at':utc(obj.expires_at).isoformat()}
        return mutation(request,db,account,{'id':id},op)

    @app.post('/api/v1/scores/recalculate')
    def recalculate(body: ComputeInput,request: Request,account=Depends(owner),db: Session=Depends(db_session,scope='function')):
        def op():
            db.scalar(select(Owner).where(Owner.id==account.id).with_for_update())
            o=owned(db,Offer,body.offer_id,account);cutoff=utc(body.cutoff_at)
            if cutoff>now():raise HTTPException(422,'Cutoff cannot be in the future')
            if len(set(body.evidence_ids))!=len(body.evidence_ids):raise HTTPException(422,'Duplicate evidence IDs')
            rows=[];parents=[o]
            for eid in body.evidence_ids:
                e=owned(db,Evidence,eid,account)
                if e.offer_id!=o.id:raise HTTPException(422,'Evidence from another offer version')
                commercial_source_current(db,account,e.payload)
                r=latest_review(db,e)
                if r.get('action')!='approve':raise HTTPException(422,'Selected evidence must be owner approved')
                superseding=db.scalars(select(Evidence).where(Evidence.offer_id==o.id,Evidence.expires_at>now())).all()
                if any(s.payload.get('supersedes_id')==e.id and latest_review(db,s).get('action')=='approve' for s in superseding):raise HTTPException(409,'Evidence superseded by an approved amendment')
                rows.append({**dump(e),'review':r});parents.append(e)
            # Commercial critical facts derived from reviewed, eligible measurements.
            bycriterion={}
            for row in rows:bycriterion.setdefault(row['payload']['criterion'],[]).append(row)
            commercial={}
            for criterion in ['willingness','economics','repeatability']:
                candidates=bycriterion.get(criterion,[])
                if len(candidates)==1:
                    candidate=candidates[0];r=candidate['review'];p=candidate['payload']
                    m=EvidenceInput.model_validate(p).measurement
                    valid_scope=p['geography']==o.payload['geography'] and p['audience']==o.payload['audience']
                    if valid_scope and utc(datetime.fromisoformat(p['observed_at']))<=cutoff and Decimal(str(r.get('p',0)))>0 and Decimal(str(r.get('t',0)))>0 and r.get('a')==1:
                        try:l,reason=level_for(criterion,m,o.payload['product_type']=='b2b_service',cutoff)
                        except ValueError as exc:raise HTTPException(422,str(exc))
                        if l is not None:commercial[criterion]=(l,m)
            willing=commercial.get('willingness');econ=commercial.get('economics');repeat=commercial.get('repeatability')
            critical=not willing or (not econ and willing[0]!=0)
            failed=0
            if repeat:failed=len(repeat[1].cohort_ids)-len(repeat[1].successful_cohort_ids)
            context={'critical_missing':critical,'failed_test_count':failed,'no_feasible_change':body.no_feasible_change and bool(body.attestation_notes),'reconciled':bool(willing and (econ or willing[0]==0)),
                     'successful_paid_cohort':bool(repeat and repeat[0]>=1),'realized_positive_contribution':bool(econ and econ[1].contribution>0 and econ[1].costs_documented and econ[1].cost_basis=='actual'),
                     'delivery_ready':body.delivery_ready,'legal_ready':body.legal_ready,'attestation_notes':body.attestation_notes}
            try:calculated=score(o.payload,rows,cutoff,context)
            except ValueError as exc:raise HTTPException(422,str(exc))
            snapshot={'offer':o.payload,'offer_id':o.id,'offer_version':o.version,'evidence':rows,'cutoff_at':cutoff.isoformat(),'rule_version':RULE_VERSION,'context':context}
            obj=insert(db,Score,account,{**calculated,'input_snapshot':snapshot,'input_sha256':digest(snapshot),'cutoff_at':cutoff.isoformat()},parents,offer_id=o.id)
            audit(db,account,'score.created',obj);return dump(obj)
        return mutation(request,db,account,body.model_dump(mode='json'),op)
    @app.get('/api/v1/scores')
    def score_list(offer_id: str | None=None,limit: int=25,cursor: str | None=None,account=Depends(owner),db: Session=Depends(db_session,scope='function')):return page(db,Score,account,limit,cursor,offer_id)
    @app.get('/api/v1/scores/{id}')
    def score_get(id: str,account=Depends(owner),db: Session=Depends(db_session,scope='function')):return dump(owned(db,Score,id,account))
    @app.post('/api/v1/decisions')
    def decision(body: DecisionInput,request: Request,account=Depends(owner),db: Session=Depends(db_session,scope='function')):
        def op():
            db.scalar(select(Owner).where(Owner.id==account.id).with_for_update())
            s=owned(db,Score,body.score_id,account);p=s.payload
            allowed={'PARK','PIVOT','EXCEPTION'}
            if p['recommendation']=='NO_GO_ELIGIBLE':allowed.add('NO_GO')
            if p.get('eligible_gate'):allowed.add(p['eligible_gate'])
            if body.action not in allowed:raise HTTPException(409,'Computed gates do not permit this decision')
            if body.action=='EXCEPTION' and not body.exception_reason:raise HTTPException(422,'Exception requires a separate reason and scope')
            if body.action in {'GO_PILOT','GO_SCALE','NO_GO'}:
                # Reject stale approval after evidence changed/withdrawn/superseded.
                for old in p['input_snapshot']['evidence']:
                    e=owned(db,Evidence,old['id'],account)
                    commercial_source_current(db,account,e.payload)
                    if latest_review(db,e)!=old['review']:raise HTTPException(409,'Evidence review changed; recalculate before approval')
                    possible=db.scalars(select(Evidence).where(Evidence.offer_id==s.offer_id,Evidence.expires_at>now())).all()
                    if any(x.payload.get('supersedes_id')==e.id and latest_review(db,x).get('action')=='approve' for x in possible):raise HTTPException(409,'Evidence superseded; recalculate before approval')
                newest=db.scalar(select(Score).where(Score.offer_id==s.offer_id,Score.expires_at>now()).order_by(Score.created_at.desc(),Score.id.desc()))
                if newest.id!=s.id:raise HTTPException(409,'Approve only the latest score for this offer version')
            obj=insert(db,Decision,account,{**body.model_dump(),'computed_recommendation':p['recommendation'],'approved_by':account.id,'approved_at':now().isoformat()},[s],score_id=s.id)
            audit(db,account,'decision.created',obj);return dump(obj)
        return mutation(request,db,account,body.model_dump(),op)
    @app.get('/api/v1/decisions')
    def decisions(score_id: str | None=None,limit: int=25,cursor: str | None=None,account=Depends(owner),db: Session=Depends(db_session,scope='function')):return page(db,Decision,account,limit,cursor,score_id)
    @app.get('/api/v1/audit-events')
    def audits(limit: int=25,cursor: str | None=None,account=Depends(owner),db: Session=Depends(db_session,scope='function')):return page(db,Audit,account,limit,cursor)
    @app.get('/api/v1/settings')
    def get_settings(account=Depends(owner)):
        return {'commercial_connectors':commercial_health(),'market_connectors':market_health(),'research_connectors':research_health(settings),'rule_version':RULE_VERSION,'weights':WEIGHTS,'retention':{'days':90,'clock':'record_creation','derived':'earliest_source_expiry','source_code_and_specs':'excluded','exports':'external copies must be removed by owner at their embedded expiry'},'auth':{'mechanism':'email_password','idle_minutes':30,'absolute_hours':12,'recovery':'email_reset_or_local_administrator','signup':'email_verification_required','password_minimum':8,'password_maximum':256,'verification_minutes':30,'reset_minutes':15},'connectors':[{'provider':p,'status':'unavailable','secret_reference':None} for p in ['Gemini','OpenAI','Google Ads','YouTube','Drive','Trends','Meta','Razorpay','n8n']],'enhancements':[{'id':'ENH-04','name':'AI idea refinement','milestone':'M2','status':'implemented mock/manual; live disabled'},{'id':'ENH-05','name':'Gmail OAuth','status':'deferred'}]}
    @app.get('/api/v1/usage')
    def usage(account=Depends(owner),db:Session=Depends(db_session,scope='function')):return research_usage(db,account)|{'paid_connectors_enabled':settings.allow_paid_research}
    @app.get('/api/v1/rule-sets')
    def rules(account=Depends(owner)):return {'version':RULE_VERSION,'weights':WEIGHTS,'approval_basis':'PRD v1.1 and owner chat decisions','immutable':True}
    @app.get('/api/v1/export')
    def export(account=Depends(owner),db: Session=Depends(db_session,scope='function')):
        data={}
        for cls in [Idea,Offer,Hypothesis,Evidence,Review,Score,Decision,Audit,Import,Rule,ResearchRun,ResearchBudget,ResearchReservation,ResearchCost,ResearchClaim,IdeaSuggestion,SuggestionReview,ResearchDocument,MarketPlan,MarketArtifact,MarketObservation,Experiment,Cohort,ExperimentEvent,CommercialImport,CommercialRecord,AnalyticsSnapshot,PaymentConnection,PaymentEvent,PaymentBinding,PaymentReconciliation,CalibrationForecast,CalibrationOutcome,CalibrationReport]:
            data[cls.__tablename__]=[(calibration_api['report_view'](db,account,x) if cls==CalibrationReport else dump(x)) for x in db.scalars(select(cls).where(cls.owner_id==account.id,cls.expires_at>now())).all()]
        # No owner hashes/sessions/credentials are exported.
        return {'format':'pive-m8-export','generated_at':now().isoformat(),'retention_days':90,'notice':'Downloaded files must be deleted by owner at embedded record expiries; export does not restart retention.','data':data}
    @app.post('/api/v1/retention/purge')
    def purge(request: Request,account=Depends(owner),db: Session=Depends(db_session,scope='function')):
        return mutation(request,db,account,{},lambda:{'counts':purge_expired(db)})
    # Explicit development contract, authenticated; excludes future connectors/experiment routes.
    @app.get('/api/v1/openapi.json')
    def contract(account=Depends(owner)):return app.openapi()
    research_api=install_research(app,settings,engine,db_session,owner,mutation,page,add_evidence)
    install_market(app,db_session,owner,mutation,page,add_evidence,latest_review)
    install_commercial(app,db_session,owner,mutation,page,add_evidence)
    install_payments(app,settings,db_session,owner,mutation)
    calibration_api=install_calibration(app,db_session,owner,mutation,page)
    app.state.maintenance_tick=research_api['tick']
    @app.get('/api/v1/internal/maintenance')
    def scheduled_maintenance(request:Request):
        if not settings.serverless:raise HTTPException(404,'Not found')
        if len(settings.cron_secret)<32:raise HTTPException(503,'Maintenance credential not configured')
        expected='Bearer '+settings.cron_secret
        if not secrets.compare_digest(request.headers.get('authorization',''),expected):raise HTTPException(401,'Maintenance authorization required')
        app.state.maintenance_tick()
        with Session(engine) as db:counts=purge_expired(db)
        return {'status':'ok','research_recovery_checked':True,'expired_rows_removed':sum(counts.values())}
    return app

app=create_app()
