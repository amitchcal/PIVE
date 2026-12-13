"""Isolated M6 fictional ledger audit and rollback-only permission probes."""
import json
from sqlalchemy import select,text
from sqlalchemy.orm import Session
from sqlalchemy.exc import DBAPIError
from backend.config import Settings
from backend.storage import Owner,engine_for
from backend.payment_storage import M6_TABLES,PaymentEvent,PaymentReconciliation

def main():
    engine=engine_for(Settings().database_url);checks=[]
    with Session(engine) as db:
        owners=db.scalars(select(Owner)).all();assert len(owners)==1 and owners[0].email=='qa-owner@example.test','Isolated fictional QA only'
        snapshot=db.scalar(select(PaymentReconciliation).order_by(PaymentReconciliation.created_at.desc()));assert snapshot and snapshot.payload['test_only'] and snapshot.payload['reconciled'];id=snapshot.id
        m=snapshot.payload['ledger'];assert (m['captured_minor'],m['processed_refunds_minor'],m['net_cash_minor'])==(10000,2500,7500);checks.append('Fictional hand fixture:100 INR capture,25 INR partial refund,75 INR net cash')
        for r in db.scalars(select(PaymentEvent)).all():assert 'must-not-store' not in json.dumps(r.payload)
        checks.append('Sanitized receipt privacy')
    for t in M6_TABLES:
        with engine.connect() as c:
            assert not c.scalar(text("SELECT has_table_privilege(current_user,:table,'UPDATE')"),{'table':t});checks.append('No runtime UPDATE on '+t)
    for sql in ["UPDATE payment_reconciliations SET payload='{}'::json WHERE id=:id","DELETE FROM payment_reconciliations WHERE id=:id"]:
        with engine.connect() as c:
            tx=c.begin()
            try:c.execute(text(sql),{'id':id})
            except DBAPIError:checks.append('Snapshot mutation/premature deletion rejected')
            else:raise AssertionError('Expected rejection')
            finally:tx.rollback()
    print(json.dumps({'passed':len(checks),'failed':0,'checks':checks,'database':'isolated fictional M6 QA'}));engine.dispose()
if __name__=='__main__':main()
