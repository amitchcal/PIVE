"""M1 schema; historical evidence/reviews/scores/decisions protected from updates."""
from alembic import op
import os
from backend.storage import Base
revision='0001_manual_evidence'
down_revision=None
branch_labels=None
depends_on=None
IMMUTABLE=['offers','hypotheses','evidence','evidence_reviews','scores','decisions','audit_events','imports','rule_sets','idempotency_records']
M1_TABLES=['owners','sessions','ideas','offers','hypotheses','evidence','evidence_reviews','scores','decisions','audit_events','imports','rule_sets','idempotency_records']
def upgrade():
    Base.metadata.create_all(op.get_bind(),tables=[Base.metadata.tables[n] for n in M1_TABLES])
    if op.get_bind().dialect.name=='postgresql':
        op.execute("""CREATE FUNCTION pive_immutable_update() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN RAISE EXCEPTION 'Immutable PIVE record; create a new version'; END $$""")
        for table in IMMUTABLE:
            op.execute(f'CREATE TRIGGER immutable_update BEFORE UPDATE ON {table} FOR EACH ROW EXECUTE FUNCTION pive_immutable_update()')
        op.execute("""CREATE FUNCTION pive_retained_delete() RETURNS trigger LANGUAGE plpgsql AS $$ BEGIN IF OLD.expires_at > CURRENT_TIMESTAMP THEN RAISE EXCEPTION 'Retained record; withdraw or wait for expiry'; END IF; RETURN OLD; END $$""")
        for table in ['evidence','evidence_reviews','scores','decisions','audit_events','imports','rule_sets','idempotency_records']:
            op.execute(f'CREATE TRIGGER retained_delete BEFORE DELETE ON {table} FOR EACH ROW EXECUTE FUNCTION pive_retained_delete()')
        # A dedicated admin role owns migrations; runtime gets no DDL capability.
        schema=os.getenv('PIVE_DATABASE_SCHEMA','public')
        op.execute(f'GRANT USAGE ON SCHEMA "{schema}" TO pive_runtime')
        for table in M1_TABLES:
            op.execute(f'GRANT SELECT, INSERT, DELETE ON {table} TO pive_runtime')
        op.execute('GRANT UPDATE ON owners, sessions, ideas TO pive_runtime')
def downgrade():
    # Destructive rollback is explicit and only for disposable/local fixtures.
    Base.metadata.drop_all(op.get_bind(),tables=[Base.metadata.tables[n] for n in M1_TABLES])
    if op.get_bind().dialect.name=='postgresql':
        op.execute('DROP FUNCTION IF EXISTS pive_immutable_update()')
        op.execute('DROP FUNCTION IF EXISTS pive_retained_delete()')
