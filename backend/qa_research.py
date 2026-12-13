"""M2 PostgreSQL checks; refuses any database without the fictional QA-only owner."""
import json
from concurrent.futures import ThreadPoolExecutor
from sqlalchemy import select,text
from sqlalchemy.orm import Session
from sqlalchemy.exc import DBAPIError
from backend.config import Settings
from backend.storage import engine_for,Owner,Offer
from backend.research_storage import ResearchRun,ResearchReservation,ResearchBudget
from backend.research_contracts import RunInput
from backend.research_core import create_run,release,ResearchError

def main():
    engine=engine_for(Settings().database_url);checks=[]
    with Session(engine) as db:
        owners=db.scalars(select(Owner)).all()
        assert len(owners)==1 and owners[0].email=='qa-owner@example.test','QA-only owner required'
        owner_id=owners[0].id;offer=db.scalar(select(Offer).where(Offer.owner_id==owner_id));offer_id=offer.id
    def reserve(_):
        with Session(engine) as db:
            try:
                run=create_run(db,db.get(Owner,owner_id),RunInput(offer_id=offer_id,queries=['Fictional PostgreSQL race'],approved=True,ceiling_inr_minor=90000,idea_budget_override_reason='Explicit QA concurrency probe'),Settings(testing=True));db.commit();return run.id
            except ResearchError as exc:db.rollback();return exc.code
    with ThreadPoolExecutor(2) as pool:results=list(pool.map(reserve,range(2)))
    assert results.count('MONTHLY_BUDGET_EXCEEDED')==1
    checks.append('Concurrent 900 INR reservations admit exactly one under 1500 INR cap')
    with Session(engine) as db:
        budget=db.scalar(select(ResearchBudget).where(ResearchBudget.owner_id==owner_id));assert budget.reserved_minor==90000
        run=db.get(ResearchRun,next(x for x in results if x!='MONTHLY_BUDGET_EXCEEDED'))
        reservation=db.scalar(select(ResearchReservation).where(ResearchReservation.run_ref==run.id))
        run_id=run.id
        release(db,db.get(Owner,owner_id),reservation,'fictional_QA_cancel');run.status='cancelled';db.commit()
    for statement in ["UPDATE research_runs SET payload='{}'::json WHERE id=:id","DELETE FROM research_runs WHERE id=:id"]:
        with engine.connect() as c:
            tx=c.begin()
            try:c.execute(text(statement),{'id':run_id})
            except DBAPIError:checks.append('Runtime immutable payload / premature delete guard rejected probe')
            else:raise AssertionError('Expected runtime guard rejection')
            finally:tx.rollback()
    with engine.connect() as c:
        assert not c.scalar(text("SELECT has_table_privilege(current_user,'research_costs','UPDATE')"))
        assert not c.scalar(text("SELECT has_column_privilege(current_user,'research_budgets','cap_minor','UPDATE')"))
        checks.append('Runtime cannot update settled cost facts or monthly cap')
    print(json.dumps({'passed':len(checks),'failed':0,'checks':checks,'database':'fictional QA only'}));engine.dispose()

if __name__=='__main__':main()
