"""PIVE 1.1 rules. Decimal thresholds; no model or wording dependent scoring."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
from typing import Any, Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator

UTC = timezone.utc
RULE_VERSION = 'pive-1.1-m1.1'
RULE_SHA256 = sha256(Path(__file__).read_bytes()).hexdigest()
WEIGHTS = dict(demand=10, pain=10, urgency=5, existing_spend=10, market_size=5,
               differentiation=5, reachability=10, willingness=20, economics=15, repeatability=10)
CRITERIA = Literal['demand','pain','urgency','existing_spend','market_size','differentiation','reachability','willingness','economics','repeatability']
TYPES = Literal['physical_d2c','digital','course','saas','b2b_service']

def now() -> datetime:
    return datetime.now(UTC)

def utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)

def canonical(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(',', ':'), default=str, ensure_ascii=False)

def digest(value: Any) -> str:
    return sha256(canonical(value).encode()).hexdigest()

class Strict(BaseModel):
    model_config = ConfigDict(extra='forbid', allow_inf_nan=False)

class Brief(Strict):
    name: str = Field(min_length=1, max_length=160)
    product_type: TYPES
    original_text: str = Field(min_length=1, max_length=5000)
    audience: str = Field(min_length=1, max_length=1000)
    problem: str = Field(min_length=1, max_length=2000)
    outcome: str = Field(min_length=1, max_length=2000)
    description: str = Field(min_length=1, max_length=5000)
    geography: str = Field(min_length=1, max_length=160)
    delivery_model: str = Field(min_length=1, max_length=1000)
    channel: str = Field(min_length=1, max_length=500)
    price_minor: int = Field(ge=0)
    currency: str = Field(default='INR', pattern=r'^[A-Z]{3}$')
    assumptions: str = Field(default='', max_length=5000)
    test_budget_minor: int = Field(default=0, ge=0)

class Measurement(Strict):
    """A reviewed aggregate, not a claim of automatically verified source truth."""
    value: Decimal = Field(ge=0)
    denominator: Decimal | None = Field(default=None, ge=0)
    sample_size: int | None = Field(default=None, ge=0)
    unit: str = Field(min_length=1, max_length=80)
    verified: bool = False
    deduplicated: bool = False
    qualified: bool = False
    neutral_comparison: bool = False
    credible_cost_model: bool = False
    matched_annual_horizon: bool = False
    acquisition_unit: Literal['visits','leads'] | None = None
    attributable_costs_complete: bool = False
    test_registered: bool = False
    qualified_visitors: int = Field(default=0, ge=0)
    target_accounts: int = Field(default=0, ge=0)
    discoveries: int = Field(default=0, ge=0)
    proposals: int = Field(default=0, ge=0)
    independent_buyers: int | None = Field(default=None, ge=0)
    buyer_refs: list[str] = Field(default_factory=list, max_length=10000)
    reconciled_through: datetime | None = None
    net_revenue: Decimal | None = Field(default=None, ge=0)
    contribution: Decimal | None = None
    costs_documented: bool = False
    cost_basis: Literal['actual','conservative_estimate'] = 'conservative_estimate'
    cohort_ids: list[str] = Field(default_factory=list, max_length=100)
    successful_cohort_ids: list[str] = Field(default_factory=list, max_length=100)
    cohort_buyer_refs: dict[str, list[str]] = Field(default_factory=dict)
    cohort_contributions: dict[str, Decimal] = Field(default_factory=dict)
    cohort_exposures: dict[str, int] = Field(default_factory=dict)
    cohort_discoveries: dict[str, int] = Field(default_factory=dict)
    cohort_proposals: dict[str, int] = Field(default_factory=dict)
    cohort_min_buyers: int | None = Field(default=None, ge=1)
    success_policy: str = Field(default='', max_length=2000)
    # Optional extra metadata never substitutes for eligibility checks.
    limitations: str = Field(default='', max_length=2000)

    @model_validator(mode='after')
    def identities(self):
        if len(set(self.buyer_refs)) != len(self.buyer_refs):
            raise ValueError('buyer_refs must contain distinct pseudonyms')
        if self.independent_buyers is not None and len(self.buyer_refs) != self.independent_buyers:
            raise ValueError('independent_buyers must equal distinct retained-net-paid buyer_refs')
        if len(set(self.cohort_ids)) != len(self.cohort_ids) or not set(self.successful_cohort_ids) <= set(self.cohort_ids):
            raise ValueError('cohort identities or success subset invalid')
        if len(set(self.successful_cohort_ids)) != len(self.successful_cohort_ids):
            raise ValueError('duplicate successful cohorts')
        return self

class EvidenceInput(Strict):
    offer_id: str
    criterion: CRITERIA
    source: str = Field(min_length=1, max_length=200)
    source_ref: str = Field(min_length=1, max_length=2000)
    observed_at: datetime
    retrieved_at: datetime
    geography: str = Field(min_length=1, max_length=160)
    audience: str = Field(min_length=1, max_length=1000)
    metric: str = Field(min_length=1, max_length=160)
    measurement: Measurement
    excerpt: str = Field(min_length=1, max_length=10000)
    extraction_method: str = Field(default='manual', max_length=80)
    limitations: str = Field(min_length=1, max_length=3000)
    duplicate_group: str = Field(default='', max_length=200)
    supersedes_id: str | None = None
    origin_expires_at: datetime | None = None
    currency: str | None = Field(default=None, pattern=r'^[A-Z]{3}$')

    @model_validator(mode='after')
    def dates(self):
        self.observed_at=utc(self.observed_at); self.retrieved_at=utc(self.retrieved_at)
        if self.observed_at > now() or self.retrieved_at > now()+timedelta(minutes=1):
            raise ValueError('future observations/retrievals are not eligible')
        if self.retrieved_at < self.observed_at:
            raise ValueError('retrieval must not precede observation')
        if self.origin_expires_at:
            self.origin_expires_at=utc(self.origin_expires_at)
        return self

UNITS = dict(demand={'monthly_searches','reachable_accounts'}, pain={'share'}, urgency={'share'},
             existing_spend={'share'}, differentiation={'share'}, market_size={'ratio'},
             reachability={'cost_ratio'}, willingness={'buyers'}, economics={'contribution_ratio'}, repeatability={'cohorts'})

def level_for(criterion: str, m: Measurement, b2b: bool, cutoff: datetime) -> tuple[int | None,list[str]]:
    v=m.value; reasons=[]
    if m.unit not in UNITS[criterion]:
        return None,['UNSUPPORTED_UNIT']
    if not m.verified:
        return None,['UNVERIFIED_MEASUREMENT']
    if criterion=='demand':
        if m.unit != ('reachable_accounts' if b2b else 'monthly_searches'):
            return None,['UNSUPPORTED_PROXY']
        if v != v.to_integral_value():
            raise ValueError('Demand counts must be integers')
        if not m.deduplicated:return None,['DEMAND_OVERLAP_UNREVIEWED']
        return sum(v>=x for x in ([0,1,10,30,100,300] if b2b else [0,1,100,500,2000,10000]))-1,[]
    if criterion in {'pain','urgency','existing_spend','differentiation'}:
        if m.denominator is None or m.denominator==0:return None,['MISSING_DENOMINATOR']
        if v>m.denominator or v!=v.to_integral_value() or m.denominator!=m.denominator.to_integral_value():
            raise ValueError('Share requires integer numerator <= denominator')
        if m.sample_size is None or m.denominator!=m.sample_size:
            raise ValueError('Share denominator must equal qualified sample_size')
        if m.sample_size<10 or not m.qualified:return None,['INSUFFICIENT_QUALIFIED_SAMPLE']
        if criterion=='differentiation' and not m.neutral_comparison:return None,['COMPARISON_NOT_NEUTRAL']
        r=v/m.denominator
        return (0 if r==0 else 1+sum(r>=Decimal(x) for x in ['.2','.4','.6','.8'])),[]
    if criterion=='market_size':
        if not m.denominator or not m.credible_cost_model or not m.matched_annual_horizon:
            return None,['MISSING_ALIGNED_BREAK_EVEN_MODEL']
        r=v/m.denominator
        return sum(r>=x for x in [1,2,5,10,20]),[]
    if criterion=='reachability':
        if not m.denominator or not m.sample_size or m.sample_size<20 or not m.qualified or not m.acquisition_unit or not m.attributable_costs_complete:
            return None,['MISSING_QUALIFIED_ACQUISITION_MODEL']
        r=v/m.denominator
        return 5-sum(r>Decimal(x) for x in ['.5','.8','1','1.5','2']),[]
    if criterion in {'willingness','economics','repeatability'}:
        if not m.test_registered:return None,['TEST_NOT_PREREGISTERED']
        if b2b:
            adequate=m.target_accounts>=20 and m.discoveries>=10 and m.proposals>=5
        else:adequate=m.qualified_visitors>=200
        if not adequate:return None,['UNDEREXPOSED_TEST']
        if m.reconciled_through is None or utc(m.reconciled_through)<utc(cutoff):
            return None,['RECONCILIATION_REQUIRED']
    if criterion=='willingness':
        if m.independent_buyers is None:return None,['MISSING_INDEPENDENT_BUYERS']
        if v!=m.independent_buyers:raise ValueError('Willingness value must equal distinct net-paid buyer count')
        return sum(v>=x for x in ([0,1,2,3,4,5] if b2b else [0,1,2,5,10,20]))-1,[]
    if criterion=='economics':
        if m.independent_buyers is None or m.independent_buyers<(2 if b2b else 5):
            return None,['INSUFFICIENT_INDEPENDENT_BUYERS']
        if not m.net_revenue or m.contribution is None or not m.costs_documented:
            return None,['UNDEFINED_OR_UNDOCUMENTED_ECONOMICS']
        r=m.contribution/m.net_revenue
        return sum(r>Decimal(x) for x in ['0','.05','.10','.20','.35']),[]
    if criterion=='repeatability':
        if not m.success_policy or not m.cohort_ids:return None,['MISSING_INDEPENDENT_COHORTS']
        for cid in m.cohort_ids:
            if cid not in m.cohort_contributions or m.cohort_exposures.get(cid,0)<(20 if b2b else 200):
                return None,['MISSING_COHORT_OUTCOMES_OR_EXPOSURE']
            if b2b and (m.cohort_discoveries.get(cid,0)<10 or m.cohort_proposals.get(cid,0)<5):
                return None,['UNDEREXPOSED_B2B_COHORT']
        seen=set()
        for cid in m.cohort_ids:
            buyers=m.cohort_buyer_refs.get(cid,[])
            if len(set(buyers))!=len(buyers) or seen.intersection(buyers):
                return None,['COHORT_BUYERS_NOT_INDEPENDENT']
            seen.update(buyers)
        minimum=max((2 if b2b else 5),m.cohort_min_buyers or 0)
        for cid in m.successful_cohort_ids:
            if len(set(m.cohort_buyer_refs.get(cid,[])))<minimum or m.cohort_contributions[cid]<=0:
                return None,['COHORT_SUCCESS_POLICY_NOT_MET']
        for cid in set(m.cohort_ids)-set(m.successful_cohort_ids):
            if len(set(m.cohort_buyer_refs.get(cid,[])))>=minimum and m.cohort_contributions[cid]>0:
                raise ValueError('A successful cohort cannot be labelled a failure')
        n=len(m.cohort_ids);s=len(m.successful_cohort_ids)
        if not s:return (0,[]) if n>=2 else (None,['INSUFFICIENT_COHORTS'])
        return (1 if n==1 else 2) if s==1 else min(5,s+1),[]
    return None,reasons

def recommendation(pcvi: Decimal, eci: Decimal, coverage: int, levels: dict, context: dict) -> tuple[str,list[str],str | None]:
    if coverage<80 or context.get('critical_missing',True):
        return 'PARK',['MISSING_CRITICAL_EVIDENCE' if context.get('critical_missing',True) else 'COVERAGE_BELOW_80'],None
    if context.get('failed_test_count',0)>=2 and context.get('no_feasible_change'):
        return 'NO_GO_ELIGIBLE',['OWNER_APPROVAL_REQUIRED'],None
    common=(levels.get('willingness',-1) or 0)>=4 and (levels.get('economics',-1) or 0)>=3 and context.get('successful_paid_cohort') and context.get('reconciled') and context.get('delivery_ready') and context.get('legal_ready')
    if common and pcvi>=85 and eci>=80 and coverage==100 and (levels.get('repeatability',0) or 0)>=3 and context.get('realized_positive_contribution'):
        return 'GO_SCALE_ELIGIBLE',['OWNER_APPROVAL_REQUIRED'],'GO_SCALE'
    if common and pcvi>=75 and eci>=70 and coverage>=90:
        return 'GO_PILOT_ELIGIBLE',['OWNER_APPROVAL_REQUIRED'],'GO_PILOT'
    return 'PIVOT',[],None

def score(offer: dict, evidence: list[dict], cutoff: datetime, context: dict) -> dict:
    cutoff=utc(cutoff)
    result=[];pcvi=Decimal(0);eci=Decimal(0);coverage=0; levels={}
    for criterion,weight in WEIGHTS.items():
        eligible=[e for e in evidence if e['payload']['criterion']==criterion]
        row=dict(criterion=criterion,weight=weight,level=None,earned='0',q='0',p='0',r='0',t='0',a='0',evidence_ids=[],reason_codes=[])
        if len(eligible)!=1:
            row['reason_codes']=['NO_APPROVED_BUNDLE' if not eligible else 'CONFLICT_REVIEW_REQUIRED'];result.append(row);continue
        e=eligible[0];p=e['payload'];review=e['review'];m=Measurement.model_validate(p['measurement'])
        observed=utc(datetime.fromisoformat(p['observed_at']));expires=utc(datetime.fromisoformat(e['expires_at']))
        reason=[];recency=Decimal(1)
        if observed>cutoff:reason.append('OBSERVATION_AFTER_CUTOFF')
        if expires<=cutoff:reason.append('RETENTION_EXPIRED')
        if p['geography']!=offer['geography'] or p['audience']!=offer['audience']:reason.append('SCOPE_MISMATCH')
        commercial=criterion in {'willingness','economics','repeatability'}
        if not commercial:
            window=180 if criterion in {'pain','urgency','existing_spend','differentiation'} else 90
            age=Decimal(str((cutoff-observed).total_seconds()))/Decimal(86400)
            if age>window:reason.append('EVIDENCE_EXPIRED')
            elif age>Decimal(window)*Decimal('.75'):recency=Decimal('.5')
        if review.get('action')!='approve':reason.append('NOT_APPROVED')
        if Decimal(str(review.get('p',0)))==0 or Decimal(str(review.get('t',0)))==0 or Decimal(str(review.get('a',0)))<1:
            reason.append('INELIGIBLE_QUALITY')
        level=None
        if not reason:level,reason=level_for(criterion,m,offer['product_type']=='b2b_service',cutoff)
        if level is not None:
            grades=[Decimal(str(review[x])) for x in ['p','t','a']]
            q=(sum(grades)+recency)/4; earned=Decimal(weight)*level/5
            pcvi+=earned;eci+=weight*q;coverage+=weight;levels[criterion]=level
            row.update(level=level,earned=str(earned),q=str(q),p=str(grades[0]),r=str(recency),t=str(grades[1]),a=str(grades[2]),evidence_ids=[e['id']])
        row['reason_codes']=reason;result.append(row)
    decision,blockers,gate=recommendation(pcvi,eci,coverage,levels,context)
    return dict(rule_version=RULE_VERSION,rule_sha256=RULE_SHA256,pcvi=str(pcvi),eci=str(eci),coverage=coverage,upper_bound=str(pcvi+100-coverage),criteria=result,recommendation=decision,blockers=blockers,eligible_gate=gate)
