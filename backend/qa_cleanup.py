"""Clean only the known fictional QA dataset using the migration-admin role.

Refuses any other owner, non-fictional idea, or non-fixture evidence source.
Not used by normal startup, retention maintenance, or owner-data deletion.
"""
import os,json
from sqlalchemy import create_engine,text

def main():
    engine=create_engine(os.environ['MIGRATION_DATABASE_URL'])
    with engine.begin() as c:
        owners=c.execute(text('SELECT email FROM owners')).scalars().all()
        if owners!=['qa-owner@example.test']:raise RuntimeError('Not an exclusive QA owner database; refusing cleanup')
        names=c.execute(text('SELECT payload FROM ideas')).scalars().all()
        if not names or not all(x['name'].startswith('FICTIONAL') for x in names):raise RuntimeError('Non-fictional idea found; refusing cleanup')
        evidence=c.execute(text('SELECT payload FROM evidence')).scalars().all()
        if not all(x['source_ref'].startswith('fixture:') for x in evidence):raise RuntimeError('Non-fixture evidence found; refusing cleanup')
        count=len(names)
        # TRUNCATE bypasses retention DELETE triggers only in this proven disposable QA dataset.
        c.exec_driver_sql('TRUNCATE TABLE idempotency_records, decisions, scores, evidence_reviews, evidence, hypotheses, offers, ideas, audit_events, imports, rule_sets, sessions, owners CASCADE')
    print(json.dumps({'fictional_ideas_removed':count,'qa_owner_removed':True,'real_owner_data_touched':False,'ready_for_owner_bootstrap':True}))
    engine.dispose()

if __name__=='__main__':main()
