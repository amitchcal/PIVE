import copy,json
from datetime import timedelta,datetime
from decimal import Decimal
import pytest
from sqlalchemy import select,update
from sqlalchemy.orm import Session
from backend.domain import now,utc,digest
from backend.storage import Owner,Offer,Score,purge_expired
from backend.calibration_storage import CalibrationForecast,CalibrationOutcome,CalibrationReport
from backend.calibration_routes import horizon,group_key
from backend.calibration_math import rank_patterns,ranks
from backend.commercial_storage import Experiment,Cohort,ExperimentEvent,AnalyticsSnapshot,CommercialRecord,CommercialImport
from backend.research_core import add
from backend.tests.conftest import post
from backend.tests.test_commercial import registration,ref

@pytest.fixture
def forecast(client,offer):
    s=post(client,'/scores/recalculate',{'offer_id':offer['offer']['id'],'cutoff_at':now().isoformat(),'evidence_ids':[]}).json();e=post(client,'/experiments',registration(offer)).json();r=post(client,'/calibration/forecasts',{'score_id':s['id'],'experiment_id':e['id'],'reason':'Fictional prospective software verification'});assert r.status_code==200,r.text
    return {'forecast':r.json(),'score':s,'experiment':e,'offer':offer}

def mature_fixture(app,fixture,days=30,contribution=23000,fixture_mode=True):
    # Explicit in-memory historical QA; no public backdate API and never real observations.
    with Session(app.state.engine) as db:
        f=db.get(CalibrationForecast,fixture['forecast']['id']);payload=copy.deepcopy(f.payload);payload['forecast_at']=(now()-timedelta(days=35)).isoformat();payload['fixture']=fixture_mode;db.execute(update(CalibrationForecast).where(CalibrationForecast.id==f.id).values(payload=payload));db.flush();db.expire_all();f=db.get(CalibrationForecast,f.id)
        owner=db.get(Owner,f.owner_id);e=db.get(Experiment,f.experiment_id);cohort=db.scalar(select(Cohort).where(Cohort.experiment_id==e.id));add(db,ExperimentEvent,owner,{'action':'complete'},[e],experiment_id=e.id)
        due=datetime.fromisoformat(horizon(f,days)['due_at']);p=copy.deepcopy(e.payload);p['fixture']=fixture_mode
        metrics={'net_revenue_minor':48000,'contribution_minor':contribution,'acquisition_minor':10000,'costs_by_category':{'ad_spend':10000},'independent_net_paid_buyers':5,'net_buyer_refs':[ref(i) for i in range(5)],'costs_documented':True,'cost_basis':'actual','sample_sufficient':True}
        s=add(db,AnalyticsSnapshot,owner,{'plan':p,'reconciliation':{'cutoff_at':due.isoformat()},'metrics':metrics,'record_ids':[],'reconciled':True,'fixture':fixture_mode,'outcome':'SUCCESS' if contribution>0 else 'FAILURE','analytics_version':e.payload['analytics_version'],'analytics_sha256':e.payload['analytics_sha256']},[cohort],cohort_id=cohort.id,offer_id=e.offer_id);db.commit();return s.id

def attach(client,f,snapshot,days=30):return post(client,'/calibration/outcomes',{'forecast_id':f['forecast']['id'],'snapshot_id':snapshot,'horizon_days':days,'original_sources_checked':True,'reason':'Fictional original statements checked at exact horizon'})
def report(client,f,**kw):return post(client,'/calibration/reports',{'offer_id':f['offer']['offer']['id'],'forecast_ids':[f['forecast']['id']],'horizon_days':30,'reason':'Fictional descriptive review of retained records'}|kw)

def test_forecast_immutable_horizon_and_no_backdating(client,forecast):
    f=forecast['forecast'];assert [h['status'] for h in f['horizons']]==['NOT_DUE','NOT_DUE','UNAVAILABLE_DUE_TO_RETENTION']
    assert f['payload']['score_input_sha256']==forecast['score']['payload']['input_sha256']
    b={'score_id':forecast['score']['id'],'experiment_id':forecast['experiment']['id'],'reason':'Fictional duplicate forecast'};assert post(client,'/calibration/forecasts',b).status_code==409
    assert post(client,'/calibration/forecasts',b|{'forecast_at':'2020-01-01T00:00:00Z'}).status_code==422

def test_no_due_outcome_is_not_zero(client,forecast):
    r=attach(client,forecast,'missing');assert r.status_code==422 and 'NOT_DUE' in r.text
    r=report(client,forecast);assert r.status_code==200;row=r.json()['payload']['rows'][0];assert row['status']=='NOT_DUE' and 'net_revenue_minor' not in row;assert r.json()['payload']['groups'][0]['analysis']['available'] is False
    assert client.get('/api/v1/scores/'+forecast['score']['id']).json()['payload']==forecast['score']['payload']

def test_mature_outcome_report_versions_export_and_fixture_exclusion(app,client,forecast):
    snapshot=mature_fixture(app,forecast);r=attach(client,forecast,snapshot);assert r.status_code==200,r.text
    assert r.json()['payload']['contribution_minor']==23000;assert attach(client,forecast,snapshot).status_code==409
    a=report(client,forecast).json();b=report(client,forecast).json();assert (a['version'],b['version'])==(1,2);assert a['payload']['fixture_rows_excluded_from_analysis']==1;assert a['payload']['groups'][0]['analysis']['n']==0
    exported=client.get('/api/v1/calibration/reports/'+a['id']).json();assert exported['current_source_checks'][0]['source_status']=='CURRENT';assert exported['expires_at']<=forecast['forecast']['expires_at'];assert 'expires_at' in exported['export_notice'] or 'expires_at' in exported
    full=client.get('/api/v1/export').json();assert full['format']=='pive-m8-export';assert full['data']['calibration_forecasts'] and full['data']['calibration_outcomes'] and full['data']['calibration_reports'];assert full['data']['calibration_reports'][0]['current_source_checks']
    assert client.get('/api/v1/scores/'+forecast['score']['id']).json()['payload']==forecast['score']['payload']

def test_exact_cutoff_and_incomplete_outcome_rejected(app,client,forecast):
    snapshot=mature_fixture(app,forecast)
    with Session(app.state.engine) as db:
        row=db.get(AnalyticsSnapshot,snapshot);p=copy.deepcopy(row.payload);p['reconciliation']['cutoff_at']=(datetime.fromisoformat(p['reconciliation']['cutoff_at'])+timedelta(seconds=1)).isoformat();db.execute(update(AnalyticsSnapshot).where(AnalyticsSnapshot.id==snapshot).values(payload=p));db.commit()
    assert attach(client,forecast,snapshot).status_code==422

@pytest.mark.parametrize('field,value',[('reconciled',False),('metrics.costs_documented',False),('metrics.sample_sufficient',False),('metrics.contribution_minor',None),('fixture',False)])
def test_invalid_sources_fail_closed(app,client,forecast,field,value):
    snapshot=mature_fixture(app,forecast)
    with Session(app.state.engine) as db:
        row=db.get(AnalyticsSnapshot,snapshot);p=copy.deepcopy(row.payload)
        if '.' in field:a,b=field.split('.');p[a][b]=value
        else:p[field]=value
        db.execute(update(AnalyticsSnapshot).where(AnalyticsSnapshot.id==snapshot).values(payload=p));db.commit()
    assert attach(client,forecast,snapshot).status_code==422

def test_late_source_marks_history_stale_and_new_report_blocked(app,client,forecast):
    snapshot=mature_fixture(app,forecast);assert attach(client,forecast,snapshot).status_code==200;r=report(client,forecast).json()
    with Session(app.state.engine) as db:
        f=db.get(CalibrationForecast,forecast['forecast']['id']);s=db.get(AnalyticsSnapshot,snapshot);owner=db.get(Owner,f.owner_id);cohort=db.get(Cohort,s.cohort_id);imp=add(db,CommercialImport,owner,{'fixture':True},[cohort],cohort_id=cohort.id)
        add(db,CommercialRecord,owner,{'occurred_at':s.payload['reconciliation']['cutoff_at']},[imp],cohort_id=cohort.id,import_id=imp.id,source_system='manual',event_ref='fixture-late');db.commit()
    assert 'HORIZON_SOURCE_CHANGED' in client.get('/api/v1/calibration/reports/'+r['id']).text;assert report(client,forecast).status_code==409

def test_future_window_data_does_not_rewrite_past_outcome(app,client,forecast):
    snapshot=mature_fixture(app,forecast);attach(client,forecast,snapshot)
    with Session(app.state.engine) as db:
        s=db.get(AnalyticsSnapshot,snapshot);owner=db.get(Owner,s.owner_id);cohort=db.get(Cohort,s.cohort_id);imp=add(db,CommercialImport,owner,{},[cohort],cohort_id=cohort.id);add(db,CommercialRecord,owner,{'occurred_at':(datetime.fromisoformat(s.payload['reconciliation']['cutoff_at'])+timedelta(days=1)).isoformat()},[imp],cohort_id=cohort.id,import_id=imp.id,source_system='manual',event_ref='fixture-future-window');db.commit()
    assert report(client,forecast).status_code==200

def test_unavailable_expired_history_and_purge(app,client,forecast):
    with Session(app.state.engine) as db:db.execute(update(CalibrationForecast).where(CalibrationForecast.id==forecast['forecast']['id']).values(expires_at=now()-timedelta(seconds=1)));db.commit()
    assert client.get('/api/v1/calibration/forecasts/'+forecast['forecast']['id']).status_code==404;assert report(client,forecast).status_code==404
    assert not client.get('/api/v1/calibration/forecasts?offer_id='+forecast['offer']['offer']['id']).json()['items']
    with Session(app.state.engine) as db:assert purge_expired(db)['calibration_forecasts']==1

def test_ownership_and_immutable_reports(app,client,forecast):
    assert client.get('/api/v1/calibration/forecasts/not-owned').status_code==404
    r=report(client,forecast).json()
    with Session(app.state.engine) as db:
        row=db.get(CalibrationReport,r['id']);row.payload={}
        with pytest.raises(ValueError):db.flush()
    with Session(app.state.engine) as db:
        row=db.get(CalibrationReport,r['id']);db.delete(row)
        with pytest.raises(ValueError):db.flush()
    assert report(client,forecast,forecast_ids=[forecast['forecast']['id']]*2).status_code==422
    client.cookies.clear();assert client.get('/api/v1/calibration/reports/'+r['id']).status_code==401

@pytest.mark.parametrize('n,expected',[(0,False),(19,False),(20,True)])
def test_rank_minimum(n,expected):assert rank_patterns([{'pcvi':i,'contribution_minor':i} for i in range(n)])['available']==expected

def test_rank_known_ascending_reverse_ties_constant():
    rows=[{'pcvi':i,'contribution_minor':i*100} for i in range(20)];a=rank_patterns(rows);assert a['spearman']==1 and a['concordant_pairs']==190 and a['ordering_disagreement']==0
    b=rank_patterns([r|{'contribution_minor':-r['contribution_minor']} for r in rows]);assert b['spearman']==-1 and b['discordant_pairs']==190 and b['ordering_disagreement']==1
    tied=rank_patterns([r|{'pcvi':1 if i<10 else 2} for i,r in enumerate(rows)]);assert tied['spearman']==pytest.approx(.86710997);assert tied['tied_pairs']==90 and tied['concordant_pairs']==100
    constant=rank_patterns([r|{'pcvi':1} for r in rows]);assert constant['spearman'] is None and constant['ordering_disagreement'] is None and constant['constant_input'];assert ranks([3,1,1,2])==[4,1.5,1.5,3]

def test_real_shaped_report_threshold_overlap_and_policy_groups_in_memory(app,client,forecast):
    # Synthetic trusted-storage boundary exercise only; no real M4 acceptance or observations.
    ids=[]
    with Session(app.state.engine) as db:
        base_f=db.get(CalibrationForecast,forecast['forecast']['id']);owner=db.get(Owner,base_f.owner_id);off=db.get(Offer,base_f.offer_id);base_score=db.get(Score,base_f.score_id);base_exp=db.get(Experiment,base_f.experiment_id)
        for i in range(20):
            sp=copy.deepcopy(base_score.payload);sp['pcvi']=str(i);s=add(db,Score,owner,sp,[off],offer_id=off.id)
            ep=copy.deepcopy(base_exp.payload);ep['fixture']=False;e=add(db,Experiment,owner,ep,[off],offer_id=off.id);c=add(db,Cohort,owner,{'fixture':False},[e],offer_id=off.id,experiment_id=e.id)
            fp=copy.deepcopy(base_f.payload);fp.update(fixture=False,forecast_at=(now()-timedelta(days=35)).isoformat(),pcvi=str(i),cohort_id=c.id);f=add(db,CalibrationForecast,owner,fp,[s,e,c],offer_id=off.id,score_id=s.id,experiment_id=e.id);ids.append(f.id);due=datetime.fromisoformat(horizon(f,30)['due_at'])
            metrics={'net_revenue_minor':10000+i,'contribution_minor':i*100,'acquisition_minor':1000,'costs_by_category':{'ad_spend':1000},'net_buyer_refs':[ref(i*10+j) for j in range(5)],'cost_basis':'actual'}
            snap=add(db,AnalyticsSnapshot,owner,{'plan':ep,'reconciliation':{'cutoff_at':due.isoformat()},'metrics':metrics,'record_ids':[],'reconciled':True,'fixture':False,'outcome':'SUCCESS','analytics_version':ep['analytics_version'],'analytics_sha256':ep['analytics_sha256']},[c],cohort_id=c.id,offer_id=off.id)
            add(db,CalibrationOutcome,owner,{'horizon_days':30,'due_at':due.isoformat(),'fixture':False,'outcome':'SUCCESS','net_revenue_minor':metrics['net_revenue_minor'],'contribution_minor':metrics['contribution_minor'],'acquisition_minor':1000,'group_key':group_key(f,snap)},[f,snap],forecast_id=f.id,snapshot_id=snap.id)
        db.commit()
    r=report(client,forecast,forecast_ids=ids).json();a=r['payload']['groups'][0]['analysis'];assert a['available'] and a['n']==20 and a['spearman']==1
    with Session(app.state.engine) as db:
        outcomes=db.scalars(select(CalibrationOutcome).where(CalibrationOutcome.forecast_id.in_(ids[:2]))).all()
        for o in outcomes:
            s=db.get(AnalyticsSnapshot,o.snapshot_id);p=copy.deepcopy(s.payload);p['metrics']['net_buyer_refs']=[ref('shared-buyer')];db.execute(update(AnalyticsSnapshot).where(AnalyticsSnapshot.id==s.id).values(payload=p))
        db.commit()
    r=report(client,forecast,forecast_ids=ids).json();g=r['payload']['groups'][0];assert g['analysis']['n']==18 and not g['analysis']['available'] and len(g['overlapping_buyer_forecasts_excluded'])==2

def test_comparability_freezes_budget_and_rule_policy(app,client,forecast):
    snapshot=mature_fixture(app,forecast)
    with Session(app.state.engine) as db:
        f=db.get(CalibrationForecast,forecast['forecast']['id']);s=db.get(AnalyticsSnapshot,snapshot);original=group_key(f,s);p=copy.deepcopy(s.payload);p['plan']['budget_minor']+=1;s.payload=p;assert group_key(f,s)!=original;db.rollback()

def test_same_horizon_restatement_versions_preserve_old_report(app,client,forecast):
    first=mature_fixture(app,forecast);attach(client,forecast,first);old=report(client,forecast).json()
    with Session(app.state.engine) as db:
        s=db.get(AnalyticsSnapshot,first);owner=db.get(Owner,s.owner_id);p=copy.deepcopy(s.payload);p['metrics']['contribution_minor']=20000;new=add(db,AnalyticsSnapshot,owner,p,[s],cohort_id=s.cohort_id,offer_id=s.offer_id);db.commit();id=new.id
    assert 'HORIZON_RECONCILIATION_SUPERSEDED' in client.get('/api/v1/calibration/reports/'+old['id']).text
    r=attach(client,forecast,id);assert r.status_code==200,r.text;new=report(client,forecast).json();assert new['payload']['rows'][0]['contribution_minor']==20000;assert old['payload']['rows'][0]['contribution_minor']==23000;assert r.json()['payload']['supersedes_id']

def test_60_day_window_and_90_day_retention_are_separate(app,client,forecast):
    with Session(app.state.engine) as db:
        f=db.get(CalibrationForecast,forecast['forecast']['id']);assert horizon(f,60)['status']=='NOT_DUE';assert horizon(f,90)['status']=='UNAVAILABLE_DUE_TO_RETENTION'
        # A source expiring sooner can make even30 days unavailable, independently of evidence freshness.
        f.expires_at=now()+timedelta(days=20);assert horizon(f,30)['status']=='UNAVAILABLE_DUE_TO_RETENTION';db.rollback()

def test_mismatched_offer_and_unauthorized_real_forecast_rejected(app,client,forecast,brief):
    other=post(client,'/ideas',brief|{'name':'Another fictional offer'}).json();s=post(client,'/scores/recalculate',{'offer_id':other['offer']['id'],'cutoff_at':now().isoformat(),'evidence_ids':[]}).json()
    b={'score_id':s['id'],'experiment_id':forecast['experiment']['id'],'reason':'Fictional cross-offer mismatch test'};assert post(client,'/calibration/forecasts',b).status_code==422
    e=post(client,'/experiments',registration(forecast['offer'])).json()
    with Session(app.state.engine) as db:
        row=db.get(Experiment,e['id']);p=copy.deepcopy(row.payload);p['fixture']=False;db.execute(update(Experiment).where(Experiment.id==row.id).values(payload=p));db.commit()
    b.update(score_id=forecast['score']['id'],experiment_id=e['id']);assert post(client,'/calibration/forecasts',b).status_code==422

def test_horizon_rounds_forward_to_ui_supported_minute(app,client,forecast):
    with Session(app.state.engine) as db:
        f=db.get(CalibrationForecast,forecast['forecast']['id']);due=datetime.fromisoformat(horizon(f,30)['due_at']);minimum=datetime.fromisoformat(f.payload['forecast_at'])+timedelta(days=30);assert due.second==due.microsecond==0;assert minimum<=due<minimum+timedelta(minutes=1)

def test_report_version_does_not_preserve_expired_history(app,client,forecast):
    first=report(client,forecast).json()
    with Session(app.state.engine) as db:db.execute(update(CalibrationReport).where(CalibrationReport.id==first['id']).values(expires_at=now()-timedelta(seconds=1)));db.commit()
    second=report(client,forecast);assert second.status_code==200,second.text;assert second.json()['version']==1;assert second.json()['id']!=first['id'];assert client.get('/api/v1/calibration/reports/'+first['id']).status_code==404
