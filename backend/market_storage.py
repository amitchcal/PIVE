from sqlalchemy import ForeignKey,String
from sqlalchemy.orm import Mapped,mapped_column
from backend.storage import Base,Record

class MarketPlan(Record,Base):
    __tablename__='market_plans'
    offer_id: Mapped[str]=mapped_column(ForeignKey('offers.id',ondelete='RESTRICT'),index=True)

class MarketArtifact(Record,Base):
    __tablename__='market_artifacts'
    offer_id: Mapped[str]=mapped_column(ForeignKey('offers.id',ondelete='RESTRICT'),index=True)
    artifact_hash: Mapped[str]=mapped_column(String(64),index=True)

class MarketObservation(Record,Base):
    __tablename__='market_observations'
    offer_id: Mapped[str]=mapped_column(ForeignKey('offers.id',ondelete='RESTRICT'),index=True)
    artifact_id: Mapped[str | None]=mapped_column(ForeignKey('market_artifacts.id',ondelete='RESTRICT'),nullable=True,index=True)

IMMUTABLE_MARKET=(MarketPlan,MarketArtifact,MarketObservation)
M3_TABLES=['market_plans','market_artifacts','market_observations']
