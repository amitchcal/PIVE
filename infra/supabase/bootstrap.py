"""Private-schema database installation; no public-schema, Auth or existing-data resets."""
import argparse,json,os,re,secrets
from pathlib import Path
from sqlalchemy import create_engine,text
from sqlalchemy.engine import make_url
from sqlalchemy.pool import NullPool
from alembic.config import Config
from alembic import command
SCHEMA='pive'
ROLE='pive_runtime'

def load_private(path):
    result={}
    for line in Path(path).read_text(encoding='utf-8-sig').splitlines():
        line=line.strip()
        if not line or line.startswith('#'):continue
        if '=' not in line:raise ValueError('Invalid private configuration line')
        key,value=line.split('=',1);key=key.strip();value=value.strip()
        if len(value)>1 and value[0]==value[-1] and value[0] in "\"'":value=value[1:-1]
        if key in result:raise ValueError('Duplicate private configuration key')
        result[key]=value
    return result

def project_ref(url):
    parsed=make_url(url);host=parsed.host or ''
    direct=re.fullmatch(r'db\.([a-z0-9]{20})\.supabase\.co',host)
    if direct:return direct.group(1)
    if host.endswith('.pooler.supabase.com'):
        match=re.fullmatch(r'postgres\.([a-z0-9]{20})',parsed.username or '')
        if match:return match.group(1)
    raise ValueError('Use the PIVE project direct/session-pooler PostgreSQL URL from Supabase Connect')

def install(conn,*,reuse_local_role=False,schedule=True,runtime_password=None):
    if conn.scalar(text('SELECT EXISTS (SELECT 1 FROM pg_namespace WHERE nspname=:name)'),{'name':SCHEMA}):raise ValueError('PIVE schema already exists; refusing to overwrite. Inspect before an incremental upgrade.')
    exists=conn.scalar(text('SELECT EXISTS (SELECT 1 FROM pg_roles WHERE rolname=:name)'),{'name':ROLE})
    if exists and not reuse_local_role:raise ValueError('PIVE runtime role already exists; no credential rotation or role takeover performed')
    if not exists:
        if not runtime_password or not re.fullmatch(r'[A-Za-z0-9_-]{32,128}',runtime_password):raise ValueError('A strong generated runtime credential is required')
        # Only a validated random URL-safe value reaches this DDL; never log SQL or errors containing it.
        conn.exec_driver_sql("CREATE ROLE pive_runtime LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS CONNECTION LIMIT 8 PASSWORD '"+runtime_password+"'")
    conn.exec_driver_sql('CREATE SCHEMA pive')
    conn.exec_driver_sql('REVOKE ALL ON SCHEMA pive FROM PUBLIC')
    conn.exec_driver_sql('SET LOCAL search_path TO pive, pg_catalog')
    cfg=Config(str(Path(__file__).resolve().parents[2]/'alembic.ini'));cfg.attributes['connection']=conn
    previous=os.environ.get('PIVE_DATABASE_SCHEMA');os.environ['PIVE_DATABASE_SCHEMA']='pive'
    try:
        command.upgrade(cfg,'head')
    finally:
        if previous is None:os.environ.pop('PIVE_DATABASE_SCHEMA',None)
        else:os.environ['PIVE_DATABASE_SCHEMA']=previous
    from backend.storage import Base
    conn.exec_driver_sql('ALTER FUNCTION pive.pive_immutable_update() SET search_path TO pg_catalog')
    conn.exec_driver_sql('ALTER FUNCTION pive.pive_retained_delete() SET search_path TO pg_catalog')
    policies=[]
    for table in Base.metadata.sorted_tables:
        name=table.name
        conn.exec_driver_sql(f'ALTER TABLE pive."{name}" ENABLE ROW LEVEL SECURITY')
        if not conn.scalar(text('SELECT EXISTS(SELECT 1 FROM pg_policies WHERE schemaname=:schema AND tablename=:table AND policyname=:policy)'),{'schema':'pive','table':name,'policy':'pive_backend_only'}):
            conn.exec_driver_sql(f'CREATE POLICY pive_backend_only ON pive."{name}" TO pive_runtime USING (true) WITH CHECK (true)')
        policies.append(name)
    conn.exec_driver_sql('ALTER TABLE pive.alembic_version ENABLE ROW LEVEL SECURITY')
    for role in ['anon','authenticated','service_role']:
        if conn.scalar(text('SELECT EXISTS(SELECT 1 FROM pg_roles WHERE rolname=:name)'),{'name':role}):
            conn.exec_driver_sql(f'REVOKE ALL ON SCHEMA pive FROM "{role}"')
            conn.exec_driver_sql(f'REVOKE ALL ON ALL TABLES IN SCHEMA pive FROM "{role}"')
            conn.exec_driver_sql(f'REVOKE ALL ON ALL FUNCTIONS IN SCHEMA pive FROM "{role}"')
    conn.exec_driver_sql('REVOKE ALL ON ALL TABLES IN SCHEMA pive FROM PUBLIC')
    conn.exec_driver_sql('REVOKE ALL ON ALL FUNCTIONS IN SCHEMA pive FROM PUBLIC')
    statements=[]
    for table in reversed(Base.metadata.sorted_tables):statements.append(f'DELETE FROM pive."{table.name}" WHERE expires_at<=CURRENT_TIMESTAMP; GET DIAGNOSTICS n=ROW_COUNT; total=total+n;')
    function='CREATE OR REPLACE FUNCTION pive.purge_expired() RETURNS bigint LANGUAGE plpgsql SECURITY INVOKER SET search_path TO pg_catalog,pive AS $pive$ DECLARE n bigint; total bigint:=0; BEGIN '+' '.join(statements)+' RETURN total; END $pive$'
    conn.exec_driver_sql(function);conn.exec_driver_sql('REVOKE ALL ON FUNCTION pive.purge_expired() FROM PUBLIC');conn.exec_driver_sql('GRANT EXECUTE ON FUNCTION pive.purge_expired() TO pive_runtime')
    cron=False
    if schedule:
        if not conn.scalar(text("SELECT EXISTS(SELECT 1 FROM pg_available_extensions WHERE name='pg_cron')")):raise ValueError('pg_cron is required for physical retention cleanup; database transaction rolled back')
        conn.exec_driver_sql('CREATE EXTENSION IF NOT EXISTS pg_cron')
        existing=conn.scalar(text("SELECT count(*) FROM cron.job WHERE jobname='pive-retention-purge'"))
        if existing:raise ValueError('Retention schedule name already exists; refusing to change another job')
        conn.execute(text("SELECT cron.schedule('pive-retention-purge','*/15 * * * *','SELECT pive.purge_expired();')"));cron=True
    return {'schema':'pive','schema_revision':conn.scalar(text('SELECT version_num FROM pive.alembic_version')),'tables_with_RLS':len(policies),'domain_tables':39,'transient_operational_tables':2,'retention_schedule_enabled':cron,'public_schema_modified':False,'existing_data_deleted':False,'runtime_role':ROLE}

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--env-file',default='.env.supabase');parser.add_argument('--inspect',action='store_true');args=parser.parse_args();path=Path(args.env_file).resolve();values=load_private(path);url=values.get('MIGRATION_DATABASE_URL','')
    if not url:raise ValueError('Private MIGRATION_DATABASE_URL is required')
    ref=project_ref(url);admin=make_url(url).set(drivername='postgresql+psycopg')
    if admin.port==6543:raise ValueError('Use direct or session pooler port5432 for migrations')
    if admin.database!='postgres':raise ValueError('Use the project database named postgres')
    if admin.query.get('sslmode') not in {'require','verify-full','verify-ca'}:admin=admin.update_query_dict({'sslmode':'require'})
    engine=create_engine(admin,poolclass=NullPool,connect_args={'prepare_threshold':None,'connect_timeout':15},execution_options={'schema_translate_map':{None:'pive'}})
    try:
        with engine.begin() as conn:
            current=conn.scalar(text('SELECT current_user'))
            if current!='postgres':raise ValueError('Supabase project database administrator connection is required')
            if args.inspect:
                summary={'project_ref':ref,'database':admin.database,'pive_schema_exists':conn.scalar(text("SELECT EXISTS(SELECT 1 FROM pg_namespace WHERE nspname='pive')")),'public_user_table_count':conn.scalar(text("SELECT count(*) FROM information_schema.tables WHERE table_schema='public'"))};print(json.dumps(summary));return
            host=admin.host if (admin.host or '').endswith('.pooler.supabase.com') else values.get('PIVE_SUPABASE_POOLER_HOST','')
            if not re.fullmatch(r'[a-z0-9.-]+\.pooler\.supabase\.com',host):raise ValueError('Provide the actual shared pooler host from Supabase Connect; it is not guessed from region')
            password=secrets.token_urlsafe(32)
            if values.get('RUNTIME_DATABASE_URL'):
                previous=make_url(values['RUNTIME_DATABASE_URL'])
                if previous.host!=host or previous.username!=ROLE+'.'+ref:raise ValueError('Existing runtime credentials target a different project')
                password=previous.password or ''
            summary=install(conn,runtime_password=password)
            runtime=admin.set(host=host,port=6543,username=ROLE+'.'+ref,password=password)
            new_values=dict(values);new_values['RUNTIME_DATABASE_URL']=runtime.render_as_string(hide_password=False);new_values['PIVE_DATABASE_SCHEMA']='pive'
            new_values.setdefault('CRON_SECRET',secrets.token_urlsafe(32))
            path.write_text('\n'.join(k+'='+v for k,v in new_values.items())+'\n',encoding='utf-8');path.chmod(0o600)
            summary['project_ref']=ref;summary['runtime_connection_saved_privately']=True
        print(json.dumps(summary))
    finally:engine.dispose()
if __name__=='__main__':
    try:main()
    except Exception as error:
        # Connection/SQL exception representations can embed credentials. Show only controlled messages.
        print(str(error) if isinstance(error,ValueError) else 'Database setup failed ('+type(error).__name__+'); transaction was not published. Credentials were not logged.');raise SystemExit(1)
