"""Supabase-style isolation proof in a newly created, disposable local PostgreSQL database."""
import os,json,secrets
from concurrent.futures import ThreadPoolExecutor
from sqlalchemy import create_engine,text,select,event
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session
from sqlalchemy.pool import NullPool
from sqlalchemy.exc import DBAPIError
from infra.supabase.bootstrap import install
from backend.storage import Owner,Score
from backend.runtime_limits import consume

def main():
 admin=make_url(os.environ['MIGRATION_DATABASE_URL']);name='pive_cloud_qa_'+secrets.token_hex(4);control=create_engine(admin,isolation_level='AUTOCOMMIT');created=False;created_roles=[];checks=[];runtime=None;engine=None
 try:
  with control.connect() as conn:
   assert not conn.scalar(text('SELECT EXISTS(SELECT 1 FROM pg_database WHERE datname=:name)'),{'name':name});conn.exec_driver_sql('CREATE DATABASE '+name);created=True
   for role in ['anon','authenticated','service_role']:
    if not conn.scalar(text('SELECT EXISTS(SELECT 1 FROM pg_roles WHERE rolname=:name)'),{'name':role}):conn.exec_driver_sql('CREATE ROLE '+role+' NOLOGIN');created_roles.append(role)
  url=admin.set(database=name);engine=create_engine(url,poolclass=NullPool,execution_options={'schema_translate_map':{None:'pive'}})
  with engine.begin() as conn:
   conn.exec_driver_sql('CREATE TABLE public.keep_me (id integer PRIMARY KEY)');conn.exec_driver_sql('INSERT INTO public.keep_me VALUES (7)');acl=conn.scalar(text("SELECT nspacl::text FROM pg_namespace WHERE nspname='public'"))
   result=install(conn,reuse_local_role=True,schedule=False)
   assert result['tables_with_RLS']==41 and result['schema_revision']=='0008_account_auth';checks.append('All41 tables installed in private pive schema with RLS')
   assert conn.scalar(text('SELECT id FROM public.keep_me'))==7;assert conn.scalar(text("SELECT nspacl::text FROM pg_namespace WHERE nspname='public'"))==acl;checks.append('Existing public data and schema privileges unchanged')
   for role in ['anon','authenticated','service_role']:
    with conn.begin_nested():
     conn.exec_driver_sql('SET LOCAL ROLE '+role)
     try:
      with conn.begin_nested():conn.exec_driver_sql('SELECT * FROM pive.owners')
     except DBAPIError:checks.append(role+' cannot read PIVE owner records')
     else:raise AssertionError('Unexpected external role access')
     conn.exec_driver_sql('RESET ROLE')
  runtime=create_engine(url,poolclass=NullPool,execution_options={'schema_translate_map':{None:'pive'}})
  @event.listens_for(runtime,'begin')
  def set_role(conn):conn.exec_driver_sql('SET LOCAL ROLE pive_runtime')
  with Session(runtime) as db:
   owner=Owner(email='cloud-qa@example.test',password_hash='fictional-not-real-auth');db.add(owner);db.commit();assert db.scalar(select(Owner.email))=='cloud-qa@example.test';checks.append('Runtime ORM reads and writes through explicit private schema without session search_path')
  with runtime.begin() as conn:
   assert not conn.scalar(text("SELECT has_table_privilege(current_user,'pive.scores','UPDATE')"));checks.append('Immutable score UPDATE privilege remains denied')
  with ThreadPoolExecutor(max_workers=10) as pool:allowed=list(pool.map(lambda i:consume(runtime,('login','fictional-cloud-ip'),5,900)[0],range(20)))
  assert sum(allowed)==5;checks.append('Distributed PostgreSQL rolling limit: exactly5 of20 simultaneous attempts accepted')
  with engine.begin() as conn:
   count=conn.scalar(text("SELECT count(*) FROM pive.request_limits"));assert count==5
   conn.exec_driver_sql("UPDATE pive.request_limits SET expires_at=CURRENT_TIMESTAMP-interval '1 second'")
   assert conn.scalar(text('SELECT pive.purge_expired()'))==5;checks.append('Private-schema retention function purges expired operational data without touching public data')
   assert conn.scalar(text('SELECT id FROM public.keep_me'))==7
  from backend.security import password_hash
  with Session(runtime) as db:
   owner=db.scalar(select(Owner));owner.password_hash=password_hash('fictional-cloud-test-password');db.commit()
  import backend.main as api_module
  from backend.config import Settings
  from fastapi.testclient import TestClient
  original_factory=api_module.engine_for;api_module.engine_for=lambda _:runtime
  try:
   settings=Settings(database_url=str(url),origin='https://pive.example.test',secure_cookies=True,serverless=True,testing=True,maintenance=False,additional_origins=('https://preview.example.test',))
   app=api_module.create_app(settings)
   with TestClient(app,base_url='https://pive.example.test') as client:
    assert client.get('/api/v1/portfolio').status_code==401
    login=client.post('/api/v1/auth/session',json={'email':'cloud-qa@example.test','password':'fictional-cloud-test-password'},headers={'Origin':'https://pive.example.test'});assert login.status_code==200,login.text
    assert all('Secure' in cookie for cookie in login.headers.get_list('set-cookie'));checks.append('Secure owner login works against private-schema database in serverless mode')
    client.headers.update({'Origin':'https://pive.example.test','X-CSRF-Token':login.json()['csrf_token'],'Idempotency-Key':'fictional-cloud-create'})
    body={'name':'FICTIONAL cloud QA','product_type':'digital','original_text':'Fictional QA only','audience':'Electrical Engineers','problem':'Fictional repeated documentation','outcome':'Fictional time saving','description':'Fictional engineering template','geography':'India','delivery_model':'Download','channel':'Manual outreach','price_minor':10000,'currency':'INR','assumptions':'Fictional software fixture','test_budget_minor':200000}
    created=client.post('/api/v1/ideas',json=body);assert created.status_code==200,created.text
    assert len(client.get('/api/v1/portfolio').json()['items'])==1;checks.append('Authenticated API writes and reads preserve owner scope through private schema')
    client.headers['Origin']='https://wrong.example.test';assert client.post('/api/v1/ideas',json=body).status_code==403;checks.append('Serverless same-origin/CSRF protection remains enforced')
    from urllib.parse import urlsplit,parse_qs
    messages=[];app.state.auth_mailer=lambda email,purpose,link:messages.append((email,purpose,link))
    client.headers['Origin']='https://pive.example.test'
    assert client.post('/api/v1/auth/signup',json={'email':'second-cloud-qa@example.test','password':'  Test123!  '}).status_code==202
    raw=parse_qs(urlsplit(messages[-1][2]).fragment)['token'][0]
    activated=client.post('/api/v1/auth/verify-email',json={'token':raw});assert activated.status_code==200,activated.text
    checks.append('Runtime role can lock and consume verification challenge through private-schema API')
    assert client.post('/api/v1/auth/verify-email',json={'token':raw}).status_code==400
    login=client.post('/api/v1/auth/session',json={'email':'second-cloud-qa@example.test','password':'Test123!'});assert login.status_code==200
    assert client.get('/api/v1/portfolio').json()['items']==[];checks.append('Verified second account has isolated empty portfolio')
    assert client.post('/api/v1/auth/forgot-password',json={'email':'second-cloud-qa@example.test'}).status_code==202
    raw=parse_qs(urlsplit(messages[-1][2]).fragment)['token'][0]
    with runtime.begin() as conn:
     try:
      with conn.begin_nested():conn.exec_driver_sql('UPDATE pive.auth_challenges SET id=id')
     except DBAPIError:checks.append('Minimal row-lock UPDATE grant cannot modify immutable auth challenges')
     else:raise AssertionError('Auth challenge unexpectedly mutable')
    def concurrent_reset(_):
     with TestClient(app,base_url='https://pive.example.test') as other:
      return other.post('/api/v1/auth/reset-password',json={'token':raw,'new_password':'Other123!'},headers={'Origin':'https://pive.example.test'}).status_code
    with ThreadPoolExecutor(max_workers=2) as pool:statuses=list(pool.map(concurrent_reset,range(2)))
    assert sorted(statuses)==[200,400],statuses;checks.append('Concurrent PostgreSQL reset consumes one token exactly once')
    assert client.get('/api/v1/auth/session').status_code==401;checks.append('Password reset revokes prior session in private schema')
  finally:api_module.engine_for=original_factory
  print(json.dumps({'passed':len(checks),'failed':0,'checks':checks,'real_supabase_access':False,'local_disposable_database':True,'pg_cron_account_test':'pending actual project access'}))
 finally:
  if runtime:runtime.dispose()
  if engine:engine.dispose()
  if created:
   with control.connect() as conn:conn.exec_driver_sql('DROP DATABASE '+name+' WITH (FORCE)')
  with control.connect() as conn:
   for role in created_roles:conn.exec_driver_sql('DROP ROLE '+role)
  control.dispose()
if __name__=='__main__':main()
