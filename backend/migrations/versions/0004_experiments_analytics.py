from alembic import op
from backend.storage import Base
from backend.commercial_storage import M5_TABLES
revision='0004_experiments_analytics'
down_revision='0003_market_intelligence'
branch_labels=None
depends_on=None
def upgrade():
    Base.metadata.create_all(op.get_bind(),tables=[Base.metadata.tables[n] for n in M5_TABLES])
    if op.get_bind().dialect.name=='postgresql':
        for t in M5_TABLES:
            op.execute(f'GRANT SELECT,INSERT,DELETE ON {t} TO pive_runtime')
            op.execute(f'CREATE TRIGGER immutable_update BEFORE UPDATE ON {t} FOR EACH ROW EXECUTE FUNCTION pive_immutable_update()')
            op.execute(f'CREATE TRIGGER retained_delete BEFORE DELETE ON {t} FOR EACH ROW EXECUTE FUNCTION pive_retained_delete()')
def downgrade():Base.metadata.drop_all(op.get_bind(),tables=[Base.metadata.tables[n] for n in M5_TABLES])
