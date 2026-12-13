"""Read-only fictional calibration audit and rollback-only PostgreSQL probes."""
import json
from sqlalchemy import select,text
from sqlalchemy.orm import Session
from sqlalchemy.exc import DBAPIError
from backend.config import Settings
from backend.storage import Owner,engine_for
from backend.calibration_storage import CalibrationReport,M8_TABLES

def main():
 engine=engine_for(Settings().database_url);checks=[]
 with Session(engine) as db:
  owners=db.scalars(select(Owner)).all();assert len(owners)==1 and owners[0].email=='qa-owner@example.test';r=db.scalar(select(CalibrationReport).order_by(CalibrationReport.created_at.desc()));assert r and r.version==2
  assert all(not g['analysis']['available'] and g['analysis']['n']==0 for g in r.payload['groups']);assert r.payload['fixture_rows_excluded_from_analysis']==2;assert any(row.get('contribution_minor')==23000 for row in r.payload['rows']);checks.append('Fictional recorded contribution230 INR; two fixture rows excluded; real analysis n=0');id=r.id
 for table in M8_TABLES:
  with engine.connect() as c:assert not c.scalar(text("SELECT has_table_privilege(current_user,:table,'UPDATE')"),{'table':table});checks.append('No runtime UPDATE on '+table)
 for sql in ["UPDATE calibration_reports SET payload='{}'::json WHERE id=:id","DELETE FROM calibration_reports WHERE id=:id"]:
  with engine.connect() as c:
   tx=c.begin()
   try:c.execute(text(sql),{'id':id})
   except DBAPIError:checks.append('Retained report mutation/deletion rejected')
   else:raise AssertionError('Expected immutable database rejection')
   finally:tx.rollback()
 print(json.dumps({'passed':len(checks),'failed':0,'checks':checks,'fictional_QA_only':True}));engine.dispose()
if __name__=='__main__':main()
