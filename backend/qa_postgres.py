"""Read-only database guard checks and hand audit of3 fictional seed snapshots.

Uses runtime credentials already scoped to the isolated local PIVE database.
Mutating guard probes run in transactions which are always rolled back.
"""
import json
from decimal import Decimal
from sqlalchemy import text,select
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session
from backend.config import Settings
from backend.storage import engine_for,Owner,Idea,Offer,Score
from backend.domain import score,digest,utc

def main():
    engine=engine_for(Settings().database_url);results=[]
    with engine.connect() as conn:
        role=conn.scalar(text('SELECT current_user'))
        assert role=='pive_runtime'
        results.append({'check':'runtime_role','result':'PASS','detail':role})
        version_table=conn.scalar(text("SELECT EXISTS (SELECT 1 FROM pg_catalog.pg_class WHERE relname='alembic_version')"))
        assert version_table
        results.append({'check':'migration_version_table_exists','result':'PASS'})
        ddl=conn.scalar(text("SELECT has_schema_privilege(current_user,'public','CREATE')"))
        assert not ddl
        results.append({'check':'no_runtime_ddl','result':'PASS'})
        update=conn.scalar(text("SELECT has_table_privilege(current_user,'scores','UPDATE')"))
        assert not update
        results.append({'check':'no_runtime_snapshot_update','result':'PASS'})
        triggers=conn.scalar(text("SELECT count(*) FROM information_schema.triggers WHERE event_object_table='scores'"))
        assert triggers>=2
        results.append({'check':'snapshot_update_and_delete_guards','result':'PASS','detail':triggers})
    with Session(engine) as db:
        owner=db.scalar(select(Owner).where(Owner.email=='qa-owner@example.test'))
        assert owner is not None
        ideas=db.scalars(select(Idea).where(Idea.owner_id==owner.id)).all()
        seeds=[x for x in ideas if x.payload['name'].startswith('FICTIONAL — ')]
        assert len(seeds)==3
        first_score_id=None
        for idea in seeds:
            offer=db.scalar(select(Offer).where(Offer.idea_id==idea.id))
            s=db.scalar(select(Score).where(Score.offer_id==offer.id))
            first_score_id=first_score_id or s.id
            snapshot=s.payload['input_snapshot']
            # Independent hand expectation: no evidence = zero earned/coverage/ECI, upper100/PARK.
            assert Decimal(s.payload['pcvi'])==0 and Decimal(s.payload['eci'])==0 and s.payload['coverage']==0 and Decimal(s.payload['upper_bound'])==100
            assert s.payload['recommendation']=='PARK' and all(r['level'] is None for r in s.payload['criteria'])
            assert digest(snapshot)==s.payload['input_sha256']
            replay=score(snapshot['offer'],snapshot['evidence'],utc(__import__('datetime').datetime.fromisoformat(snapshot['cutoff_at'])),snapshot['context'])
            assert replay['pcvi']==s.payload['pcvi'] and replay['criteria']==s.payload['criteria']
            results.append({'check':'independent_seed_snapshot_audit','result':'PASS','idea':idea.payload['name'],'expected':'0 PCVI /0 ECI /0 coverage /100 upper /PARK'})
    for name,statement in [('runtime_update_rejected','UPDATE scores SET payload=payload WHERE id=:id'),('premature_delete_rejected','DELETE FROM scores WHERE id=:id')]:
        rejected=False
        try:
            with engine.begin() as conn:conn.execute(text(statement),{'id':first_score_id})
        except DBAPIError:rejected=True
        assert rejected,name
        results.append({'check':name,'result':'PASS','detail':'Probe rejected and transaction rolled back; fixture unchanged'})
    print(json.dumps({'checks':results,'passed':len(results),'failed':0},indent=2))

if __name__=='__main__':main()
