from datetime import timedelta
from urllib.parse import urlsplit,parse_qs
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select,func
from sqlalchemy.orm import Session
from backend.auth_storage import AuthChallenge
from backend.storage import Owner,LoginSession,purge_expired
from backend.security import validate_password,password_hash,verify,token_hash,hasher
from backend.domain import now

GOOD='Test123!'

@pytest.fixture
def inbox(app):
    messages=[];app.state.auth_mailer=lambda email,purpose,link:messages.append({'email':email,'purpose':purpose,'link':link})
    return messages

@pytest.fixture
def public(app):
    with TestClient(app,base_url='http://testserver') as c:
        c.headers['Origin']='http://testserver';yield c

def token(inbox):return parse_qs(urlsplit(inbox[-1]['link']).fragment)['token'][0]
def signup(public,inbox,email='new@example.test'):
    r=public.post('/api/v1/auth/signup',json={'email':email,'password':GOOD});assert r.status_code==202,r.text
    t=token(inbox);r=public.post('/api/v1/auth/verify-email',json={'token':t});assert r.status_code==200,r.text
    return t
def login(public,email='new@example.test',password=GOOD):return public.post('/api/v1/auth/session',json={'email':email,'password':password})

@pytest.mark.parametrize('value',['Test123!','  Test123!  ','A1b_5678','A b1!234','Aa1!'+'x'*252])
def test_new_policy_and_trim(value):assert validate_password(value)==value.strip()

@pytest.mark.parametrize('value',['','Aa1!123','test123!','TEST123!','Testonly!','Test1234','Aa1     ','Aa1!'+'x'*253])
def test_policy_rejects_missing_classes_or_wrong_length(value):
    with pytest.raises(ValueError):validate_password(value)

def test_legacy_login_and_trim():
    assert verify('old-lowercase-password',hasher.hash('old-lowercase-password'))
    assert verify(' old password ',hasher.hash(' old password '))
    assert verify('  Test123!  ',password_hash('Test123!'))

def test_verified_signup_private_empty_workspace(public,inbox,app):
    r=public.post('/api/v1/auth/signup',json={'email':'  NEW@EXAMPLE.TEST  ','password':'  Test123!  '});assert r.status_code==202
    raw=token(inbox)
    with Session(app.state.engine) as db:
        challenge=db.get(AuthChallenge,token_hash(raw));assert challenge and raw not in challenge.id
        assert challenge.pending_password_hash!=GOOD and verify(GOOD,challenge.pending_password_hash)
        assert not db.scalar(select(Owner).where(Owner.email=='new@example.test'))
    assert login(public).status_code==401
    assert public.post('/api/v1/auth/verify-email',json={'token':raw}).status_code==200
    assert public.post('/api/v1/auth/verify-email',json={'token':raw}).status_code==400
    assert login(public,password=' Test123! ').status_code==200
    assert public.get('/api/v1/portfolio').json()['items']==[]
    with Session(app.state.engine) as db:assert db.scalar(select(func.count()).select_from(AuthChallenge))==0

def test_unknown_and_existing_signup_same_response(public,inbox):
    first=public.post('/api/v1/auth/signup',json={'email':'new@example.test','password':GOOD})
    second=public.post('/api/v1/auth/signup',json={'email':'owner@example.test','password':GOOD})
    assert first.status_code==second.status_code==202 and first.json()==second.json()
    assert len(inbox)==1

@pytest.mark.parametrize('email',['bad','a@b','a..b@example.test','a@example.test\r\nBcc:evil@example.test'])
def test_email_validation(public,inbox,email):assert public.post('/api/v1/auth/signup',json={'email':email,'password':GOOD}).status_code==422 and not inbox

def test_expired_and_wrong_purpose_tokens(public,inbox,app):
    public.post('/api/v1/auth/signup',json={'email':'new@example.test','password':GOOD});raw=token(inbox)
    assert public.post('/api/v1/auth/reset-password',json={'token':raw,'new_password':'Other123!'}).status_code==400
    with Session(app.state.engine) as db:db.get(AuthChallenge,token_hash(raw)).expires_at=now()-timedelta(seconds=1);db.commit()
    assert public.post('/api/v1/auth/verify-email',json={'token':raw}).status_code==400

def test_forgot_generic_and_reset_single_use_revoke_sessions(public,inbox,app):
    signup(public,inbox);login(public)
    known=public.post('/api/v1/auth/forgot-password',json={'email':'new@example.test'})
    raw=token(inbox);before=len(inbox)
    unknown=public.post('/api/v1/auth/forgot-password',json={'email':'missing@example.test'})
    assert known.status_code==unknown.status_code==202 and known.json()==unknown.json() and len(inbox)==before
    reset=public.post('/api/v1/auth/reset-password',json={'token':raw,'new_password':'  Other123!  '});assert reset.status_code==200,reset.text
    assert public.get('/api/v1/auth/session').status_code==401
    assert public.post('/api/v1/auth/reset-password',json={'token':raw,'new_password':GOOD}).status_code==400
    assert login(public,password=GOOD).status_code==401
    assert login(public,password='Other123!').status_code==200
    with Session(app.state.engine) as db:assert db.scalar(select(func.count()).select_from(AuthChallenge))==0

def test_new_reset_link_invalidates_old(public,inbox):
    public.post('/api/v1/auth/forgot-password',json={'email':'owner@example.test'});old=token(inbox)
    public.post('/api/v1/auth/forgot-password',json={'email':'owner@example.test'});new=token(inbox)
    assert old!=new
    assert public.post('/api/v1/auth/reset-password',json={'token':old,'new_password':GOOD}).status_code==400
    assert public.post('/api/v1/auth/reset-password',json={'token':new,'new_password':GOOD}).status_code==200

def test_change_requires_current_password_csrf_and_revokes_all(client,inbox,app):
    client.post('/api/v1/auth/forgot-password',json={'email':'owner@example.test'});raw=token(inbox)
    assert client.post('/api/v1/auth/change-password',json={'current_password':'wrong','new_password':GOOD}).status_code==400
    headers=dict(client.headers);client.headers.pop('X-CSRF-Token')
    assert client.post('/api/v1/auth/change-password',json={'current_password':'fictional-test-password','new_password':GOOD}).status_code==403
    client.headers.update(headers)
    assert client.post('/api/v1/auth/change-password',json={'current_password':'fictional-test-password','new_password':GOOD}).status_code==200
    assert client.get('/api/v1/auth/session').status_code==401
    assert client.post('/api/v1/auth/reset-password',json={'token':raw,'new_password':'Other123!'}).status_code==400
    with Session(app.state.engine) as db:assert not db.scalars(select(LoginSession)).all()

def test_reset_link_uses_configured_origin_not_host(public,inbox):
    public.headers['Host']='attacker.example.test';public.post('/api/v1/auth/forgot-password',json={'email':'owner@example.test'})
    assert inbox[-1]['link'].startswith('http://testserver/#auth=reset&token=')

@pytest.mark.parametrize('route,payload',[('signup',{'email':'new@example.test','password':GOOD}),('forgot-password',{'email':'owner@example.test'}),('verify-email',{'token':'x'*43}),('reset-password',{'token':'x'*43,'new_password':GOOD})])
def test_public_auth_rejects_cross_origin(public,inbox,route,payload):
    public.headers['Origin']='https://evil.example.test'
    assert public.post('/api/v1/auth/'+route,json=payload).status_code==403

def test_auth_rate_limit(public,inbox):
    for _ in range(5):assert public.post('/api/v1/auth/forgot-password',json={'email':'missing@example.test'}).status_code==202
    assert public.post('/api/v1/auth/forgot-password',json={'email':'missing@example.test'}).status_code==429

def test_missing_email_config_fails_without_account_creation(public,app,monkeypatch):
    monkeypatch.delenv('PIVE_SMTP_HOST',raising=False)
    assert public.post('/api/v1/auth/signup',json={'email':'new@example.test','password':GOOD}).status_code==503
    with Session(app.state.engine) as db:assert not db.scalar(select(Owner).where(Owner.email=='new@example.test'))

def test_delivery_failure_rolls_back_token(public,app):
    def broken(*args):raise RuntimeError('secret transport detail')
    app.state.auth_mailer=broken
    r=public.post('/api/v1/auth/signup',json={'email':'new@example.test','password':GOOD});assert r.status_code==503 and 'secret transport' not in r.text
    with Session(app.state.engine) as db:assert not db.scalars(select(AuthChallenge)).all()

def test_tenant_cannot_read_or_write_another_tenant(client,public,inbox,offer):
    signup(public,inbox);login(public)
    assert public.get('/api/v1/portfolio').json()['items']==[]
    listed=public.get('/api/v1/offers?idea_id='+offer['id']);assert listed.status_code==200 and listed.json()['items']==[]
    exported=public.get('/api/v1/export').json();assert not exported['data']['ideas'] and 'auth_challenges' not in exported['data']
    public.headers['X-CSRF-Token']=public.cookies.get('pive_csrf');public.headers['Idempotency-Key']='cross-user-test'
    assert public.post('/api/v1/scores/recalculate',json={'offer_id':offer['offer']['id'],'cutoff_at':now().isoformat(),'evidence_ids':[]}).status_code==404

def test_expired_challenge_purged(app):
    with Session(app.state.engine) as db:
        db.add(AuthChallenge(id='expired',purpose='verify',email='new@example.test',pending_password_hash='not-a-token',expires_at=now()-timedelta(seconds=1)));db.commit()
        assert purge_expired(db)['auth_challenges']==1
