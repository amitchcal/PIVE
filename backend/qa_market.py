"""Guard probes use fictional QA records and always roll back mutations."""
import json
from sqlalchemy import text,select
from sqlalchemy.orm import Session
from sqlalchemy.exc import DBAPIError
from backend.config import Settings
from backend.storage import engine_for,Owner
from backend.market_storage import MarketObservation

def main():
    engine=engine_for(Settings().database_url);checks=[]
    with Session(engine) as db:
        owners=db.scalars(select(Owner)).all();assert len(owners)==1 and owners[0].email=='qa-owner@example.test','Fictional QA-only owner required'
        row=db.scalar(select(MarketObservation));assert row is not None,'Run M3 browser fixtures first';id_=row.id
    for table in ['market_plans','market_artifacts','market_observations']:
        with engine.connect() as c:
            assert not c.scalar(text("SELECT has_table_privilege(current_user,:table,'UPDATE')"),{'table':table})
            checks.append('No runtime UPDATE on '+table)
    for sql in ["UPDATE market_observations SET payload='{}'::json WHERE id=:id","DELETE FROM market_observations WHERE id=:id"]:
        with engine.connect() as c:
            tx=c.begin()
            try:c.execute(text(sql),{'id':id_})
            except DBAPIError:checks.append('Immutable update or premature delete rejected; rolled back')
            else:raise AssertionError('Expected database guard rejection')
            finally:tx.rollback()
    print(json.dumps({'passed':len(checks),'failed':0,'checks':checks,'database':'pive-m3-qa only'}));engine.dispose()

if __name__=='__main__':main()
