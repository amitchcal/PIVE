"""Transient rolling-window attempt receipts; never exported or restored as sessions."""
from sqlalchemy import String,DateTime
from sqlalchemy.orm import Mapped,mapped_column
from backend.storage import Base,uid
class RequestLimit(Base):
    __tablename__='request_limits'
    id:Mapped[str]=mapped_column(String(36),primary_key=True,default=uid)
    key_hash:Mapped[str]=mapped_column(String(64),index=True)
    created_at:Mapped[object]=mapped_column(DateTime(timezone=True))
    expires_at:Mapped[object]=mapped_column(DateTime(timezone=True),index=True)
