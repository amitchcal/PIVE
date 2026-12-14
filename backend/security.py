from __future__ import annotations
from datetime import timedelta
from hashlib import sha256
import secrets
import re
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError, InvalidHashError
from backend.domain import now, utc

hasher=PasswordHasher(time_cost=3,memory_cost=65536,parallelism=2)
DUMMY=hasher.hash('not-a-real-owner-password')
def token_hash(value):return sha256(value.encode()).hexdigest()
def secret():return secrets.token_urlsafe(32)
def password_hash(value):
    value=value.strip()
    if len(value)<8 or len(value)>256:raise ValueError('Use a password between 8 and 256 characters')
    return hasher.hash(value)

PASSWORD_HELP='Use 8–256 characters with an uppercase letter, a lowercase letter, a number and a special character. Leading and trailing spaces are removed.'

def validate_password(value):
    value=value.strip()
    if not 8<=len(value)<=256 or not all(re.search(pattern,value) for pattern in [r'[A-Z]',r'[a-z]',r'[0-9]',r'[^\w\s]|_']):raise ValueError(PASSWORD_HELP)
    return value
def verify(value,stored):
    # Try the original value first to preserve pre-upgrade passwords with spaces.
    try:
        if hasher.verify(stored or DUMMY,value):return True
    except (VerificationError,InvalidHashError):pass
    if value!=value.strip():
        try:return hasher.verify(stored or DUMMY,value.strip())
        except (VerificationError,InvalidHashError):pass
    return False
def session_valid(s):
    return utc(s.expires_at)>now() and utc(s.last_seen)+timedelta(minutes=30)>now()
