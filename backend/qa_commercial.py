"""Read-only financial fixture audit and rollback-only database guard probes."""
import json
from sqlalchemy import select,text
from sqlalchemy.orm import Session
from sqlalchemy.exc import DBAPIError
from backend.config import Settings
from backend.storage import Owner,engine_for
from backend.commercial_storage import Experiment,AnalyticsSnapshot,M5_TABLES
def main():
    engine=engine_for(Settings().database_url);checks=[]
    with Session(engine) as db:
        owners=db.scalars(select(Owner)).all();assert len(owners)==1 and owners[0].email=='qa-owner@example.test','Fictional QA-only database required'
        assert all(e.payload['fixture'] for e in db.scalars(select(Experiment)).all())
        snapshot=db.scalar(select(AnalyticsSnapshot).order_by(AnalyticsSnapshot.created_at.desc()));assert snapshot and snapshot.payload['fixture']
        m=snapshot.payload['metrics'];assert m['net_revenue_minor']==48000 and m['contribution_minor']==23000 and m['independent_net_paid_buyers']==5
        assert snapshot.payload['reconciled'] and snapshot.payload['outcome']=='SUCCESS';id_=snapshot.id
        checks.append('Hand financial fixture:480 INR revenue,230 INR contribution,5 independent buyers')
    for t in M5_TABLES:
        with engine.connect() as c:
            assert not c.scalar(text("SELECT has_table_privilege(current_user,:table,'UPDATE')"),{'table':t});checks.append('No runtime UPDATE on '+t)
    for sql in ["UPDATE analytics_snapshots SET payload='{}'::json WHERE id=:id","DELETE FROM analytics_snapshots WHERE id=:id"]:
        with engine.connect() as c:
            tx=c.begin()
            try:c.execute(text(sql),{'id':id_})
            except DBAPIError:checks.append('Snapshot mutation/premature delete rejected and rolled back')
            else:raise AssertionError('Database guard did not reject probe')
            finally:tx.rollback()
    print(json.dumps({'passed':len(checks),'failed':0,'checks':checks,'database':'isolated fictional M5 QA only'}));engine.dispose()
if __name__=='__main__':main()
