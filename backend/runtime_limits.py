"""Shared rolling windows committed independently of rejected-login transactions."""
import hashlib,json,math,threading
from datetime import timedelta
from contextlib import nullcontext
from sqlalchemy import delete,select,func,insert,text
from backend.runtime_storage import RequestLimit
from backend.domain import now,utc
_local_lock=threading.Lock()
def consume(engine,key,maximum,seconds,at=None):
    at=at or now();identity=hashlib.sha256(json.dumps(list(key),separators=(',',':')).encode()).hexdigest()
    pg=engine.dialect.name=='postgresql'
    with (nullcontext() if pg else _local_lock):
        with engine.begin() as connection:
            if pg:
                lock=int.from_bytes(bytes.fromhex(identity[:16]),'big',signed=True)
                connection.execute(text('SELECT pg_advisory_xact_lock(:key)'),{'key':lock})
            connection.execute(delete(RequestLimit).where(RequestLimit.expires_at<=at))
            count,earliest=connection.execute(select(func.count(),func.min(RequestLimit.expires_at)).where(RequestLimit.key_hash==identity,RequestLimit.expires_at>at)).one()
            if count>=maximum:return False,max(1,math.ceil((utc(earliest)-at).total_seconds()))
            connection.execute(insert(RequestLimit).values(key_hash=identity,created_at=at,expires_at=at+timedelta(seconds=seconds)))
    return True,seconds
