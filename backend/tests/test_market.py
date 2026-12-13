import json,uuid
from datetime import timedelta
from types import SimpleNamespace
import httpx,pytest
from sqlalchemy import select,func,update
from sqlalchemy.orm import Session
from backend.domain import now,utc
from backend.market_storage import MarketPlan,MarketArtifact,MarketObservation
from backend.market_contracts import ScopeInput
from backend.market_routes import freshness
from backend.market_adapters import GoogleAdsAdapter,YouTubeAdapter,DriveAdapter
from backend.research_providers import ProviderFailure
from backend.storage import Evidence,Score,purge_expired
from backend.tests.conftest import post

def scope(offer,provider='trends',days=0,**kw):
    at=now()-timedelta(days=days,minutes=2)
    return dict(offer_id=offer['offer']['id'],provider=provider,source_ref='fixture:market:source',observed_at=at.isoformat(),window_start=(at-timedelta(days=365)).isoformat(),window_end=at.isoformat(),geography='India',audience='Electrical Engineers',query='Engineering templates',relevance_notes='Fictional qualified buyer and geography mapping',limitations='Fictional source, not market findings',rights_confirmed=True)|kw

def upload(client,offer,data,provider='trends',name=None,**kw):
    raw=json.dumps(data).encode() if isinstance(data,dict) else data
    return client.post('/api/v1/market/imports',data={'scope_json':json.dumps(scope(offer,provider,**kw))},files={'file':(name or ('source.csv' if provider=='trends' else 'source.json'),raw)},headers={'Idempotency-Key':str(uuid.uuid4())})

def ads(value='2000',**kw):return {'results':[{'text':'engineering templates','closeVariants':['engineer templates'],'keywordMetrics':{'avgMonthlySearches':value}}]}|kw
def series(value='100'):
    day=(now()-timedelta(days=1)).date().isoformat()
    return f'Category: All categories\n\nWeek,Engineering templates: (India)\n{day},{value}\n'.encode()
def rows(client,offer):return client.get('/api/v1/market/observations?offer_id='+offer['offer']['id']).json()['items']

def test_plan_draft_is_unvalidated_owner_editable_and_no_spend(client,offer):
    draft=client.get('/api/v1/market/plan-draft?offer_id='+offer['offer']['id']).json()
    assert 'Unvalidated' in draft['hypothesis'] and draft['ceiling_inr_minor']==0
    body={k:draft[k] for k in ['hypothesis','queries','sources','success_signal','ceiling_inr_minor']}|{'offer_id':offer['offer']['id'],'approved':True}
    assert post(client,'/market/plans',body|{'approved':False}).status_code==422
    assert post(client,'/market/plans',body|{'ceiling_inr_minor':1}).status_code==422
    saved=post(client,'/market/plans',body,'plan-once');assert saved.status_code==200,saved.text
    assert post(client,'/market/plans',body,'plan-once').json()==saved.json()
    assert saved.json()['payload']['dispatch_authorized'] is False
    assert client.get('/api/v1/research-budget').json()['reserved_minor']==0

@pytest.mark.parametrize('provider',['google_ads','youtube','google_drive','trends','meta_ad_library'])
def test_live_collection_not_implicitly_authorized(client,provider):
    assert post(client,f'/market/connectors/{provider}/collect',{}).status_code==403
    assert all(not c['live_enabled'] and c['manual_available'] for c in client.get('/api/v1/market/connectors').json()['items'])

@pytest.mark.parametrize('value',['0','100','<1'])
def test_trends_relative_index_never_fabricates_volume(client,offer,value):
    r=upload(client,offer,series(value));assert r.status_code==200,r.text
    row=rows(client,offer)[0];p=row['payload'];assert p['kind']=='relative_interest' and not p['score_eligible']
    assert p['series'][0]['display']==value
    if value=='<1':assert p['series'][0]['value'] is None and p['series'][0]['censored']
    assert post(client,f'/market/observations/{row["id"]}/promote',{'original_source_checked':True,'qualified_scope_checked':True,'overlap_review_notes':'Fictional review','reason':'Fictional source'}).status_code==422
    assert not client.get('/api/v1/evidence').json()['items']

@pytest.mark.parametrize('raw',[b'Week,Topic\n2026-01-01,101',b'Week,Topic\n2026-01-01,-1',b'Week,Topic\n2026-01-01,NaN',b'Week,Topic\n2026-01-01,inf',b'Week,Topic\ninvalid,10',b'hello',b'Week,Topic\n2026-01-01,1\n2026-01-01,2',b'Week,Topic\n2026-01-01,1,2',b'\x00binary'])
def test_invalid_trends_import_atomic(client,offer,app,raw):
    assert upload(client,offer,raw).status_code in {415,422}
    with Session(app.state.engine) as db:assert db.scalar(select(func.count()).select_from(MarketArtifact))==0

def test_partial_trends_and_multiple_topics_preserved(client,offer):
    day=(now()-timedelta(days=1)).date().isoformat()
    r=upload(client,offer,f'Day,A,B,isPartial\n{day},20,<1,True'.encode());assert r.status_code==200,r.text
    assert r.json()['rows']==2 and all(r['payload']['series'][0]['partial'] for r in rows(client,offer))

def test_actual_trends_month_export_preserves_month_label(client,offer):
    month=(now().replace(day=1)-timedelta(days=1)).strftime('%Y-%m')
    assert upload(client,offer,f'Month,Topic\n{month},50'.encode()).status_code==200
    assert rows(client,offer)[0]['payload']['series'][0]['date']==month

def test_hourly_trends_schema_requires_explicit_conversion(client,offer):
    point=(now()-timedelta(days=1)).isoformat()
    assert upload(client,offer,f'Day,Topic\n{point},1'.encode()).status_code==422

def test_scope_permission_and_future_window_rejected(client,offer):
    for kw in [{'geography':'US'},{'audience':'Other buyers'},{'rights_confirmed':False},{'observed_at':(now()+timedelta(days=1)).isoformat()},{'source_ref':'http://127.0.0.1/private'}]:assert upload(client,offer,series(),**kw).status_code==422

def test_ads_promoted_only_after_owner_qualification_and_still_pending(client,offer):
    r=upload(client,offer,ads(),provider='google_ads');assert r.status_code==200,r.text
    row=rows(client,offer)[0];assert row['payload']['value']==2000
    assert upload(client,offer,ads(),provider='google_ads').status_code==409
    body={'original_source_checked':True,'qualified_scope_checked':True,'overlap_review_notes':'Close variants grouped, no summed overlap','reason':'Fictional source and scope checked'}
    assert post(client,f'/market/observations/{row["id"]}/promote',body|{'qualified_scope_checked':False}).status_code==422
    e=post(client,f'/market/observations/{row["id"]}/promote',body);assert e.status_code==200,e.text
    assert client.get('/api/v1/evidence/'+e.json()['id']).json()['review']['action']=='pending'
    summary=client.get('/api/v1/market/summary?offer_id='+offer['offer']['id']);assert summary.status_code==200,summary.text
    assert next(c for c in summary.json()['criteria'] if c['criterion']=='demand')['level'] is None

def test_missing_ads_volume_remains_unavailable(client,offer):
    r=upload(client,offer,ads(value=None),provider='google_ads');assert r.status_code==200
    assert rows(client,offer)[0]['payload']['value'] is None and not rows(client,offer)[0]['payload']['score_eligible']

def test_youtube_activity_context_short_retention_and_redaction(client,offer):
    data={'items':[{'id':'abc123xyz_-','snippet':{'title':'Fictional video','channelTitle':'Do not retain author'},'statistics':{'viewCount':'1000','commentCount':'5'}}]}
    r=upload(client,offer,data,provider='youtube');assert r.status_code==200,r.text
    row=rows(client,offer)[0];assert row['payload']['category']=='reach' and not row['payload']['score_eligible']
    assert utc(__import__('datetime').datetime.fromisoformat(row['expires_at']))<=now()+timedelta(days=30)
    original=client.get('/api/v1/market/imports/'+r.json()['id']).json()
    assert 'Do not retain author' not in original['payload']['raw_utf8'] and original['payload']['raw_redacted']

def test_youtube_comment_is_not_qualified_pain_frequency(client,offer):
    data={'items':[{'id':'comment123','snippet':{'videoId':'abc123xyz_-','topLevelComment':{'snippet':{'textOriginal':'Fictional repetitive work complaint','authorDisplayName':'Private author'}}}}]}
    assert upload(client,offer,data,provider='youtube').status_code==200
    row=rows(client,offer)[0];assert row['payload']['category']=='pain' and row['payload']['unit']=='qualitative_context'

def test_youtube_old_export_does_not_restart_thirty_day_lifetime(client,offer):
    data={'items':[{'id':'abc123xyz_-','snippet':{'title':'Fictional historical video'},'statistics':{'viewCount':'1'}}]}
    assert upload(client,offer,data,provider='youtube',days=31).status_code==422
    r=upload(client,offer,data,provider='youtube',days=20);assert r.status_code==200
    expiry=utc(__import__('datetime').datetime.fromisoformat(r.json()['expires_at']))
    assert now()+timedelta(days=9)<expiry<now()+timedelta(days=11)

def test_scope_context_never_changes_existing_score(client,offer):
    snapshot=post(client,'/scores/recalculate',{'offer_id':offer['offer']['id'],'cutoff_at':now().isoformat(),'evidence_ids':[]}).json()
    assert upload(client,offer,series()).status_code==200
    assert client.get('/api/v1/scores/'+snapshot['id']).json()['payload']==snapshot['payload']

def test_drive_export_tracks_revision_links_research_and_inherits_expiry(client,offer):
    r=upload(client,offer,b'Fictional permitted Drive report',provider='google_drive',name='research.txt',drive_file_id='fixture-file',drive_folder_id='fixture-folder',drive_revision='v3');assert r.status_code==200,r.text
    row=rows(client,offer)[0];assert row['artifact_id']==r.json()['id']
    linked=post(client,f'/market/imports/{r.json()["id"]}/research-document',{});assert linked.status_code==200,linked.text
    assert linked.json()['expires_at']==row['expires_at']
    assert linked.json()['payload']['drive_metadata']['drive_revision']=='v3'

def test_manual_competitor_price_not_payment_evidence(client,offer):
    body=scope(offer,'meta_ad_library')|{'category':'price','title':'Fictional competitor','excerpt':'Fictional advertised monthly price','price_minor':50000,'currency':'INR','price_basis':'Monthly advertised, tax unspecified'}
    r=post(client,'/market/observations',body);assert r.status_code==200,r.text
    assert not r.json()['payload']['score_eligible'] and not client.get('/api/v1/evidence').json()['items']
    assert post(client,'/market/observations',body|{'price_basis':''}).status_code==422

@pytest.mark.parametrize('days,state',[(0,'current'),(67.5,'current'),(67.50001,'near_expiry'),(90,'near_expiry'),(90.00001,'expired')])
def test_freshness_continuous_boundaries(days,state):
    at=now();row=SimpleNamespace(payload={'category':'demand','scope':{'observed_at':(at-timedelta(days=days)).isoformat()}})
    assert freshness(row,at)['state']==state

def test_expired_source_cannot_be_promoted_and_read_expiry_enforced(client,offer,app):
    r=upload(client,offer,ads(),provider='google_ads',days=91);assert r.status_code==200
    row=rows(client,offer)[0];assert row['freshness']['state']=='expired'
    assert post(client,f'/market/observations/{row["id"]}/promote',{'original_source_checked':True,'qualified_scope_checked':True,'overlap_review_notes':'Checked historical source','reason':'Needs refresh'}).status_code==422
    with Session(app.state.engine) as db:
        db.execute(update(MarketObservation).where(MarketObservation.id==row['id']).values(expires_at=now()-timedelta(seconds=1)));db.commit();purge_expired(db)
    assert not rows(client,offer)

def test_market_data_included_in_export_without_credentials(client,offer):
    upload(client,offer,series())
    exported=client.get('/api/v1/export').json()
    assert len(exported['data']['market_observations'])==1 and 'owners' not in exported['data']

@pytest.mark.parametrize('adapter',[GoogleAdsAdapter,YouTubeAdapter,DriveAdapter])
def test_unapproved_adapter_never_issues_network(adapter):
    with pytest.raises(ProviderFailure,match='MARKET_CONNECTOR_NOT_APPROVED'):adapter(transport=httpx.MockTransport(lambda r:pytest.fail('Network must be blocked'))).request('GET','https://example.com')

@pytest.mark.parametrize('status,code',[(429,'QUOTA_EXHAUSTED'),(403,'ACCESS_DENIED_OR_QUOTA'),(401,'ACCESS_DENIED_OR_QUOTA'),(503,'PROVIDER_UNAVAILABLE'),(302,'PROVIDER_RESPONSE_REJECTED')])
def test_provider_quota_permission_timeout_redacted(status,code):
    a=YouTubeAdapter(approved=True,transport=httpx.MockTransport(lambda r:httpx.Response(status,headers={'Retry-After':'45'},text='private provider body')))
    with pytest.raises(ProviderFailure) as exc:a.videos(api_key='fictional',video_ids=['abc123xyz_-'])
    assert exc.value.code==code and 'private' not in str(exc.value)
    if status==429:assert exc.value.retry_after==45

def test_provider_timeout_has_bounded_failure():
    def timeout(r):raise httpx.ReadTimeout('No response')
    with pytest.raises(ProviderFailure,match='TIMEOUT'):YouTubeAdapter(approved=True,transport=httpx.MockTransport(timeout)).videos(api_key='fictional',video_ids=['abc123xyz_-'])

def test_ads_readonly_historical_endpoint_and_geo_account_allowlist():
    def handle(r):
        assert str(r.url)=='https://googleads.googleapis.com/v99/customers/1234567890:generateKeywordHistoricalMetrics'
        body=json.loads(r.content);assert body['geoTargetConstants']==['geoTargetConstants/2356'] and body['keywordPlanNetwork']=='GOOGLE_SEARCH'
        return httpx.Response(200,json=ads())
    a=GoogleAdsAdapter(approved=True,transport=httpx.MockTransport(handle));args=dict(access_token='fictional',developer_token='fictional',customer_id='1234567890',api_version='v99',keywords=['engineering'],geo_ids=['2356'],language_id='1000',approved_customers=['1234567890'])
    assert a.historical_metrics(**args)['results']
    with pytest.raises(ProviderFailure,match='ADS_REQUEST_NOT_APPROVED'):a.historical_metrics(**(args|{'approved_customers':[]}))

def test_youtube_fixed_methods_no_search_pagination_or_key_in_query():
    def handle(r):
        assert r.method=='GET' and r.url.host=='www.googleapis.com' and 'key' not in r.url.params
        assert r.headers['X-Goog-Api-Key']=='fictional'
        return httpx.Response(200,json={'items':[]})
    a=YouTubeAdapter(approved=True,transport=httpx.MockTransport(handle));a.videos(api_key='fictional',video_ids=['abc123xyz_-']);a.comments(api_key='fictional',video_id='abc123xyz_-')

@pytest.mark.parametrize('problem',['unapproved_file','wrong_folder','shortcut','trashed'])
def test_drive_scope_enforced_before_content_download(problem):
    calls=[]
    meta={'id':'file','name':'report.txt','mimeType':'text/plain','parents':['folder'],'trashed':False,'version':'3'}
    if problem=='wrong_folder':meta['parents']=['other']
    if problem=='shortcut':meta['shortcutDetails']={'targetId':'elsewhere'}
    if problem=='trashed':meta['trashed']=True
    def handle(r):calls.append(r);return httpx.Response(200,json=meta)
    with pytest.raises(ProviderFailure):DriveAdapter(approved=True,transport=httpx.MockTransport(handle)).download(access_token='fictional',file_id='file',allowed_files=[] if problem=='unapproved_file' else ['file'],allowed_folder='folder')
    assert len(calls)<=1

def test_drive_download_metadata_revision_and_export_plaintext():
    def handle(r):
        if r.url.path.endswith('/export'):
            assert r.url.params['mimeType']=='text/plain';return httpx.Response(200,content=b'Fictional document')
        return httpx.Response(200,json={'id':'file','name':'Report','mimeType':'application/vnd.google-apps.document','parents':['folder'],'trashed':False,'version':'v3','modifiedTime':now().isoformat()})
    meta,raw=DriveAdapter(approved=True,transport=httpx.MockTransport(handle)).download(access_token='fictional',file_id='file',allowed_files=['file'],allowed_folder='folder')
    assert meta['version']=='v3' and raw==b'Fictional document'
