from datetime import datetime
from decimal import Decimal
import ipaddress,re
from typing import Literal,Any
from urllib.parse import urlsplit,urlunsplit,parse_qsl,urlencode
from pydantic import Field,model_validator
from backend.domain import Strict,Measurement,CRITERIA,now,utc

def source_identity(value: str) -> str:
    if value.startswith(('fixture:','record:')):return value
    p=urlsplit(value)
    if p.scheme not in {'http','https'} or not p.hostname or p.username or p.password:
        raise ValueError('Source reference must be a public http(s) URL or record: identifier')
    host=p.hostname.lower()
    if host=='localhost' or host.endswith(('.local','.internal','.localhost')):raise ValueError('Private URL references are not research sources')
    try:
        if not ipaddress.ip_address(host).is_global:raise ValueError('Private IP references are not research sources')
    except ValueError as exc:
        if 'Private IP' in str(exc):raise
    query=[(k,v) for k,v in parse_qsl(p.query,keep_blank_values=True) if not k.lower().startswith('utm_') and k.lower() not in {'gclid','fbclid'}]
    return urlunsplit(('https',host,p.path.rstrip('/') or '/',urlencode(sorted(query)) ,''))

class SourceArtifact(Strict):
    source_ref: str=Field(min_length=3,max_length=2000)
    label: str=Field(min_length=1,max_length=200)
    artifact_text: str=Field(min_length=1,max_length=20000)
    observed_at: datetime
    geography: str=Field(min_length=1,max_length=160)
    audience: str=Field(min_length=1,max_length=1000)
    metric: str=Field(min_length=1,max_length=160)
    criterion: CRITERIA
    measurement: Measurement
    limitations: str=Field(min_length=1,max_length=3000)
    origin_expires_at: datetime | None=None
    @model_validator(mode='after')
    def scope(self):
        source_identity(self.source_ref);self.observed_at=utc(self.observed_at)
        if self.observed_at>now():raise ValueError('Source observation cannot be in the future')
        if self.origin_expires_at:
            self.origin_expires_at=utc(self.origin_expires_at)
            if self.origin_expires_at<=now():raise ValueError('Original artifact retention expired')
        return self

class RunInput(Strict):
    offer_id: str
    provider: Literal['gemini','openai']='gemini'
    mode: Literal['mock','live','n8n','manual']='mock'
    purpose: Literal['research','idea_refinement']='research'
    queries: list[str]=Field(min_length=1,max_length=5)
    ceiling_inr_minor: int=Field(default=0,ge=0,le=150000)
    approved: bool
    idea_budget_override_reason: str=Field(default='',max_length=2000)
    evidence_ids: list[str]=Field(default_factory=list,max_length=10)
    document_ids: list[str]=Field(default_factory=list,max_length=10)
    source_artifacts: list[SourceArtifact]=Field(default_factory=list,max_length=10)
    mock_scenario: Literal['success','timeout','rate_limit','permanent_error','unsupported_claim','injection']='success'
    @model_validator(mode='after')
    def limits(self):
        if not self.approved:raise ValueError('Explicit owner approval is required')
        if any(not q.strip() or len(q)>500 for q in self.queries):raise ValueError('Queries must contain1–500 characters')
        if len(set(self.evidence_ids))!=len(self.evidence_ids) or len(set(self.document_ids))!=len(self.document_ids):raise ValueError('Duplicate context identifiers')
        if self.mode!='mock' and self.mock_scenario!='success':raise ValueError('Simulation scenarios are mock-only')
        if self.mode=='manual' and (not self.document_ids or self.ceiling_inr_minor!=0):raise ValueError('Manual research-export processing requires a document and zero API cost ceiling')
        return self

class AgentClaim(Strict):
    source_ref: str=Field(min_length=3,max_length=2000)
    criterion: CRITERIA
    metric: str=Field(min_length=1,max_length=160)
    measurement: Measurement
    observed_at: datetime
    geography: str=Field(min_length=1,max_length=160)
    audience: str=Field(min_length=1,max_length=1000)
    excerpt: str=Field(min_length=1,max_length=10000)
    limitations: str=Field(min_length=1,max_length=3000)
    extraction_confidence: Decimal=Field(ge=0,le=1)

class AgentSuggestion(Strict):
    suggestion_type: Literal['wording','idea_variant']
    proposed_text: str=Field(min_length=1,max_length=500)
    changes: dict[str,Any]=Field(default_factory=dict)
    assumptions: list[str]=Field(min_length=1,max_length=10)
    rationale: str=Field(min_length=1,max_length=2000)
    evidence_needed: list[str]=Field(min_length=1,max_length=10)
    supporting_evidence_ids: list[str]=Field(default_factory=list,max_length=10)

class AgentResult(Strict):
    claims: list[dict]=Field(default_factory=list,max_length=30)
    suggestions: list[dict]=Field(default_factory=list,max_length=5)
    gaps: list[str]=Field(default_factory=list,max_length=20)
    limitations: str=Field(min_length=1,max_length=3000)

class CallbackInput(Strict):
    run_id: str
    provider: Literal['gemini','openai']
    event_id: str=Field(min_length=1,max_length=128)
    status: Literal['succeeded','partial','failed']
    result: AgentResult | None=None
    error_code: Literal['TIMEOUT','RATE_LIMIT','PROVIDER_UNAVAILABLE','PERMISSION_DENIED','INVALID_OUTPUT'] | None=None
    # Live billing is reconciled separately; model output cannot write the cost ledger.

class PromoteInput(Strict):
    original_source_checked: bool
    review_notes: str=Field(min_length=5,max_length=2000)

class SuggestionDecision(Strict):
    action: Literal['accept','reject']
    reason: str=Field(min_length=3,max_length=2000)
    edited_text: str | None=Field(default=None,min_length=1,max_length=500)
    edited_changes: dict[str,Any] | None=None

class FXBasis(Strict):
    original_minor: int=Field(ge=0)
    currency: str=Field(pattern=r'^[A-Z]{3}$')
    exponent: int=Field(default=2,ge=0,le=4)
    inr_per_unit: Decimal=Field(gt=0)
    observed_at: datetime
    source_ref: str=Field(min_length=3,max_length=2000)

class CostReconciliation(Strict):
    confirmed_final: bool
    amount_inr_minor: int=Field(ge=0)
    billing_ref: str=Field(min_length=3,max_length=200)
    notes: str=Field(min_length=5,max_length=2000)
    tax_inr_minor: int=Field(default=0,ge=0)
    fx: FXBasis | None=None
    @model_validator(mode='after')
    def fx_total(self):
        if not self.confirmed_final:raise ValueError('Confirm final billing; unresolved charges must retain their reservation')
        if self.fx:
            if utc(self.fx.observed_at)>now():raise ValueError('FX observation cannot be in the future')
            total=int((Decimal(self.fx.original_minor)/(10**self.fx.exponent)*self.fx.inr_per_unit*100).to_integral_value(rounding='ROUND_CEILING'))+self.tax_inr_minor
            if total!=self.amount_inr_minor:raise ValueError('INR amount must match declared FX conversion plus separate INR tax')
        return self
