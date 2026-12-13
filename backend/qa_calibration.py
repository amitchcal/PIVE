"""Isolated fake-owner historical clock simulation; never run on main or real data."""
import json
from datetime import datetime,timedelta
from sqlalchemy import select
from sqlalchemy.orm import Session
from backend.config import Settings
from backend.storage import engine_for,Owner,Score,dump
from backend.domain import now,utc,score,digest,RULE_SHA256
from backend.commercial_storage import AnalyticsSnapshot,Experiment,Cohort
from backend.calibration_storage import CalibrationForecast
from backend.research_core import add

def main():
    engine=engine_for(Settings().database_url)
    with Session(engine) as db:
        owners=db.scalars(select(Owner)).all();assert len(owners)==1 and owners[0].email=='qa-owner@example.test','Fictional isolated QA only'
        assert not db.scalar(select(CalibrationForecast)),'Refuse existing calibration data'
        snap=db.scalar(select(AnalyticsSnapshot).order_by(AnalyticsSnapshot.created_at.desc()));assert snap and snap.payload['fixture'] and snap.payload['reconciled']
        e=db.get(Experiment,snap.payload['experiment_id']);assert e.payload['fixture'];c=db.get(Cohort,snap.cohort_id);owner=owners[0]
        due=utc(datetime.fromisoformat(snap.payload['reconciliation']['cutoff_at']));assert due.second==0 and due.microsecond==0
        forecast_at=due-timedelta(days=30);cutoff=forecast_at-timedelta(minutes=1);context={'critical_missing':True};input={'offer':e.payload['offer'],'offer_id':e.offer_id,'offer_version':1,'evidence':[],'cutoff_at':cutoff.isoformat(),'rule_version':e.payload['rule_version'],'context':context}
        result=score(e.payload['offer'],[],cutoff,context);s=add(db,Score,owner,result|{'input_snapshot':input,'input_sha256':digest(input),'cutoff_at':cutoff.isoformat()},[e],offer_id=e.offer_id,created_at=cutoff,expires_at=cutoff+timedelta(days=90))
        p={'forecast_at':forecast_at.isoformat(),'score_created_at':cutoff.isoformat(),'score_input_sha256':s.payload['input_sha256'],'pcvi':s.payload['pcvi'],'eci':s.payload['eci'],'recommendation':s.payload['recommendation'],'rule_version':s.payload['rule_version'],'rule_sha256':RULE_SHA256,'cohort_id':c.id,'fixture':True,'reason':'FICTIONAL historical-clock simulation for M8 QA only; not actual forecast history','forecast_is_not_sales_probability':True}
        f=add(db,CalibrationForecast,owner,p,[s,e,c],offer_id=e.offer_id,score_id=s.id,experiment_id=e.id,created_at=forecast_at,expires_at=forecast_at+timedelta(days=90));db.commit();print(json.dumps({'forecast_id':f.id,'offer_id':f.offer_id,'snapshot_id':snap.id,'fictional_historical_clock_simulation':True}))
    engine.dispose()
if __name__=='__main__':main()
