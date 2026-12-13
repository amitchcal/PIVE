"""M4 audit tampering, lifecycle and unknown-versus-zero checks; fictional only."""
import copy
import json
from datetime import timedelta
from decimal import Decimal
import pytest
from backend.domain import now
from backend.methodology_audit import audit_snapshot,independent_arithmetic,AuditError,AUDIT_WEIGHTS,fingerprint
from backend.tests.conftest import post,approved,evidence_payload

def snapshot(client,offer,evidence_ids=None):
    response=post(client,'/scores/recalculate',{'offer_id':offer['offer']['id'],'cutoff_at':now().isoformat(),'evidence_ids':evidence_ids or []})
    assert response.status_code==200,response.text
    return response.json()

def test_unknown_fixture_audit_is_not_real_idea_or_owner_acceptance(client,offer):
    record=snapshot(client,offer);result=audit_snapshot(record)
    assert result['pcvi']=='0' and result['coverage']==0 and result['upper_bound']=='100'
    assert len(result['gaps'])==10 and result['recommendation']=='PARK'
    assert result['owner_level_worksheet']=='NOT_SUPPLIED' and result['source_truth_review']=='OWNER_REVIEW_REQUIRED'

def test_approved_source_replay_and_independent_demand_arithmetic(client,offer):
    e=approved(client,offer);record=snapshot(client,offer,[e['id']]);result=audit_snapshot(record)
    assert result['engine_replay']==result['independent_arithmetic']=='PASS'
    assert Decimal(result['pcvi'])==8 and Decimal(result['eci'])==10 and result['coverage']==10
    assert result['fixture_excluded_from_real_M4'] is True

@pytest.mark.parametrize('tamper',['input_hash','total','weight','offer_binding','rule_hash','rule_version','cutoff'])
def test_tampered_snapshot_cannot_pass_technical_audit(client,offer,tamper):
    record=snapshot(client,offer);p=record['payload']
    if tamper=='input_hash':p['input_snapshot']['offer']['price_minor']+=1
    if tamper=='total':p['pcvi']='100'
    if tamper=='weight':p['criteria'][0]['weight']=20
    if tamper=='offer_binding':record['offer_id']='another-offer'
    if tamper=='rule_hash':p['rule_sha256']='0'*64
    if tamper=='rule_version':p['rule_version']='unapproved-new-rule'
    if tamper=='cutoff':p['cutoff_at']=(now()-timedelta(days=1)).isoformat()
    with pytest.raises(AuditError):audit_snapshot(record)

def test_expired_score_and_expired_copied_source_are_unavailable(client,offer):
    e=approved(client,offer);record=snapshot(client,offer,[e['id']])
    expired=copy.deepcopy(record);expired['expires_at']=(now()-timedelta(seconds=1)).isoformat()
    with pytest.raises(AuditError,match='retention expired'):audit_snapshot(expired)
    # Keep the copied source hash internally consistent: retention must still block reconstruction.
    record['payload']['input_snapshot']['evidence'][0]['expires_at']=(now()-timedelta(seconds=1)).isoformat()
    record['payload']['input_sha256']=fingerprint(record['payload']['input_snapshot'])
    with pytest.raises(AuditError,match='Source retention expired'):audit_snapshot(record)

def test_manual_level_disagreement_is_not_silently_accepted(client,offer):
    record=snapshot(client,offer);levels={k:None for k in AUDIT_WEIGHTS}
    assert audit_snapshot(record,owner_levels=levels)['owner_level_worksheet']=='MATCHED_NOT_IDENTITY_VERIFIED'
    with pytest.raises(AuditError,match='disagree'):audit_snapshot(record,owner_levels=levels|{'demand':0})
    with pytest.raises(AuditError,match='all ten'):audit_snapshot(record,owner_levels={'demand':None})

def test_zero_is_known_and_adds_coverage_quality_while_unknown_does_not(client,offer):
    e=post(client,'/evidence',evidence_payload(offer,value=0)).json()
    assert post(client,f'/evidence/{e["id"]}/reviews',{'action':'approve','p':1,'t':1,'a':1,'reason':'Fictional verified zero observation','verification_status':'Fictional hand check'}).status_code==200
    result=audit_snapshot(snapshot(client,offer,[e['id']]))
    assert result['pcvi']=='0' and result['coverage']==10 and result['eci']=='10' and result['upper_bound']=='90'

def test_a_fiction_related_product_name_is_not_a_fixture_marker(client,offer):
    record=snapshot(client,offer)
    # Original owner idea text about fiction is not lexical evidence of fixture status.
    p=record['payload'];p['input_snapshot']['offer']['name']='Fictional novel planning templates'
    p['input_snapshot']['offer']['original_text']='A real prospective writing product, no findings yet'
    p['input_sha256']=fingerprint(p['input_snapshot'])
    assert audit_snapshot(record)['fixture_excluded_from_real_M4'] is False

def test_independent_arithmetic_rejects_duplicate_rows_and_nonfinite_quality(client,offer):
    rows=snapshot(client,offer)['payload']['criteria']
    with pytest.raises(AuditError):independent_arithmetic(rows[:-1]+[rows[0]])
    rows[0]['earned']='NaN'
    with pytest.raises(AuditError):independent_arithmetic(rows)

def test_readonly_cli_never_grants_acceptance_or_overwrites_original(client,offer,tmp_path,monkeypatch):
    from backend.methodology_audit import main
    source=tmp_path/'export.json';out=tmp_path/'audit.json'
    source.write_text(json.dumps({'data':{'scores':[snapshot(client,offer)]}}),encoding='utf-8');original=source.read_bytes()
    monkeypatch.setattr('sys.argv',['audit','--export',str(source),'--out',str(out)])
    main();result=json.loads(out.read_text())
    assert result['M4_acceptance']=='NOT_GRANTED_BY_TOOL' and not result['errors'] and source.read_bytes()==original
    monkeypatch.setattr('sys.argv',['audit','--export',str(source),'--out',str(source)])
    with pytest.raises(AuditError):main()
    assert source.read_bytes()==original
