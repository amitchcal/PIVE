from datetime import datetime
from decimal import Decimal
from typing import Literal
from pydantic import Field,model_validator
from backend.domain import Strict,utc,now
from backend.research_contracts import source_identity
Category=Literal['ad_spend','acquisition_other','sales_labour','fulfilment','delivery_labour','payment_fees','other_variable','fixed']
CATEGORIES=['ad_spend','acquisition_other','sales_labour','fulfilment','delivery_labour','payment_fees','other_variable','fixed']
Ref=str
class ExperimentInput(Strict):
    offer_id:str
    title:str=Field(min_length=5,max_length=200)
    hypothesis:str=Field(min_length=10,max_length=2000)
    success_notes:str=Field(min_length=10,max_length=2000)
    starts_at:datetime
    ends_at:datetime
    budget_minor:int=Field(default=200000,ge=0,le=100000000)
    min_visitors:int=Field(default=200,ge=200)
    min_accounts:int=Field(default=20,ge=20)
    min_discoveries:int=Field(default=10,ge=10)
    min_proposals:int=Field(default=5,ge=5)
    min_buyers:int=Field(default=5,ge=2)
    acquisition_unit:Literal['visits','leads']='visits'
    allowable_acquisition_minor:int=Field(gt=0)
    campaign_key:str=Field(min_length=3,max_length=120,pattern=r'^[A-Za-z0-9_-]+$')
    landing_page:str=Field(min_length=3,max_length=2000)
    refund_terms:str=Field(min_length=10,max_length=2000)
    refund_window_days:int=Field(default=14,ge=0,le=60)
    stop_rule:str=Field(min_length=10,max_length=2000)
    fixture:bool=False
    supersedes_id:str|None=None
    @model_validator(mode='after')
    def dates(self):
        self.starts_at=utc(self.starts_at);self.ends_at=utc(self.ends_at);source_identity(self.landing_page)
        if not self.starts_at<self.ends_at:raise ValueError('Experiment end must follow start')
        if not self.fixture and self.starts_at<now():raise ValueError('Real experiments must be preregistered before collection')
        if (self.ends_at-self.starts_at).days>90:raise ValueError('Experiment window exceeds retention')
        return self
class ActionInput(Strict):
    action:Literal['authorize','start','stop','complete']
    reason:str=Field(min_length=10,max_length=2000)
    methodology_score_ids:list[str]=Field(default_factory=list,max_length=3)
    methodology_reviewed:bool=False
    delivery_ready:bool=False
    legal_ready:bool=False
    policy_acknowledged:bool=False
    stop_reason:Literal['budget','window','legal','delivery','fraud','owner']='owner'

class FX(Strict):
    inr_per_unit:Decimal=Field(gt=0)
    source_ref:str=Field(min_length=3,max_length=2000)
    observed_at:datetime
    @model_validator(mode='after')
    def valid(self):
        source_identity(self.source_ref);self.observed_at=utc(self.observed_at)
        if self.observed_at>now():raise ValueError('Future FX observation')
        return self
class CommercialRow(Strict):
    kind:Literal['capture','refund','cost','traffic','intent']
    source_system:Literal['manual','provider_statement','ga4','google_ads','meta_ads','flexifunnels','crm']
    event_ref:str=Field(min_length=3,max_length=160,pattern=r'^[A-Za-z0-9:_-]+$')
    source_ref:str=Field(min_length=3,max_length=2000)
    occurred_at:datetime
    campaign_key:str=Field(default='',max_length=120)
    utm_source:str=Field(default='',max_length=160)
    utm_medium:str=Field(default='',max_length=160)
    utm_content:str=Field(default='',max_length=160)
    utm_term:str=Field(default='',max_length=160)
    cohort_ref:str=Field(default='',max_length=36)
    offer_ref:str=Field(default='',max_length=36)
    currency:Literal['INR','USD','EUR','GBP','JPY']='INR'
    amount_minor:int=Field(default=0,ge=0,le=10**12)
    tax_minor:int=Field(default=0,ge=0,le=10**12)
    fx:FX|None=None
    order_ref:str=Field(default='',max_length=160,pattern=r'^[A-Za-z0-9:_-]*$')
    buyer_ref:str=Field(default='',max_length=68,pattern=r'^(ref_[0-9a-f]{64})?$')
    new_buyer:bool|None=None
    payment_type:Literal['sale','reservation']='sale'
    category:Category|None=None
    expense_ref:str=Field(default='',max_length=160,pattern=r'^[A-Za-z0-9:_-]*$')
    visitor_refs:list[str]=Field(default_factory=list,max_length=10000)
    lead_refs:list[str]=Field(default_factory=list,max_length=10000)
    account_refs:list[str]=Field(default_factory=list,max_length=10000)
    discovery_refs:list[str]=Field(default_factory=list,max_length=10000)
    proposal_refs:list[str]=Field(default_factory=list,max_length=10000)
    reported_visitors:int|None=Field(default=None,ge=0)
    qualified:bool=False
    costs_basis:Literal['actual','conservative_estimate']='actual'
    notes:str=Field(min_length=5,max_length=2000)
    supersedes_id:str|None=None
    @model_validator(mode='after')
    def check(self):
        import re
        self.occurred_at=utc(self.occurred_at);source_identity(self.source_ref)
        if self.occurred_at>now():raise ValueError('Future events cannot be imported')
        if self.tax_minor>self.amount_minor:raise ValueError('Included tax cannot exceed amount')
        if self.currency!='INR' and not self.fx:raise ValueError('Foreign currency requires explicit FX source/rate/date')
        if self.currency=='INR' and self.fx:raise ValueError('INR records do not need FX conversion')
        if self.kind=='capture' and (not self.order_ref or not self.buyer_ref or self.amount_minor==0):raise ValueError('Capture needs order, pseudonymous buyer and positive amount')
        if self.kind in {'capture','refund'} and self.source_system not in {'manual','provider_statement'}:raise ValueError('Analytics, funnel and CRM events are not payment proof; import intent instead')
        if self.kind=='refund' and (not self.order_ref or self.amount_minor==0):raise ValueError('Refund needs original order and positive amount')
        if self.kind=='cost' and (self.category is None or not self.expense_ref):raise ValueError('Cost category and unique expense/allocation reference required')
        if self.kind not in {'capture','refund'} and self.tax_minor:raise ValueError('Costs must be inclusive; tax components are receipt/refund only')
        if self.kind in {'traffic','intent'} and self.amount_minor:raise ValueError('Traffic/intent cannot supply cash revenue')
        for refs in [self.visitor_refs,self.lead_refs,self.account_refs,self.discovery_refs,self.proposal_refs]:
            if len(set(refs))!=len(refs) or any(not re.fullmatch(r'ref_[0-9a-f]{64}',r) for r in refs):raise ValueError('Use distinct opaque ref_ SHA256/HMAC pseudonyms, not personal data')
        return self

class ReconcileInput(Strict):
    cutoff_at:datetime
    source_checked:bool
    costs_complete:bool
    declared_zero_categories:list[Category]=Field(default_factory=list,max_length=8)
    expected_captures_minor:int=Field(ge=0)
    expected_refunds_minor:int=Field(ge=0)
    expected_costs_minor:int=Field(ge=0)
    statement_ref:str=Field(min_length=3,max_length=2000)
    notes:str=Field(min_length=10,max_length=3000)
    independent_visitors:bool=False
    @model_validator(mode='after')
    def check(self):
        self.cutoff_at=utc(self.cutoff_at);source_identity(self.statement_ref)
        if self.cutoff_at>now():raise ValueError('Reconciliation cutoff cannot be future')
        if len(set(self.declared_zero_categories))!=len(self.declared_zero_categories):raise ValueError('Duplicate zero category')
        return self
class PromoteCommercial(Strict):
    criterion:Literal['willingness','economics','reachability']
    original_sources_checked:bool
    reason:str=Field(min_length=10,max_length=2000)
class RepeatInput(Strict):
    snapshot_ids:list[str]=Field(min_length=1,max_length=20)
    original_sources_checked:bool
    reason:str=Field(min_length=10,max_length=2000)
