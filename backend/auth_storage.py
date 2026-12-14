"""Short-lived, hashed email verification and password recovery challenges."""
from datetime import timedelta
from sqlalchemy import String,Text,DateTime,ForeignKey
from sqlalchemy.orm import Mapped,mapped_column
from backend.storage import Base
from backend.domain import now

class AuthChallenge(Base):
    __tablename__='auth_challenges'
    id: Mapped[str]=mapped_column(String(64),primary_key=True)
    purpose: Mapped[str]=mapped_column(String(16))
    email: Mapped[str]=mapped_column(String(254),index=True)
    owner_id: Mapped[str|None]=mapped_column(ForeignKey('owners.id',ondelete='CASCADE'),nullable=True,index=True)
    pending_password_hash: Mapped[str|None]=mapped_column(Text,nullable=True)
    created_at: Mapped[object]=mapped_column(DateTime(timezone=True),default=now)
    expires_at: Mapped[object]=mapped_column(DateTime(timezone=True),default=lambda:now()+timedelta(minutes=30),index=True)
