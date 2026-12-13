from datetime import timedelta
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from backend.config import Settings
from backend.main import create_app
from backend.storage import Base,Owner
from backend.security import password_hash
from backend.domain import now

@pytest.fixture
def app():
    a=create_app(Settings(database_url='sqlite+pysqlite:///:memory:',secure_cookies=False,origin='http://testserver',testing=True,maintenance=False))
    Base.metadata.create_all(a.state.engine)
    with Session(a.state.engine) as db:
        owner=Owner(email='owner@example.test',password_hash=password_hash('fictional-test-password'))
        db.add(owner);db.commit()
    yield a
    a.state.engine.dispose()

@pytest.fixture
def client(app):
    with TestClient(app,base_url='http://testserver') as c:
        c.headers['Origin']='http://testserver'
        r=c.post('/api/v1/auth/session',json={'email':'owner@example.test','password':'fictional-test-password'})
        assert r.status_code==200,r.text
        c.headers['X-CSRF-Token']=r.json()['csrf_token']
        yield c

@pytest.fixture
def brief():
    return dict(name='Fictional engineering template',product_type='digital',original_text='Fictional test fixture, no research claim',audience='Electrical Engineers',problem='Fictional documentation repetition',outcome='Fictional reduction in repeat work',description='Fictional template bundle',geography='India',delivery_model='Download',channel='Owner outreach',price_minor=100000,currency='INR',assumptions='Fictional data',test_budget_minor=200000)

def post(c,path,payload,key=None,method='post'):
    import uuid
    return c.request(method.upper(),'/api/v1'+path,json=payload,headers={'Idempotency-Key':key or str(uuid.uuid4())})

@pytest.fixture
def offer(client,brief):
    r=post(client,'/ideas',brief)
    assert r.status_code==200,r.text
    return r.json()

def evidence_payload(offer,criterion='demand',value=2000):
    at=now()-timedelta(minutes=1)
    return dict(offer_id=offer['offer']['id'],criterion=criterion,source='Fictional source',source_ref='fixture:source:1',observed_at=at.isoformat(),retrieved_at=now().isoformat(),geography='India',audience='Electrical Engineers',metric='Relevant monthly searches',measurement={'value':str(value),'unit':'monthly_searches','verified':True,'deduplicated':True},excerpt='Fictional hand-calculated fixture, not actual demand',limitations='Fictional QA source')

def approved(client,offer):
    e=post(client,'/evidence',evidence_payload(offer)).json()
    r=post(client,'/evidence/'+e['id']+'/reviews',{'action':'approve','p':1,'t':1,'a':1,'reason':'Fictional primary fixture verified','verification_status':'fictional fixture'})
    assert r.status_code==200,r.text
    return e
