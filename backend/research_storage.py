"""M2 research records; financial approvals are separate original records from research content."""
from sqlalchemy import String,Integer,DateTime,ForeignKey,UniqueConstraint,JSON
from sqlalchemy.orm import Mapped,mapped_column
from backend.storage import Base,Record

class ResearchBudget(Record,Base):
    __tablename__='research_budgets'
    month_key: Mapped[str]=mapped_column(String(7))
    cap_minor: Mapped[int]=mapped_column(Integer,default=150000)
    reserved_minor: Mapped[int]=mapped_column(Integer,default=0)
    settled_minor: Mapped[int]=mapped_column(Integer,default=0)
    __table_args__=(UniqueConstraint('owner_id','month_key'),)

class ResearchRun(Record,Base):
    __tablename__='research_runs'
    offer_id: Mapped[str]=mapped_column(ForeignKey('offers.id',ondelete='RESTRICT'),index=True)
    status: Mapped[str]=mapped_column(String(32),default='reserved',index=True)
    attempts: Mapped[int]=mapped_column(Integer,default=0)
    next_attempt_at: Mapped[object | None]=mapped_column(DateTime(timezone=True),nullable=True)
    started_at: Mapped[object | None]=mapped_column(DateTime(timezone=True),nullable=True)
    error_code: Mapped[str | None]=mapped_column(String(80),nullable=True)
    result_summary: Mapped[dict]=mapped_column(JSON,default=dict)

class ResearchReservation(Record,Base):
    __tablename__='research_reservations'
    budget_id: Mapped[str]=mapped_column(ForeignKey('research_budgets.id',ondelete='RESTRICT'),index=True)
    run_ref: Mapped[str]=mapped_column(String(36),unique=True)
    idea_ref: Mapped[str]=mapped_column(String(36),index=True)
    ceiling_minor: Mapped[int]=mapped_column(Integer)
    status: Mapped[str]=mapped_column(String(24),default='held')
    actual_minor: Mapped[int | None]=mapped_column(Integer,nullable=True)

class ResearchCost(Record,Base):
    __tablename__='research_costs'
    reservation_id: Mapped[str]=mapped_column(ForeignKey('research_reservations.id',ondelete='RESTRICT'),unique=True)
    billing_ref: Mapped[str]=mapped_column(String(200))
    amount_minor: Mapped[int]=mapped_column(Integer)
    __table_args__=(UniqueConstraint('owner_id','billing_ref'),)

class ResearchClaim(Record,Base):
    __tablename__='research_claims'
    run_id: Mapped[str]=mapped_column(ForeignKey('research_runs.id',ondelete='RESTRICT'),index=True)
    offer_id: Mapped[str]=mapped_column(ForeignKey('offers.id',ondelete='RESTRICT'),index=True)
    source_key: Mapped[str]=mapped_column(String(64),index=True)
    fingerprint: Mapped[str]=mapped_column(String(64))
    __table_args__=(UniqueConstraint('owner_id','offer_id','fingerprint'),)

class IdeaSuggestion(Record,Base):
    __tablename__='idea_suggestions'
    run_id: Mapped[str]=mapped_column(ForeignKey('research_runs.id',ondelete='RESTRICT'),index=True)
    offer_id: Mapped[str]=mapped_column(ForeignKey('offers.id',ondelete='RESTRICT'),index=True)

class SuggestionReview(Record,Base):
    __tablename__='suggestion_reviews'
    suggestion_id: Mapped[str]=mapped_column(ForeignKey('idea_suggestions.id',ondelete='RESTRICT'),unique=True)

class ResearchCache(Record,Base):
    __tablename__='research_cache'
    cache_key: Mapped[str]=mapped_column(String(64),index=True)
    fresh_until: Mapped[object]=mapped_column(DateTime(timezone=True),index=True)

class ResearchDocument(Record,Base):
    __tablename__='research_documents'
    offer_id: Mapped[str]=mapped_column(ForeignKey('offers.id',ondelete='RESTRICT'),index=True)

class CallbackReceipt(Record,Base):
    __tablename__='research_callback_receipts'
    run_id: Mapped[str]=mapped_column(ForeignKey('research_runs.id',ondelete='RESTRICT'),index=True)
    key_id: Mapped[str]=mapped_column(String(64))
    event_id: Mapped[str]=mapped_column(String(128))
    nonce: Mapped[str]=mapped_column(String(128))
    body_hash: Mapped[str]=mapped_column(String(64))
    __table_args__=(UniqueConstraint('key_id','event_id'),UniqueConstraint('key_id','nonce'))

IMMUTABLE_RESEARCH=(ResearchCost,ResearchClaim,IdeaSuggestion,SuggestionReview,ResearchCache,ResearchDocument,CallbackReceipt)
M2_TABLES=['research_budgets','research_runs','research_reservations','research_costs','research_claims','idea_suggestions','suggestion_reviews','research_cache','research_documents','research_callback_receipts']
