"""Append-only market plans, original imports and contextual observations."""
from alembic import op
from backend.storage import Base
from backend.market_storage import M3_TABLES
revision='0003_market_intelligence'
down_revision='0002_research_workflow'
branch_labels=None
depends_on=None

def upgrade():
    Base.metadata.create_all(op.get_bind(),tables=[Base.metadata.tables[n] for n in M3_TABLES])
    if op.get_bind().dialect.name=='postgresql':
        for table in M3_TABLES:
            op.execute(f'GRANT SELECT,INSERT,DELETE ON {table} TO pive_runtime')
            op.execute(f'CREATE TRIGGER immutable_update BEFORE UPDATE ON {table} FOR EACH ROW EXECUTE FUNCTION pive_immutable_update()')
            op.execute(f'CREATE TRIGGER retained_delete BEFORE DELETE ON {table} FOR EACH ROW EXECUTE FUNCTION pive_retained_delete()')

def downgrade():Base.metadata.drop_all(op.get_bind(),tables=[Base.metadata.tables[n] for n in M3_TABLES])
