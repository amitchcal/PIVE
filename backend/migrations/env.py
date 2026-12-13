from alembic import context
import os,re
from backend.storage import Base,engine_for
import backend.research_storage
url=os.getenv('MIGRATION_DATABASE_URL',os.getenv('DATABASE_URL','postgresql+psycopg://pive:pive-local@localhost/pive'))
schema=os.getenv('PIVE_DATABASE_SCHEMA') or None
if schema and not re.fullmatch('[a-z][a-z0-9_]{0,62}',schema):raise ValueError('Invalid migration schema')
if context.is_offline_mode():
    context.configure(url=url,target_metadata=Base.metadata,literal_binds=True,version_table_schema=schema)
    with context.begin_transaction():context.run_migrations()
else:
    def migrate(conn):
        if schema:conn.exec_driver_sql(f'SET LOCAL search_path TO "{schema}", pg_catalog')
        context.configure(connection=conn,target_metadata=Base.metadata,version_table_schema=schema)
        with context.begin_transaction():context.run_migrations()
    provided=context.config.attributes.get('connection')
    if provided is not None:migrate(provided)
    else:
        engine=engine_for(url)
        try:
            with engine.begin() as conn:migrate(conn)
        finally:engine.dispose()
