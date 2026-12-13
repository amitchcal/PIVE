"""Explicit fictional browser-test setup. Not run by normal application startup."""
from sqlalchemy import select
from sqlalchemy.orm import Session
from backend.config import Settings
from backend.storage import engine_for,Owner
from backend.security import password_hash
from backend.cli import seed

if __name__=='__main__':
    engine=engine_for(Settings().database_url)
    with Session(engine) as db:
        if db.scalar(select(Owner)):raise SystemExit('QA seed refuses an existing owner database')
        owner=Owner(email='qa-owner@example.test',password_hash=password_hash('fictional-browser-test-password'))
        db.add(owner);db.commit();seed(db,owner)
    print('Three fictional offers and a fictional QA-only owner created.')
