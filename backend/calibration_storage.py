from sqlalchemy import ForeignKey,Integer,UniqueConstraint
from sqlalchemy.orm import Mapped,mapped_column
from backend.storage import Base,Record
class CalibrationForecast(Record,Base):
    __tablename__='calibration_forecasts'
    offer_id:Mapped[str]=mapped_column(ForeignKey('offers.id',ondelete='RESTRICT'),index=True)
    score_id:Mapped[str]=mapped_column(ForeignKey('scores.id',ondelete='RESTRICT'),index=True)
    experiment_id:Mapped[str]=mapped_column(ForeignKey('experiments.id',ondelete='RESTRICT'),unique=True)
class CalibrationOutcome(Record,Base):
    __tablename__='calibration_outcomes'
    forecast_id:Mapped[str]=mapped_column(ForeignKey('calibration_forecasts.id',ondelete='RESTRICT'),index=True)
    snapshot_id:Mapped[str]=mapped_column(ForeignKey('analytics_snapshots.id',ondelete='RESTRICT'),index=True)
class CalibrationReport(Record,Base):
    __tablename__='calibration_reports'
    offer_id:Mapped[str]=mapped_column(ForeignKey('offers.id',ondelete='RESTRICT'),index=True)
    version:Mapped[int]=mapped_column(Integer)
    __table_args__=(UniqueConstraint('owner_id','offer_id','version'),)
IMMUTABLE_CALIBRATION=(CalibrationForecast,CalibrationOutcome,CalibrationReport)
M8_TABLES=tuple(t.__tablename__ for t in IMMUTABLE_CALIBRATION)
