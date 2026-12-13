from alembic import op
from backend.storage import Base
import backend.runtime_storage
revision='0007_serverless_runtime'
down_revision='0006_calibration'
branch_labels=None
depends_on=None
def upgrade():
    Base.metadata.create_all(op.get_bind(),tables=[Base.metadata.tables['request_limits']])
    if op.get_bind().dialect.name=='postgresql':op.execute('GRANT SELECT,INSERT,DELETE ON request_limits TO pive_runtime')
def downgrade():Base.metadata.drop_all(op.get_bind(),tables=[Base.metadata.tables['request_limits']])
