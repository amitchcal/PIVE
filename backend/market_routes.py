import json,hashlib
from datetime import datetime,timedelta
from decimal import Decimal
from fastapi import Depends,Request,UploadFile,File,Form
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session
from backend.domain import now,utc,EvidenceInput,score
from backend.storage import Offer,Owner,Evidence,Review,dump
from backend.market_storage import MarketPlan,MarketArtifact,MarketObservation
from backend.market_contracts import PlanInput,ScopeInput,ManualObservation,MarketPromotion
from backend.market_parsers import parse_market
from backend.research_documents import parse_export
from backend.research_storage import ResearchDocument
from backend.research_core import ResearchError,get_owned,add,log

def freshness(row,cutoff=None):
    at=cutoff or now();p=row.payload;days=180 if p['category'] in {'pain','competitor','price','alternative'} else 90
    age=Decimal(str((at-utc(datetime.fromisoformat(p['scope']['observed_at']))).total_seconds()))/Decimal(86400)
    state='expired' if age>days else 'near_expiry' if age>Decimal(days)*Decimal('.75') else 'current'
    return {'state':state,'validity_days':days,'refresh_due':state!='current','cache_ttl_hours':24,'note':'Freshness is not approval, source truth or a new score. Reimporting does not refresh the observation date.'}

def connector_health():
    return [{'provider':p,'status':'unavailable','live_enabled':False,'manual_available':True,'fixture_contract_testable':p in {'google_ads','youtube','google_drive'},'reason':'Live access not approved/configured; use owner exports or observations','secret_reference':None} for p in ['google_ads','youtube','google_drive','trends','meta_ad_library']]

def install_market(app,db_session,owner,mutation,page,add_evidence,latest_review):
    dep=Depends(db_session,scope='function')
    def scoped(db,account,body):
        offer=get_owned(db,Offer,body.offer_id,account)
        if body.geography!=offer.payload['geography'] or body.audience!=offer.payload['audience']:raise ResearchError('MARKET_SCOPE_MISMATCH',422)
        return offer

    @app.get('/api/v1/market/connectors')
    def connectors(account=Depends(owner)):return {'items':connector_health(),'paid_calls_enabled':False,'manual_fallback':'CSV/JSON/UTF-8 reports or original-source observations'}

    @app.post('/api/v1/market/connectors/{provider}/collect')
    def collect(provider:str,request:Request,account=Depends(owner)):
        # No generic proxy, credential discovery, API job or paid dispatch is wired to this route.
        if provider not in {'google_ads','youtube','google_drive','trends','meta_ad_library'}:raise ResearchError('UNKNOWN_MARKET_CONNECTOR',404)
        raise ResearchError('MARKET_LIVE_ACCESS_NOT_APPROVED_USE_MANUAL_IMPORT',403)

    @app.get('/api/v1/market/plan-draft')
    def draft(offer_id:str,account=Depends(owner),db:Session=dep):
        o=get_owned(db,Offer,offer_id,account).payload
        return {'hypothesis':f"Unvalidated: {o['audience']} experience {o['problem']} and may value {o['outcome']}."[:2000],'queries':[f"{o['audience']} {o['problem']} alternatives"[:500],f"{o['name']} pricing {o['geography']}"[:500]],'success_signal':'Specify the relevant dated metric, qualified sample and prospective threshold before collection.','sources':['trends','manual'],'ceiling_inr_minor':0,'method':'Deterministic draft from owner brief; no AI call or market finding'}

    @app.post('/api/v1/market/plans')
    def plan(body:PlanInput,request:Request,account=Depends(owner),db:Session=dep):
        def op():
            offer=get_owned(db,Offer,body.offer_id,account)
            row=add(db,MarketPlan,account,body.model_dump(mode='json')|{'approval_at':now().isoformat(),'status':'approved_manual_plan','offer_version':offer.version,'dispatch_authorized':False},[offer],offer_id=offer.id)
            log(db,account,'market.plan_approved',row);return dump(row)
        return mutation(request,db,account,body.model_dump(mode='json'),op)

    @app.get('/api/v1/market/plans')
    def plans(offer_id:str,limit:int=25,cursor:str|None=None,account=Depends(owner),db:Session=dep):return page(db,MarketPlan,account,limit,cursor,offer_id)

    @app.post('/api/v1/market/imports')
    async def imports(request:Request,scope_json:str=Form(...),file:UploadFile=File(...),account=Depends(owner),db:Session=dep):
        try:body=ScopeInput.model_validate_json(scope_json)
        except (ValidationError,ValueError):raise ResearchError('INVALID_MARKET_IMPORT_SCOPE',422)
        offer=scoped(db,account,body);raw=bytearray()
        while chunk:=await file.read(65536):
            raw.extend(chunk)
            if len(raw)>10*1024*1024:raise ResearchError('MARKET_FILE_TOO_LARGE',413)
        normalized,text=parse_market(file.filename or '',bytes(raw),body);sha=hashlib.sha256(raw).hexdigest()
        def op():
            db.scalar(select(Owner).where(Owner.id==account.id).with_for_update())
            previous=db.scalars(select(MarketArtifact).where(MarketArtifact.owner_id==account.id,MarketArtifact.offer_id==offer.id,MarketArtifact.artifact_hash==sha,MarketArtifact.expires_at>now())).all()
            if previous:raise ResearchError('MARKET_ORIGINAL_ALREADY_IMPORTED')
            exp=min(utc(offer.expires_at),body.observed_at+timedelta(days=30)) if body.provider=='youtube' else utc(offer.expires_at)
            if exp<=now():raise ResearchError('YOUTUBE_SOURCE_REFRESH_OR_DELETION_REQUIRED',422)
            scope=body.model_dump(mode='json');row=add(db,MarketArtifact,account,{'scope':scope,'filename':(file.filename or '')[:200],'raw_utf8':text,'raw_redacted':body.provider=='youtube','original_sha256':sha,'status':'unverified_owner_export','row_count':len(normalized)},[offer],offer_id=offer.id,artifact_hash=sha,expires_at=exp)
            ids=[]
            for item in normalized:
                obs=add(db,MarketObservation,account,item|{'scope':scope,'verification_status':'unverified','artifact_sha256':sha},[row],offer_id=offer.id,artifact_id=row.id);ids.append(obs.id)
            log(db,account,'market.imported',row)
            return {'id':row.id,'observation_ids':ids,'rows':len(ids),'expires_at':utc(row.expires_at).isoformat(),'status':'unverified_no_score_change'}
        return mutation(request,db,account,{'scope':body.model_dump(mode='json'),'sha256':sha},op)

    @app.get('/api/v1/market/imports/{id}')
    def artifact(id:str,account=Depends(owner),db:Session=dep):return dump(get_owned(db,MarketArtifact,id,account))

    @app.post('/api/v1/market/imports/{id}/research-document')
    def research_document(id:str,request:Request,account=Depends(owner),db:Session=dep):
        def op():
            row=get_owned(db,MarketArtifact,id,account)
            if row.payload['scope']['provider']!='google_drive':raise ResearchError('ONLY_DRIVE_REPORTS_USE_THIS_PATH',422)
            payload=parse_export('drive-report.txt',row.payload['raw_utf8'].encode())|{'offer_id':row.offer_id,'provider_label':'Owner-downloaded Drive report','market_artifact_id':row.id,'original_sha256':row.artifact_hash,'drive_metadata':row.payload['scope']}
            report=add(db,ResearchDocument,account,payload,[row],offer_id=row.offer_id);log(db,account,'market.drive_linked_to_research',report);return dump(report)
        return mutation(request,db,account,{'id':id},op)

    @app.post('/api/v1/market/observations')
    def manual(body:ManualObservation,request:Request,account=Depends(owner),db:Session=dep):
        def op():
            offer=scoped(db,account,body);scope=ScopeInput.model_validate({k:v for k,v in body.model_dump(mode='json').items() if k in ScopeInput.model_fields}).model_dump(mode='json')
            row=add(db,MarketObservation,account,{'scope':scope,'category':body.category,'title':body.title,'excerpt':body.excerpt,'price_minor':body.price_minor,'currency':body.currency,'price_basis':body.price_basis,'kind':'manual_observation','unit':'qualitative_context','score_eligible':False,'verification_status':'unverified','interpretation':'Owner observation; competitor advertising/asking price is not evidence of sales or willingness to pay.'},[offer],offer_id=offer.id)
            log(db,account,'market.manual_observation',row);return dump(row)
        return mutation(request,db,account,body.model_dump(mode='json'),op)

    @app.get('/api/v1/market/observations')
    def observations(offer_id:str,limit:int=25,cursor:str|None=None,account=Depends(owner),db:Session=dep):
        result=page(db,MarketObservation,account,limit,cursor,offer_id)
        for r in result['items']:r['freshness']=freshness(db.get(MarketObservation,r['id']))
        return result

    @app.post('/api/v1/market/observations/{id}/promote')
    def promote(id:str,body:MarketPromotion,request:Request,account=Depends(owner),db:Session=dep):
        def op():
            row=get_owned(db,MarketObservation,id,account);p=row.payload;s=p['scope'];offer=get_owned(db,Offer,row.offer_id,account)
            if p['kind']!='keyword_historical_metrics' or not p.get('score_eligible') or offer.payload['product_type']=='b2b_service':raise ResearchError('CONTEXT_ONLY_SOURCE_NOT_ELIGIBLE_FOR_AUTOMATIC_METRIC_MAPPING',422)
            if freshness(row)['state']=='expired':raise ResearchError('MARKET_SOURCE_EXPIRED_REFRESH_OR_COLLECT_NEW_EVIDENCE',422)
            e=EvidenceInput(offer_id=offer.id,criterion='demand',source='Google Ads owner export',source_ref=s['source_ref'],observed_at=s['observed_at'],retrieved_at=now(),geography=s['geography'],audience=s['audience'],metric=('Relevant monthly searches: '+p['keyword'])[:160],measurement={'value':p['value'],'unit':'monthly_searches','verified':True,'deduplicated':True,'qualified':True},excerpt=json.dumps({'keyword':p['keyword'],'close_variants':p['close_variants'],'avg_monthly_searches':p['value']})[:5000],limitations=(s['limitations']+' | Qualification/overlap: '+body.overlap_review_notes+' | '+body.reason)[:3000],origin_expires_at=utc(row.expires_at),extraction_method='owner_reviewed_google_ads_export')
            evidence=add_evidence(db,account,e,p['artifact_sha256']);log(db,account,'market.promoted_pending_evidence_review',evidence);return dump(evidence)
        return mutation(request,db,account,body.model_dump(mode='json'),op)

    @app.get('/api/v1/market/summary')
    def summary(offer_id:str,account=Depends(owner),db:Session=dep):
        offer=get_owned(db,Offer,offer_id,account)
        evidence=db.scalars(select(Evidence).where(Evidence.offer_id==offer.id,Evidence.owner_id==account.id,Evidence.expires_at>now())).all()
        inputs=[dump(e)|{'review':latest_review(db,e)} for e in evidence]
        result=score(offer.payload,inputs,now(),{'critical_missing':True})
        return {'offer_id':offer.id,'offer_version':offer.version,'geography':offer.payload['geography'],'audience':offer.payload['audience'],'criteria':[{'criterion':r['criterion'],'evidence_ids':r['evidence_ids'],'level':r['level'],'gaps':r['reason_codes']} for r in result['criteria'] if r['criterion'] in {'demand','pain','existing_spend','differentiation','reachability'}],'note':'Read-only evidence eligibility now; no stored score recalculated. Context cards do not fill evidence gaps.','connectors':connector_health()}
