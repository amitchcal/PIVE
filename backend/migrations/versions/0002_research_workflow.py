"""Add isolated research workflow, financial reservations and reviewable candidates."""
from alembic import op
from backend.storage import Base
from backend.research_storage import M2_TABLES
revision='0002_research_workflow'
down_revision='0001_manual_evidence'
branch_labels=None
depends_on=None
IMMUTABLE=['research_costs','research_claims','idea_suggestions','suggestion_reviews','research_cache','research_documents','research_callback_receipts']
def upgrade():
    Base.metadata.create_all(op.get_bind(),tables=[Base.metadata.tables[n] for n in M2_TABLES])
    if op.get_bind().dialect.name=='postgresql':
        for table in M2_TABLES:
            op.execute(f'GRANT SELECT, INSERT, DELETE ON {table} TO pive_runtime')
            op.execute(f'CREATE TRIGGER retained_delete BEFORE DELETE ON {table} FOR EACH ROW EXECUTE FUNCTION pive_retained_delete()')
        for table in IMMUTABLE:op.execute(f'CREATE TRIGGER immutable_update BEFORE UPDATE ON {table} FOR EACH ROW EXECUTE FUNCTION pive_immutable_update()')
        op.execute('GRANT UPDATE (reserved_minor,settled_minor) ON research_budgets TO pive_runtime')
        op.execute('GRANT UPDATE (status,attempts,next_attempt_at,started_at,error_code,result_summary) ON research_runs TO pive_runtime')
        op.execute('GRANT UPDATE (status,actual_minor) ON research_reservations TO pive_runtime')
        op.create_check_constraint('research_budget_nonnegative','research_budgets','reserved_minor>=0 AND settled_minor>=0 AND cap_minor=150000')
        op.create_check_constraint('research_reservation_nonnegative','research_reservations','ceiling_minor>=0 AND (actual_minor IS NULL OR actual_minor>=0)')
def downgrade():Base.metadata.drop_all(op.get_bind(),tables=[Base.metadata.tables[n] for n in M2_TABLES])
