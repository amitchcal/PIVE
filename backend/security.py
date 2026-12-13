from __future__ import annotations
from datetime import timedelta
from hashlib import sha256
import secrets
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError, InvalidHashError
from backend.domain import now, utc

hasher=PasswordHasher(time_cost=3,memory_cost=65536,parallelism=2)
DUMMY=hasher.hash('not-a-real-owner-password')
def token_hash(value):return sha256(value.encode()).hexdigest()
def secret():return secrets.token_urlsafe(32)
def password_hash(value):
    if len(value)<12 or len(value)>256:raise ValueError('Use a password between 12 and 256 characters')
    return hasher.hash(value)
def verify(value,stored):
    try:return hasher.verify(stored or DUMMY,value)
    except (VerificationError,InvalidHashError):return False
def session_valid(s):
    return utc(s.expires_at)>now() and utc(s.last_seen)+timedelta(minutes=30)>now()
