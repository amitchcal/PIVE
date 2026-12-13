import os,copy
from datetime import timedelta
import pytest
from sqlalchemy import select,func
from sqlalchemy.orm import Session
from backend.cloud_config import vercel_settings
from backend.runtime_limits import consume
from backend.runtime_storage import RequestLimit
from backend.domain import now
from infra.supabase.bootstrap import project_ref,load_private

def env():return {'DATABASE_URL':'postgresql+psycopg://pive_runtime.fake:fake@pooler.supabase.com:6543/postgres?sslmode=require','VERCEL_PROJECT_PRODUCTION_URL':'pive.example.com','VERCEL_URL':'pive-preview.vercel.app'}
def test_cloud_origins_secure_cookie_and_disabled_features():
 s=vercel_settings(env());assert s.serverless and not s.maintenance and s.secure_cookies;assert s.origin=='https://pive.example.com';assert s.additional_origins==('https://pive-preview.vercel.app',);assert not any([s.allow_paid_research,s.allow_n8n_dispatch,s.razorpay_test_enabled,s.razorpay_test_api_enabled])
@pytest.mark.parametrize('change',[{'DATABASE_URL':''},{'DATABASE_URL':'sqlite:///:memory:'},{'VERCEL_URL':'evil.test/path'},{'PIVE_ORIGIN':'http://pive.example.com'},{'VERCEL_URL':'x.test@evil.test'},{'DATABASE_URL':'postgresql://user:fake@db/postgres'}])
def test_cloud_configuration_rejects_unsafe_values(change):
 with pytest.raises(ValueError):vercel_settings(env()|change)
def test_rolling_limits_shared_and_not_reset_at_clock_bucket(app):
 at=now()
 for i in range(5):assert consume(app.state.engine,('login','fictional-ip'),5,900,at+timedelta(seconds=i))[0]
 assert not consume(app.state.engine,('login','fictional-ip'),5,900,at+timedelta(seconds=6))[0]
 assert not consume(app.state.engine,('login','fictional-ip'),5,900,at+timedelta(seconds=899))[0]
 assert consume(app.state.engine,('login','fictional-ip'),5,900,at+timedelta(seconds=900))[0]
 with Session(app.state.engine) as db:
  rows=db.scalars(select(RequestLimit)).all();assert all('fictional-ip' not in r.key_hash for r in rows);assert all((r.expires_at-r.created_at).total_seconds()==900 for r in rows)
def test_failed_login_limits_persist_across_request_rollback(app,client):
 app.state.settings.serverless=True
 for i in range(5):assert client.post('/api/v1/auth/session',json={'email':'missing@example.test','password':'wrong'}).status_code==401
 assert client.post('/api/v1/auth/session',json={'email':'missing@example.test','password':'wrong'}).status_code==429
 with Session(app.state.engine) as db:assert db.scalar(select(func.count()).select_from(RequestLimit))==5
def test_additional_exact_origin_and_mutation_limit(app,client):
 app.state.settings.serverless=True;app.state.settings.additional_origins=('https://pive.example.test',)
 client.headers['Origin']='https://pive.example.test';r=client.post('/api/v1/auth/session',json={'email':'owner@example.test','password':'fictional-test-password'});assert r.status_code==200
 client.headers['Origin']='https://attacker.example.test';assert client.post('/api/v1/retention/purge',json={}).status_code==403
def test_supabase_project_urls_not_organization_ids():
 ref='abcdefghijklmnopqrst';assert project_ref('postgresql://postgres.'+ref+':fake@aws-0-ap-south-1.pooler.supabase.com:5432/postgres')==ref;assert project_ref('postgresql://postgres:fake@db.'+ref+'.supabase.co:5432/postgres')==ref
 with pytest.raises(ValueError):project_ref('https://supabase.com/dashboard/org/abcdefghijklmnopqrst')
def test_private_environment_is_not_executed(tmp_path):
 p=tmp_path/'.env.supabase';p.write_text('MIGRATION_DATABASE_URL=literal$(not-executed)\n');assert load_private(p)['MIGRATION_DATABASE_URL']=='literal$(not-executed)'
 p.write_text('KEY=a\nKEY=b\n')
 with pytest.raises(ValueError):load_private(p)

def test_cron_is_disabled_locally_and_requires_strong_machine_auth(app,client):
 assert client.get('/api/v1/internal/maintenance').status_code==404
 app.state.settings.serverless=True
 assert client.get('/api/v1/internal/maintenance').status_code==503
 app.state.settings.cron_secret='fictional-cron-key-with-at-least32-characters'
 assert client.get('/api/v1/internal/maintenance').status_code==401
 called=[];app.state.maintenance_tick=lambda:called.append(True)
 response=client.get('/api/v1/internal/maintenance',headers={'Authorization':'Bearer '+app.state.settings.cron_secret});assert response.status_code==200,response.text;assert called==[True];assert 'key' not in response.text
