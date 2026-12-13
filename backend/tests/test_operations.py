import copy,json
from datetime import datetime,timedelta,timezone
import pytest
from cryptography.fernet import Fernet,InvalidToken
from infra.ops.control import encrypt_backup,decrypt_backup,prune,restore,Compose
UTC=timezone.utc
@pytest.fixture
def material():
    at=datetime.now(UTC);return Fernet.generate_key(),at,{'tables':{'ideas':{'rows':1,'sha256':'fictional'}},'earliest_record_expiry':(at+timedelta(days=2)).isoformat(),'sessions_excluded':True}

def test_encrypted_archive_authenticated_roundtrip_and_source_retention(material):
    key,at,meta=material;token=encrypt_backup(key,b'fictional-pgdump',meta,at);assert b'fictional-pgdump' not in token;manifest,dump=decrypt_backup(key,token,at);assert dump==b'fictional-pgdump';assert manifest['metadata']==meta;assert datetime.fromisoformat(manifest['delete_by'])==at+timedelta(days=2,hours=-1)
    with pytest.raises(InvalidToken):decrypt_backup(Fernet.generate_key(),token,at)
    damaged=bytearray(token);damaged[-8]^=1
    with pytest.raises(InvalidToken):decrypt_backup(key,bytes(damaged),at)
    with pytest.raises(ValueError,match='expired'):decrypt_backup(key,token,at+timedelta(days=2))

def test_expiry_never_extended_and_size_bounded(material,monkeypatch):
    key,at,meta=material
    with pytest.raises(ValueError):encrypt_backup(key,b'x',meta|{'earliest_record_expiry':at.isoformat()},at)
    monkeypatch.setattr('infra.ops.control.MAX_DUMP',5)
    with pytest.raises(ValueError):encrypt_backup(key,b'123456',meta,at)
    token=encrypt_backup(key,b'12345',meta|{'earliest_record_expiry':(at+timedelta(days=90)).isoformat()},at)
    manifest,_=decrypt_backup(key,token,at);assert datetime.fromisoformat(manifest['delete_by'])==at+timedelta(days=7)

def test_authenticated_but_corrupt_manifest_or_data_fails(material):
    key,at,meta=material;token=encrypt_backup(key,b'fixture',meta,at);data=json.loads(Fernet(key).decrypt(token));data['dump_sha256']='bad'
    with pytest.raises(ValueError,match='integrity'):decrypt_backup(key,Fernet(key).encrypt(json.dumps(data).encode()),at)
    data['delete_by']=(at+timedelta(days=10)).isoformat()
    with pytest.raises(ValueError):decrypt_backup(key,Fernet(key).encrypt(json.dumps(data).encode()),at)

def test_prune_only_expired_owned_archives(material,tmp_path):
    key,at,meta=material;old=tmp_path/'pive-backup-old.pive';new=tmp_path/'pive-backup-new.pive';unrelated=tmp_path/'unrelated.txt';old.write_bytes(encrypt_backup(key,b'old',meta,at));new.write_bytes(encrypt_backup(key,b'new',meta|{'earliest_record_expiry':(at+timedelta(days=10)).isoformat()},at));unrelated.write_text('preserve')
    assert prune(key,tmp_path,at+timedelta(days=3))['deleted_expired_archives']==[old.name];assert new.exists() and unrelated.exists()

def test_restore_refuses_existing_or_unsafe_target(material,tmp_path):
    key,at,meta=material;archive=tmp_path/'pive.pive';archive.write_bytes(encrypt_backup(key,b'dump',meta,at))
    class Existing:
        def sql(self,*args):return '1'
    with pytest.raises(ValueError,match='new pive_restore'):restore(Existing(),key,archive,'pive')
    with pytest.raises(ValueError,match='overwrite'):restore(Existing(),key,archive,'pive_restore_qa')
    with pytest.raises(ValueError):Compose('file','env','n8n')
    with pytest.raises(ValueError):Compose('file','env','pive-m1')

def test_readiness_requires_database(client,app,monkeypatch):
    assert client.get('/api/v1/ready').json()=={'status':'ready'}
    from sqlalchemy.orm import Session
    original=Session.execute
    def failing(self,statement,*args,**kw):
        if str(statement)=='SELECT 1':raise RuntimeError('fixture unavailable')
        return original(self,statement,*args,**kw)
    monkeypatch.setattr(Session,'execute',failing)
    r=client.get('/api/v1/ready');assert r.status_code==503;assert 'fixture unavailable' not in r.text

def test_secure_cookie_and_cross_origin_denial(app):
    from backend.main import create_app
    from backend.config import Settings
    from backend.storage import Base,Owner
    from backend.security import password_hash
    from sqlalchemy.orm import Session
    from fastapi.testclient import TestClient
    a=create_app(Settings(database_url='sqlite+pysqlite:///:memory:',testing=True,maintenance=False,secure_cookies=True,origin='https://testserver'));Base.metadata.create_all(a.state.engine)
    with Session(a.state.engine) as db:db.add(Owner(email='secure@example.test',password_hash=password_hash('fictional-tls-test-password')));db.commit()
    with TestClient(a,base_url='https://testserver') as c:
        body={'email':'secure@example.test','password':'fictional-tls-test-password'};assert c.post('/api/v1/auth/session',json=body,headers={'Origin':'https://wrong.test'}).status_code==403
        r=c.post('/api/v1/auth/session',json=body,headers={'Origin':'https://testserver'});assert r.status_code==200;cookies=r.headers.get_list('set-cookie');assert all('Secure' in x and 'SameSite=lax' in x for x in cookies);assert 'HttpOnly' in cookies[0]
    a.state.engine.dispose()
