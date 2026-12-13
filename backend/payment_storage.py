from sqlalchemy import String,ForeignKey,UniqueConstraint
from sqlalchemy.orm import Mapped,mapped_column
from backend.storage import Base,Record
class PaymentConnection(Record,Base):
    __tablename__='payment_connections'
    account_ref:Mapped[str]=mapped_column(String(100),unique=True)
class PaymentEvent(Record,Base):
    __tablename__='payment_events'
    connection_id:Mapped[str]=mapped_column(ForeignKey('payment_connections.id',ondelete='RESTRICT'),index=True)
    event_ref:Mapped[str]=mapped_column(String(150))
    __table_args__=(UniqueConstraint('connection_id','event_ref'),)
class PaymentBinding(Record,Base):
    __tablename__='payment_bindings'
    connection_id:Mapped[str]=mapped_column(ForeignKey('payment_connections.id',ondelete='RESTRICT'),index=True)
    cohort_id:Mapped[str]=mapped_column(ForeignKey('cohorts.id',ondelete='RESTRICT'),index=True)
    payment_ref:Mapped[str]=mapped_column(String(100))
    __table_args__=(UniqueConstraint('connection_id','payment_ref'),)
class PaymentReconciliation(Record,Base):
    __tablename__='payment_reconciliations'
    connection_id:Mapped[str]=mapped_column(ForeignKey('payment_connections.id',ondelete='RESTRICT'),index=True)
IMMUTABLE_PAYMENTS=(PaymentConnection,PaymentEvent,PaymentBinding,PaymentReconciliation)
M6_TABLES=tuple(c.__tablename__ for c in IMMUTABLE_PAYMENTS)
