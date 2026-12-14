"""Produce reviewable Supabase bootstrap SQL from the exact tested Alembic install."""
import os,json,secrets,re
from pathlib import Path
from sqlalchemy import create_engine,text,event
from sqlalchemy.engine import make_url
from sqlalchemy.pool import NullPool
from infra.supabase.bootstrap import install

def main():
 admin=make_url(os.environ['MIGRATION_DATABASE_URL']);name='pive_cloud_capture_'+secrets.token_hex(4);control=create_engine(admin,isolation_level='AUTOCOMMIT');created=False;engine=None;statements=[]
 try:
  with control.connect() as conn:
   if conn.scalar(text('SELECT EXISTS(SELECT 1 FROM pg_database WHERE datname=:name)'),{'name':name}):raise ValueError('Disposable database collision')
   conn.exec_driver_sql('CREATE DATABASE '+name);created=True
  engine=create_engine(admin.set(database=name),poolclass=NullPool,execution_options={'schema_translate_map':{None:'pive'}})
  @event.listens_for(engine,'before_cursor_execute')
  def capture(conn,cursor,statement,parameters,context,executemany):
   sql=statement.strip()
   if re.match(r'^(CREATE|ALTER|GRANT|REVOKE|DO|SET LOCAL|INSERT INTO pive\.alembic_version|UPDATE pive\.alembic_version)',sql,re.I):
    if parameters:raise ValueError('Unrendered SQL parameters; refuse incomplete export')
    statements.append(sql.rstrip(';')+';')
  with engine.begin() as conn:install(conn,reuse_local_role=True,schedule=False)
  guard="DO $guard$ BEGIN IF EXISTS(SELECT 1 FROM pg_namespace WHERE nspname='pive') OR EXISTS(SELECT 1 FROM pg_roles WHERE rolname='pive_runtime') THEN RAISE EXCEPTION 'PIVE schema/role already exists; refusing overwrite'; END IF; END $guard$;"
  role='CREATE ROLE pive_runtime NOLOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS CONNECTION LIMIT 8;'
  cron="""CREATE EXTENSION IF NOT EXISTS pg_cron;
DO $guard$ BEGIN IF EXISTS(SELECT 1 FROM cron.job WHERE jobname='pive-retention-purge') THEN RAISE EXCEPTION 'Retention job already exists; refusing replacement'; END IF; END $guard$;
SELECT cron.schedule('pive-retention-purge','*/15 * * * *','SELECT pive.purge_expired();');"""
  sql=guard+'\n'+role+'\n'+'\n'.join(statements)+'\n'+cron+'\n'
  assert 'CREATE TABLE pive.owners' in sql and 'public.' not in sql
  Path('work/cloud-bootstrap.generated.json').write_text(json.dumps(sql))
  print(json.dumps({'statements':len(statements)+3,'bytes':len(sql.encode()),'credentials_included':False,'private_schema':'pive','runtime_role_initially_no_login':True}))
 finally:
  if engine:engine.dispose()
  if created:
   with control.connect() as conn:conn.exec_driver_sql('DROP DATABASE '+name+' WITH (FORCE)')
  control.dispose()
if __name__=='__main__':main()
