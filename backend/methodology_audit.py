"""Read-only M4 retained-snapshot audit. No DB/network calls or approval authority.

Engine replay and independent arithmetic are reported separately. Neither verifies
source truth nor substitutes for owner review of the original evidence and levels.
"""
from __future__ import annotations
import argparse,hashlib,json
from datetime import datetime,timezone
from decimal import Decimal,InvalidOperation
from pathlib import Path
from backend.domain import score,RULE_VERSION,RULE_SHA256

# Explicit PRD1.1 audit weights; deliberately not imported from the scoring engine.
AUDIT_WEIGHTS=dict(demand=10,pain=10,urgency=5,existing_spend=10,market_size=5,differentiation=5,reachability=10,willingness=20,economics=15,repeatability=10)
class AuditError(ValueError):pass
def require(condition,message):
    if not condition:raise AuditError(message)
def number(value):
    try:n=Decimal(str(value))
    except (InvalidOperation,ValueError):raise AuditError('Invalid numeric value') from None
    require(n.is_finite(),'Nonfinite audit number');return n
def instant(value):
    try:t=datetime.fromisoformat(value)
    except (ValueError,TypeError):raise AuditError('Invalid timestamp') from None
    require(t.tzinfo is not None,'UTC/offset timestamps required');return t.astimezone(timezone.utc)
def fingerprint(value):return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),default=str,ensure_ascii=False).encode()).hexdigest()

def independent_arithmetic(criteria):
    require(isinstance(criteria,list) and len(criteria)==10,'Exactly ten criterion rows required')
    require({r['criterion'] for r in criteria}==set(AUDIT_WEIGHTS),'Missing, duplicate or unknown criterion')
    pcvi=Decimal(0);eci=Decimal(0);coverage=0;levels={}
    for row in criteria:
        key=row['criterion'];weight=AUDIT_WEIGHTS[key];level=row['level'];levels[key]=level
        require(row['weight']==weight,'Published weight differs from PRD')
        if level is None:
            require(all(number(row[k])==0 for k in ['earned','q','p','r','t','a']),'Unknown must have zero contribution and quality')
            require(not row['evidence_ids'],'Unknown row cannot claim selected eligible evidence')
            continue
        require(type(level) is int and 0<=level<=5,'Level must be null or integer0–5')
        require(bool(row['evidence_ids']),'Known level requires selected evidence')
        p,r,t,a=[number(row[k]) for k in ['p','r','t','a']]
        require(p in {Decimal('.5'),Decimal(1)} and t in {Decimal('.5'),Decimal(1)} and r in {Decimal('.5'),Decimal(1)} and a==1,'Known level requires eligible P/R/T/A grades')
        quality=(p+r+t+a)/4;points=Decimal(weight)*level/5
        require(number(row['q'])==quality and number(row['earned'])==points,'Published row arithmetic mismatch')
        pcvi+=points;eci+=weight*quality;coverage+=weight
    return {'pcvi':pcvi,'eci':eci,'coverage':coverage,'upper_bound':pcvi+100-coverage,'levels':levels}

def audit_snapshot(record,at=None,owner_levels=None):
    at=at or datetime.now(timezone.utc);at=at.astimezone(timezone.utc)
    require(instant(record['expires_at'])>at,'Snapshot retention expired: do not reconstruct deleted history')
    payload=record['payload'];inputs=payload['input_snapshot']
    require(payload['input_sha256']==fingerprint(inputs),'Frozen input hash mismatch')
    require(payload['rule_version']==inputs['rule_version']==RULE_VERSION,'Rule version mismatch; use the retained matching implementation')
    require(payload['rule_sha256']==RULE_SHA256,'Rule implementation fingerprint mismatch')
    require(record['offer_id']==inputs['offer_id'],'Snapshot offer binding mismatch')
    cutoff=instant(inputs['cutoff_at']);require(cutoff<=at,'Future score cutoff')
    require(instant(payload['cutoff_at'])==cutoff,'Published cutoff mismatch')
    for evidence in inputs['evidence']:
        require(instant(evidence['expires_at'])>at,'Source retention expired: audit unavailable')
        if 'offer_id' in evidence:require(evidence['offer_id']==inputs['offer_id'],'Evidence offer/version binding mismatch')
    replay=score(inputs['offer'],inputs['evidence'],cutoff,inputs['context'])
    fields=['rule_version','rule_sha256','pcvi','eci','coverage','upper_bound','criteria','recommendation','blockers','eligible_gate']
    require(all(payload[k]==replay[k] for k in fields),'Stored score differs from replay of frozen inputs')
    arithmetic=independent_arithmetic(payload['criteria'])
    require(all(number(payload[k])==number(arithmetic[k]) for k in ['pcvi','eci','coverage','upper_bound']),'Published totals disagree with independent arithmetic')
    if owner_levels is not None:
        require(set(owner_levels)==set(AUDIT_WEIGHTS),'Owner worksheet must explicitly cover all ten criteria, including unknowns')
        require(all(v is None or type(v) is int and 0<=v<=5 for v in owner_levels.values()),'Invalid owner worksheet level')
        require(owner_levels==arithmetic['levels'],'Owner-entered levels disagree; document disagreement before acceptance')
    offer=inputs['offer'];fixture=offer.get('name','').startswith('FICTIONAL — ') or offer.get('original_text')=='Fictional QA seed, not a market recommendation.' or any(e['payload'].get('source_ref','').startswith('fixture:') for e in inputs['evidence'])
    expiry=min([instant(record['expires_at'])]+[instant(e['expires_at']) for e in inputs['evidence']])
    return {'score_id':record['id'],'offer_id':inputs['offer_id'],'offer_version':inputs['offer_version'],'name':offer.get('name'),'cutoff_at':cutoff.isoformat(),'expires_at':expiry.isoformat(),'rule_version':RULE_VERSION,'rule_sha256':RULE_SHA256,'engine_replay':'PASS','independent_arithmetic':'PASS','owner_level_worksheet':'MATCHED_NOT_IDENTITY_VERIFIED' if owner_levels is not None else 'NOT_SUPPLIED','source_truth_review':'OWNER_REVIEW_REQUIRED','fixture_excluded_from_real_M4':fixture,'pcvi':str(arithmetic['pcvi']),'eci':str(arithmetic['eci']),'coverage':arithmetic['coverage'],'upper_bound':str(arithmetic['upper_bound']),'recommendation':payload['recommendation'],'gaps':[{ 'criterion':r['criterion'],'reasons':r['reason_codes']} for r in payload['criteria'] if r['level'] is None],'source_refs':list(dict.fromkeys(e['payload'].get('source_ref','') for e in inputs['evidence'])),'notice':'Technical audit only. No market validation, owner signoff, prospective freeze or spend approval is inferred.'}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--export',required=True,help='Owner-exported retained PIVE JSON')
    parser.add_argument('--out',required=True,help='Private audit JSON; delete at embedded expiry')
    parser.add_argument('--score-id',action='append',default=[])
    parser.add_argument('--owner-levels',help='Optional JSON mapping score IDs to independently entered criterion levels')
    args=parser.parse_args();source=Path(args.export)
    destination=Path(args.out)
    require(not destination.exists(),'Choose a new audit output path; originals and previous audits are not overwritten')
    require(destination.resolve()!=source.resolve(),'Audit output cannot replace its source export')
    require(source.stat().st_size<=20*1024*1024,'Audit input max20 MiB')
    exported=json.loads(source.read_text(encoding='utf-8-sig'));records=exported['data']['scores']
    require(isinstance(records,list),'Score list required')
    if args.score_id:
        requested=set(args.score_id);records=[r for r in records if r['id'] in requested]
        require({r['id'] for r in records}==requested,'Selected score unavailable; do not infer missing history')
    levels=json.loads(Path(args.owner_levels).read_text(encoding='utf-8-sig')) if args.owner_levels else {}
    audited=[];errors=[]
    for record in records:
        try:audited.append(audit_snapshot(record,owner_levels=levels.get(record['id'])))
        except (AuditError,KeyError,TypeError,ValueError):errors.append({'score_id':record.get('id'),'status':'AUDIT_UNAVAILABLE_OR_MISMATCH','action':'Inspect retained source/schema and disagreement; no values reconstructed'})
    result={'technical_audits':audited,'errors':errors,'M4_acceptance':'NOT_GRANTED_BY_TOOL','real_idea_ranking':'Requires three explicit owner selections, real reviewed evidence, common cutoff, manual reproduction and owner signoff','contains_application_data':True,'retention_notice':'Delete each audit at its embedded expiry; this is not an exempt specification file.'}
    destination.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'audited':len(audited),'mismatched_or_unavailable':len(errors),'owner_acceptance_granted':False}))
    if errors:raise SystemExit(1)

if __name__=='__main__':main()
