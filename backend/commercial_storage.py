from sqlalchemy import ForeignKey,String,UniqueConstraint
from sqlalchemy.orm import Mapped,mapped_column
from backend.storage import Base,Record
class Experiment(Record,Base):
    __tablename__='experiments'
    offer_id:Mapped[str]=mapped_column(ForeignKey('offers.id',ondelete='RESTRICT'),index=True)
class Cohort(Record,Base):
    __tablename__='cohorts'
    experiment_id:Mapped[str]=mapped_column(ForeignKey('experiments.id',ondelete='RESTRICT'),unique=True)
    offer_id:Mapped[str]=mapped_column(ForeignKey('offers.id',ondelete='RESTRICT'),index=True)
class ExperimentEvent(Record,Base):
    __tablename__='experiment_events'
    experiment_id:Mapped[str]=mapped_column(ForeignKey('experiments.id',ondelete='RESTRICT'),index=True)
class CommercialImport(Record,Base):
    __tablename__='commercial_imports'
    cohort_id:Mapped[str]=mapped_column(ForeignKey('cohorts.id',ondelete='RESTRICT'),index=True)
class CommercialRecord(Record,Base):
    __tablename__='commercial_records'
    cohort_id:Mapped[str]=mapped_column(ForeignKey('cohorts.id',ondelete='RESTRICT'),index=True)
    import_id:Mapped[str]=mapped_column(ForeignKey('commercial_imports.id',ondelete='RESTRICT'),index=True)
    source_system:Mapped[str]=mapped_column(String(40))
    event_ref:Mapped[str]=mapped_column(String(160))
    __table_args__=(UniqueConstraint('owner_id','source_system','event_ref'),)
class AnalyticsSnapshot(Record,Base):
    __tablename__='analytics_snapshots'
    cohort_id:Mapped[str]=mapped_column(ForeignKey('cohorts.id',ondelete='RESTRICT'),index=True)
    offer_id:Mapped[str]=mapped_column(ForeignKey('offers.id',ondelete='RESTRICT'),index=True)
IMMUTABLE_COMMERCIAL=(Experiment,Cohort,ExperimentEvent,CommercialImport,CommercialRecord,AnalyticsSnapshot)
M5_TABLES=[c.__tablename__ for c in IMMUTABLE_COMMERCIAL]
