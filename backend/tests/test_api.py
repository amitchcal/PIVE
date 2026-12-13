from datetime import timedelta
import io,json,uuid
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, update
from sqlalchemy.orm import Session
from backend.domain import now,score,digest
from backend.storage import Owner,Offer,Evidence,Review,Score,Audit,Idempotency,LoginSession,purge_expired
from backend.tests.conftest import post,evidence_payload,approved

def test_six_screen_journey(client,offer):
    e=approved(client,offer)
    s=post(client,'/scores/recalculate',{'offer_id':offer['offer']['id'],'cutoff_at':now().isoformat(),'evidence_ids':[e['id']]}).json()
    assert s['payload']['pcvi']=='8' and s['payload']['upper_bound']=='98'
    assert s['payload']['recommendation']=='PARK'
    d=post(client,'/decisions',{'score_id':s['id'],'action':'PARK','reasons':'Need commercial evidence'})
    assert d.status_code==200
    assert client.get('/api/v1/settings').json()['auth']['mechanism']=='email_password'
    assert client.get('/api/v1/portfolio').json()['items'][0]['score']['id']==s['id']
    assert client.get('/api/v1/audit-events').json()['items']

def test_no_auth_and_csrf(app,client):
    anonymous=TestClient(app)
    assert anonymous.get('/api/v1/portfolio').status_code==401
    anonymous.close()
    assert client.post('/api/v1/ideas',json={},headers={'X-CSRF-Token':''}).status_code==403

def test_login_security_headers(client):
    r=client.get('/api/v1/auth/session')
    assert r.headers['x-frame-options']=='DENY' and r.headers['cache-control']=='no-store'
    assert 'password_hash' not in r.text

def test_unknown_owner_and_password_same_error(app):
    with TestClient(app) as c:
        c.headers['Origin']='http://testserver'
        a=c.post('/api/v1/auth/session',json={'email':'nobody@example.test','password':'x'})
        b=c.post('/api/v1/auth/session',json={'email':'owner@example.test','password':'x'})
        assert a.status_code==b.status_code==401
        assert a.json()['error']['message']==b.json()['error']['message']

def test_login_rate_limit(app):
    with TestClient(app) as c:
        for _ in range(5):assert c.post('/api/v1/auth/session',headers={'Origin':'http://testserver'},json={'email':'x@y.z','password':'x'}).status_code==401
        assert c.post('/api/v1/auth/session',headers={'Origin':'http://testserver'},json={'email':'x@y.z','password':'x'}).status_code==429

def test_idempotency_replay_and_conflict(client,brief):
    a=post(client,'/ideas',brief,'same-key');b=post(client,'/ideas',brief,'same-key')
    assert a.json()==b.json()
    assert post(client,'/ideas',{**brief,'name':'Changed'},'same-key').status_code==409

def test_offer_version_and_historical_snapshot(client,offer,brief):
    e=approved(client,offer)
    s=post(client,'/scores/recalculate',{'offer_id':offer['offer']['id'],'cutoff_at':now().isoformat(),'evidence_ids':[e['id']]}).json()
    o=post(client,'/ideas/'+offer['id']+'/offers',{**brief,'audience':'New audience'}).json()
    assert o['version']==2 and o['id']!=offer['offer']['id']
    assert client.get('/api/v1/scores/'+s['id']).json()==s
    assert post(client,'/scores/recalculate',{'offer_id':o['id'],'cutoff_at':now().isoformat(),'evidence_ids':[e['id']]}).status_code==422

def test_withdraw_does_not_mutate_snapshot(client,offer):
    e=approved(client,offer);s=post(client,'/scores/recalculate',{'offer_id':offer['offer']['id'],'cutoff_at':now().isoformat(),'evidence_ids':[e['id']]}).json()
    assert post(client,'/evidence/'+e['id'],{},method='delete').status_code==200
    assert client.get('/api/v1/scores/'+s['id']).json()==s
    assert post(client,'/scores/recalculate',{'offer_id':offer['offer']['id'],'cutoff_at':now().isoformat(),'evidence_ids':[e['id']]}).status_code==422

def test_no_go_cannot_be_forced(client,offer):
    s=post(client,'/scores/recalculate',{'offer_id':offer['offer']['id'],'cutoff_at':now().isoformat(),'evidence_ids':[]}).json()
    for action in ['GO_PILOT','GO_SCALE','NO_GO']:
        assert post(client,'/decisions',{'score_id':s['id'],'action':action,'reasons':'Cannot bypass gates'}).status_code==409
    assert post(client,'/decisions',{'score_id':s['id'],'action':'EXCEPTION','reasons':'Need scoped diagnostic','exception_reason':'Manual diagnostic only; no spending authorization'}).status_code==200
    assert client.get('/api/v1/scores/'+s['id']).json()['payload']['recommendation']=='PARK'

def test_preview_commit_immutable_and_duplicates(client,offer):
    row=evidence_payload(offer)
    r=client.post('/api/v1/imports',files={'file':('evidence.json',json.dumps([row]).encode(),'application/json')},headers={'Idempotency-Key':str(uuid.uuid4())})
    assert r.status_code==200,r.text
    preview=r.json();assert preview['valid_rows']==1 and not preview['errors']
    c=post(client,'/imports/'+preview['id']+'/commit',{},'commit')
    assert c.status_code==200,c.text
    assert post(client,'/imports/'+preview['id']+'/commit',{},'commit').json()==c.json()
    assert post(client,'/imports/'+preview['id']+'/commit',{},'other-commit').status_code==409
    assert post(client,'/evidence',row).status_code==409

def test_invalid_import_malicious_file_and_no_partial_commit(client,offer):
    assert client.post('/api/v1/imports',files={'file':('macro.docm',b'bad','application/octet-stream')}).status_code==415
    r=client.post('/api/v1/imports',files={'file':('bad.json',b'[{"unexpected":"bad"}]','application/json')},headers={'Idempotency-Key':str(uuid.uuid4())})
    assert r.json()['errors'][0]['row']==1
    assert post(client,'/imports/'+r.json()['id']+'/commit',{}).status_code==409

def test_csv_preview_commit_preserves_original_and_json_measurement(client,offer,app):
    import csv
    row=evidence_payload(offer)
    row['measurement']=json.dumps(row['measurement'])
    stream=io.StringIO();writer=csv.DictWriter(stream,fieldnames=list(row));writer.writeheader();writer.writerow(row)
    raw=stream.getvalue()
    r=client.post('/api/v1/imports',files={'file':('evidence.csv',raw.encode(),'text/csv')},headers={'Idempotency-Key':str(uuid.uuid4())})
    assert r.status_code==200 and r.json()['valid_rows']==1 and not r.json()['errors']
    committed=post(client,'/imports/'+r.json()['id']+'/commit',{})
    assert committed.status_code==200
    e=client.get('/api/v1/evidence/'+committed.json()['evidence_ids'][0]).json()
    assert e['payload']['measurement']['value']=='2000'
    from backend.storage import Import
    with Session(app.state.engine) as db:assert db.get(Import,r.json()['id']).payload['raw_utf8']==raw

def test_url_reference_never_fetched(client,offer):
    row=evidence_payload(offer);row['source_ref']='http://169.254.169.254/latest/meta-data/'
    # References are stored as data; no network fetch capability exists in M1.
    r=post(client,'/evidence',row)
    assert r.status_code==200
    assert r.json()['payload']['source_ref']==row['source_ref']

def test_retention_expiry_and_lineage(client,offer,app):
    row=evidence_payload(offer);row['origin_expires_at']=(now()+timedelta(hours=1)).isoformat()
    e=post(client,'/evidence',row).json()
    post(client,'/evidence/'+e['id']+'/reviews',{'action':'approve','p':1,'t':1,'a':1,'reason':'Fixture reviewed','verification_status':'fixture'})
    s=post(client,'/scores/recalculate',{'offer_id':offer['offer']['id'],'cutoff_at':now().isoformat(),'evidence_ids':[e['id']]}).json()
    assert s['expires_at']==e['expires_at']
    with Session(app.state.engine) as db:
        idem=db.scalar(select(Idempotency).where(Idempotency.payload['id'].as_string()==s['id']))
        assert idem.expires_at==db.get(Score,s['id']).expires_at
        # Simulate elapsed time using test-only direct SQL, never an application mutation.
        for cls in [Score,Evidence,Review]:db.execute(update(cls).values(expires_at=now()-timedelta(seconds=1)))
        db.commit()
    assert client.get('/api/v1/scores/'+s['id']).status_code==404
    with Session(app.state.engine) as db:
        counts=purge_expired(db)
        assert counts['scores']==1 and counts['evidence']==1

def test_immutability_at_orm_boundary(app,client,offer):
    e=approved(client,offer)
    with Session(app.state.engine) as db:
        obj=db.get(Evidence,e['id']);obj.payload={'bad':'overwrite'}
        with pytest.raises(ValueError):db.commit()

def test_export_no_credentials(client,offer):
    out=client.get('/api/v1/export').json()
    assert 'password_hash' not in json.dumps(out) and 'sessions' not in out['data']
    assert out['data']['offers'][0]['expires_at']

def test_cross_owner_denied(app,client,offer):
    # Foreign data injected only at the test boundary; production has no signup route.
    with Session(app.state.engine) as db:
        foreign=Owner(email='other@example.test',password_hash='not-a-login-hash');db.add(foreign);db.flush()
        obj=db.get(Offer,offer['offer']['id']);foreign_id=foreign.id
        from backend.storage import Idea
        idea=Idea(owner_id=foreign_id,payload={'name':'Foreign'});db.add(idea);db.flush()
        o=Offer(owner_id=foreign_id,idea_id=idea.id,version=1,payload=obj.payload);db.add(o);db.commit();id_=o.id
    assert client.get('/api/v1/offers/'+id_).status_code==404

def test_idle_and_logout_revoke(client,app):
    with Session(app.state.engine) as db:
        db.execute(update(LoginSession).values(last_seen=now()-timedelta(minutes=31)));db.commit()
    assert client.get('/api/v1/auth/session').status_code==401

def test_api_validation_never_echoes_password(client):
    r=client.post('/api/v1/auth/session',json={'email':'x','password':'private-secret','extra':True})
    assert r.status_code==422 and 'private-secret' not in r.text

def test_archive_revision(client,offer):
    path='/api/v1/ideas/'+offer['id']
    r=client.patch(path,json={'archived':True},headers={'If-Match':'1','Idempotency-Key':'archive'})
    assert r.status_code==200
    assert client.get('/api/v1/portfolio').json()['items']==[]
    assert client.get('/api/v1/portfolio?archived=true').json()['items']
    assert client.patch(path,json={'archived':False},headers={'If-Match':'1','Idempotency-Key':'stale'}).status_code==412
