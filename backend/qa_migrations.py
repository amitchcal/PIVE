"""Upgrade/downgrade/upgrade in a newly created disposable database only."""
import json,os
from alembic.config import Config
from alembic import command
from sqlalchemy import create_engine,text
from sqlalchemy.engine import make_url

def main():
    admin=make_url(os.environ['MIGRATION_DATABASE_URL'])
    name='pive_cloud_migration_qa'
    control=create_engine(admin,isolation_level='AUTOCOMMIT')
    created=False
    try:
        with control.connect() as c:
            if c.scalar(text('SELECT EXISTS(SELECT 1 FROM pg_database WHERE datname=:name)'),{'name':name}):raise RuntimeError('QA database already exists; refusing to touch it')
            c.exec_driver_sql(f'CREATE DATABASE {name}');created=True
        test_url=admin.set(database=name)
        os.environ['MIGRATION_DATABASE_URL']=test_url.render_as_string(hide_password=False)
        cfg=Config('alembic.ini')
        command.upgrade(cfg,'head')
        engine=create_engine(test_url)
        with engine.connect() as c:
            assert c.scalar(text('SELECT version_num FROM alembic_version'))=='0007_serverless_runtime'
        engine.dispose()
        command.downgrade(cfg,'base')
        engine=create_engine(test_url)
        with engine.connect() as c:
            assert c.scalar(text("SELECT count(*) FROM information_schema.tables WHERE table_schema='public' AND table_name <> 'alembic_version'"))==0
        engine.dispose()
        command.upgrade(cfg,'head')
        engine=create_engine(test_url)
        with engine.connect() as c:
            assert c.scalar(text("SELECT count(*) FROM information_schema.tables WHERE table_schema='public' AND table_name <> 'alembic_version'"))==40
        engine.dispose()
        command.downgrade(cfg,'0006_calibration')
        engine=create_engine(test_url)
        with engine.connect() as c:
            assert c.scalar(text("SELECT count(*) FROM information_schema.tables WHERE table_schema='public' AND table_name <> 'alembic_version'"))==39
        engine.dispose()
        command.upgrade(cfg,'head')
        print(json.dumps({'checks':['PostgreSQL initial upgrade','Disposable schema downgrade','Schema re-upgrade to40 tables','Cloud-only downgrade preserves39 domain tables','Cloud additive re-upgrade'],'passed':5,'failed':0,'application_database_touched':False}))
    finally:
        if created:
            with control.connect() as c:c.exec_driver_sql(f'DROP DATABASE {name} WITH (FORCE)')
        control.dispose()

if __name__=='__main__':main()
