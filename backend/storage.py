from __future__ import annotations

from datetime import timedelta
import os
import uuid
from sqlalchemy import create_engine, String, Text, DateTime, ForeignKey, Integer, UniqueConstraint, event, JSON, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, Session, declared_attr
from sqlalchemy.pool import StaticPool
from backend.domain import now, utc

class Base(DeclarativeBase):pass
def uid():return str(uuid.uuid4())

class Owner(Base):
    __tablename__='owners'
    id: Mapped[str]=mapped_column(String(36),primary_key=True,default=uid)
    email: Mapped[str]=mapped_column(String(254),unique=True)
    password_hash: Mapped[str]=mapped_column(Text)
    created_at: Mapped[object]=mapped_column(DateTime(timezone=True),default=now)
    expires_at: Mapped[object]=mapped_column(DateTime(timezone=True),default=lambda:now()+timedelta(days=90))

class LoginSession(Base):
    __tablename__='sessions'
    id: Mapped[str]=mapped_column(String(64),primary_key=True)
    owner_id: Mapped[str]=mapped_column(ForeignKey('owners.id',ondelete='CASCADE'))
    csrf_hash: Mapped[str]=mapped_column(String(64))
    created_at: Mapped[object]=mapped_column(DateTime(timezone=True),default=now)
    last_seen: Mapped[object]=mapped_column(DateTime(timezone=True),default=now)
    expires_at: Mapped[object]=mapped_column(DateTime(timezone=True))

class Record:
    id: Mapped[str]=mapped_column(String(36),primary_key=True,default=uid)
    @declared_attr
    def owner_id(cls)->Mapped[str]:return mapped_column(ForeignKey('owners.id',ondelete='CASCADE'),index=True)
    created_at: Mapped[object]=mapped_column(DateTime(timezone=True),default=now,index=True)
    expires_at: Mapped[object]=mapped_column(DateTime(timezone=True),default=lambda:now()+timedelta(days=90),index=True)
    payload: Mapped[dict]=mapped_column(JSON)

class Idea(Record,Base):
    __tablename__='ideas'
    archived: Mapped[int]=mapped_column(Integer,default=0)
    revision: Mapped[int]=mapped_column(Integer,default=1)

class Offer(Record,Base):
    __tablename__='offers'
    idea_id: Mapped[str]=mapped_column(ForeignKey('ideas.id',ondelete='CASCADE'),index=True)
    version: Mapped[int]=mapped_column(Integer)
    __table_args__=(UniqueConstraint('idea_id','version'),)

class Hypothesis(Record,Base):
    __tablename__='hypotheses'
    offer_id: Mapped[str]=mapped_column(ForeignKey('offers.id',ondelete='CASCADE'),index=True)

class Evidence(Record,Base):
    __tablename__='evidence'
    offer_id: Mapped[str]=mapped_column(ForeignKey('offers.id',ondelete='CASCADE'),index=True)
    artifact_hash: Mapped[str]=mapped_column(String(64),index=True)
    observation_key: Mapped[str]=mapped_column(String(64),index=True)

class Review(Record,Base):
    __tablename__='evidence_reviews'
    evidence_id: Mapped[str]=mapped_column(ForeignKey('evidence.id',ondelete='CASCADE'),index=True)

class Score(Record,Base):
    __tablename__='scores'
    offer_id: Mapped[str]=mapped_column(ForeignKey('offers.id',ondelete='CASCADE'),index=True)

class Decision(Record,Base):
    __tablename__='decisions'
    score_id: Mapped[str]=mapped_column(ForeignKey('scores.id',ondelete='CASCADE'),index=True)

class Audit(Record,Base):__tablename__='audit_events'
class Import(Record,Base):__tablename__='imports'
class Rule(Record,Base):__tablename__='rule_sets'

class Idempotency(Record,Base):
    __tablename__='idempotency_records'
    key: Mapped[str]=mapped_column(String(128))
    route: Mapped[str]=mapped_column(String(200))
    request_hash: Mapped[str]=mapped_column(String(64))
    __table_args__=(UniqueConstraint('owner_id','route','key'),)

IMMUTABLE=(Offer,Hypothesis,Evidence,Review,Score,Decision,Audit,Import,Rule,Idempotency)
@event.listens_for(Session,'before_flush')
def immutable(session,*_):
    from backend.research_storage import IMMUTABLE_RESEARCH
    from backend.market_storage import IMMUTABLE_MARKET
    from backend.commercial_storage import IMMUTABLE_COMMERCIAL
    from backend.payment_storage import IMMUTABLE_PAYMENTS
    from backend.calibration_storage import IMMUTABLE_CALIBRATION
    protected=IMMUTABLE_CALIBRATION+IMMUTABLE+IMMUTABLE_RESEARCH+IMMUTABLE_MARKET+IMMUTABLE_COMMERCIAL+IMMUTABLE_PAYMENTS
    for obj in session.dirty:
        if isinstance(obj,protected) and session.is_modified(obj,include_collections=False):
            raise ValueError('Immutable record; append a new version')
    for obj in session.deleted:
        if isinstance(obj,protected) and utc(obj.expires_at)>now():
            raise ValueError('Retained immutable record cannot be deleted')

def engine_for(url: str):
    args={'pool_pre_ping':True}
    if url.startswith('sqlite'):
        args['connect_args']={'check_same_thread':False}
        if ':memory:' in url:args['poolclass']=StaticPool
    if url.startswith('postgresql') and os.getenv('PIVE_SERVERLESS','false').lower()=='true':
        from sqlalchemy.pool import NullPool
        args['poolclass']=NullPool
        args['connect_args']={'prepare_threshold':None,'connect_timeout':10}
    engine=create_engine(url,**args)
    schema=os.getenv('PIVE_DATABASE_SCHEMA','')
    if schema:
        import re
        if not re.fullmatch('[a-z][a-z0-9_]{0,62}',schema):raise ValueError('Invalid database schema')
        if not url.startswith('postgresql'):raise ValueError('Private schema requires PostgreSQL')
        engine=engine.execution_options(schema_translate_map={None:schema})
    if url.startswith('sqlite'):
        @event.listens_for(engine,'connect')
        def fk(conn,_):conn.execute('PRAGMA foreign_keys=ON')
    return engine

def dump(record):
    data=dict(id=record.id,created_at=utc(record.created_at).isoformat(),expires_at=utc(record.expires_at).isoformat(),payload=record.payload)
    for key in ['idea_id','offer_id','version','revision','archived','evidence_id','score_id','artifact_hash','artifact_id','experiment_id','cohort_id','import_id','source_system','event_ref','connection_id','payment_ref','account_ref','forecast_id','snapshot_id']:
        if hasattr(record,key):data[key]=getattr(record,key)
    return data

def purge_expired(db: Session, cutoff=None):
    from backend.research_core import purge_research
    from backend.market_storage import MarketObservation,MarketArtifact,MarketPlan
    from backend.commercial_storage import AnalyticsSnapshot,CommercialRecord,CommercialImport,ExperimentEvent,Cohort,Experiment
    from backend.payment_storage import PaymentReconciliation,PaymentBinding,PaymentEvent,PaymentConnection
    from backend.calibration_storage import CalibrationReport,CalibrationOutcome,CalibrationForecast
    from backend.runtime_storage import RequestLimit
    from backend.auth_storage import AuthChallenge
    cutoff=cutoff or now();counts={}
    counts['request_limits']=db.query(RequestLimit).filter(RequestLimit.expires_at<=cutoff).delete(synchronize_session=False)
    counts['auth_challenges']=db.query(AuthChallenge).filter(AuthChallenge.expires_at<=cutoff).delete(synchronize_session=False)
    for cls in [CalibrationReport,CalibrationOutcome,CalibrationForecast,PaymentReconciliation,PaymentBinding,PaymentEvent,PaymentConnection,AnalyticsSnapshot,CommercialRecord,CommercialImport,ExperimentEvent,Cohort,Experiment,MarketObservation,MarketArtifact,MarketPlan]:
        rows=db.scalars(select(cls).where(cls.expires_at<=cutoff)).all();counts[cls.__tablename__]=len(rows)
        for row in rows:db.delete(row)
        db.flush()
    counts.update(purge_research(db,cutoff))
    # Lineage expiry ensures children are never longer-lived than their parents.
    for model in [Idempotency,Decision,Score,Review,Evidence,Hypothesis,Offer,Idea,Audit,Import,Rule,LoginSession,Owner]:
        rows=db.scalars(select(model).where(model.expires_at<=cutoff)).all()
        counts[model.__tablename__]=len(rows)
        for row in rows:db.delete(row)
        db.flush()
    db.commit()
    return counts

# Register M2 tables before test/schema initialization; no database operation occurs here.
from backend import research_storage as _research_storage
from backend import market_storage as _market_storage
from backend import commercial_storage as _commercial_storage

from backend import payment_storage as _payment_storage

from backend import calibration_storage as _calibration_storage

from backend import runtime_storage as _runtime_storage
from backend import auth_storage as _auth_storage
