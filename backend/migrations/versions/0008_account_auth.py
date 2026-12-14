"""Add expiring authentication challenges without changing existing accounts."""
import os
from alembic import op
from backend.storage import Base
import backend.auth_storage
revision='0008_account_auth'
down_revision='0007_serverless_runtime'
branch_labels=None
depends_on=None

def upgrade():
    bind=op.get_bind()
    Base.metadata.create_all(bind,tables=[Base.metadata.tables['auth_challenges']])
    if bind.dialect.name=='postgresql':
        op.execute('GRANT SELECT, INSERT, DELETE ON auth_challenges TO pive_runtime')
        # PostgreSQL requires UPDATE privilege on a column for SELECT FOR UPDATE.
        # The trigger still prohibits changing a challenge; consumption uses DELETE.
        op.execute('GRANT UPDATE(id) ON auth_challenges TO pive_runtime')
        op.execute('CREATE TRIGGER immutable_update BEFORE UPDATE ON auth_challenges FOR EACH ROW EXECUTE FUNCTION pive_immutable_update()')
        op.execute('ALTER TABLE auth_challenges ENABLE ROW LEVEL SECURITY')
        op.execute('CREATE POLICY pive_backend_only ON auth_challenges TO pive_runtime USING (true) WITH CHECK (true)')
        op.execute('REVOKE ALL ON auth_challenges FROM PUBLIC')
        if os.getenv('PIVE_DATABASE_SCHEMA')=='pive':
            for role in ['anon','authenticated','service_role']:
                op.execute(f"DO $roles$ BEGIN IF EXISTS(SELECT 1 FROM pg_roles WHERE rolname='{role}') THEN REVOKE ALL ON pive.auth_challenges FROM {role}; END IF; END $roles$")
            statements=[]
            for table in reversed(Base.metadata.sorted_tables):
                statements.append(f'DELETE FROM pive."{table.name}" WHERE expires_at<=CURRENT_TIMESTAMP; GET DIAGNOSTICS n=ROW_COUNT; total=total+n;')
            op.execute('CREATE OR REPLACE FUNCTION pive.purge_expired() RETURNS bigint LANGUAGE plpgsql SECURITY INVOKER SET search_path TO pg_catalog,pive AS $pive$ DECLARE n bigint; total bigint:=0; BEGIN '+' '.join(statements)+' RETURN total; END $pive$')

def downgrade():
    # Do not leave an old retention function referencing a dropped table.
    if op.get_bind().dialect.name=='postgresql' and os.getenv('PIVE_DATABASE_SCHEMA')=='pive':
        statements=[]
        for table in reversed(Base.metadata.sorted_tables):
            if table.name!='auth_challenges':statements.append(f'DELETE FROM pive."{table.name}" WHERE expires_at<=CURRENT_TIMESTAMP; GET DIAGNOSTICS n=ROW_COUNT; total=total+n;')
        op.execute('CREATE OR REPLACE FUNCTION pive.purge_expired() RETURNS bigint LANGUAGE plpgsql SECURITY INVOKER SET search_path TO pg_catalog,pive AS $pive$ DECLARE n bigint; total bigint:=0; BEGIN '+' '.join(statements)+' RETURN total; END $pive$')
    Base.metadata.drop_all(op.get_bind(),tables=[Base.metadata.tables['auth_challenges']])
