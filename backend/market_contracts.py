from datetime import datetime
from decimal import Decimal
from typing import Literal
from pydantic import Field,model_validator
from backend.domain import Strict,now,utc
from backend.research_contracts import source_identity

Provider=Literal['google_ads','youtube','google_drive','trends','manual','meta_ad_library']
Category=Literal['demand','competitor','price','alternative','reach','pain']

class PlanInput(Strict):
    offer_id:str
    hypothesis:str=Field(min_length=5,max_length=2000)
    queries:list[str]=Field(min_length=1,max_length=5)
    sources:list[Provider]=Field(min_length=1,max_length=6)
    success_signal:str=Field(min_length=5,max_length=2000)
    ceiling_inr_minor:int=Field(default=0,ge=0,le=150000)
    approved:bool
    @model_validator(mode='after')
    def check(self):
        if not self.approved:raise ValueError('Owner review and approval required')
        if self.ceiling_inr_minor!=0:raise ValueError('M3 collection is manual-only; use the M2 reservation workflow for separately approved research')
        if any(not q.strip() or len(q)>500 for q in self.queries):raise ValueError('Queries must contain1–500 characters')
        if len(set(self.sources))!=len(self.sources):raise ValueError('Duplicate sources')
        return self

class ScopeInput(Strict):
    offer_id:str
    provider:Provider
    source_ref:str=Field(min_length=3,max_length=2000)
    observed_at:datetime
    geography:str=Field(min_length=1,max_length=160)
    audience:str=Field(min_length=1,max_length=1000)
    query:str=Field(min_length=1,max_length=500)
    window_start:datetime
    window_end:datetime
    relevance_notes:str=Field(min_length=5,max_length=2000)
    limitations:str=Field(min_length=5,max_length=3000)
    rights_confirmed:bool
    drive_file_id:str=Field(default='',max_length=200)
    drive_folder_id:str=Field(default='',max_length=200)
    drive_revision:str=Field(default='',max_length=200)
    @model_validator(mode='after')
    def check(self):
        source_identity(self.source_ref)
        self.observed_at=utc(self.observed_at);self.window_start=utc(self.window_start);self.window_end=utc(self.window_end)
        if not self.rights_confirmed:raise ValueError('Confirm rights to import this source')
        if not self.window_start<=self.window_end<=self.observed_at<=now():raise ValueError('Require start <= end <= source observation <= now')
        if self.provider=='google_drive' and not all([self.drive_file_id,self.drive_folder_id,self.drive_revision]):raise ValueError('Drive file/folder/revision references required; manual declarations remain unverified')
        return self

class ManualObservation(ScopeInput):
    category:Category
    title:str=Field(min_length=2,max_length=300)
    excerpt:str=Field(min_length=5,max_length=5000)
    price_minor:int | None=Field(default=None,ge=0)
    currency:str=Field(default='INR',pattern=r'^[A-Z]{3}$')
    price_basis:str=Field(default='',max_length=300)
    @model_validator(mode='after')
    def manual_only(self):
        if self.provider not in {'manual','meta_ad_library'}:raise ValueError('Use file import for provider observations')
        if self.price_minor is not None and not self.price_basis.strip():raise ValueError('State price unit/period/tax context')
        return self

class MarketPromotion(Strict):
    original_source_checked:bool
    qualified_scope_checked:bool
    overlap_review_notes:str=Field(min_length=5,max_length=2000)
    reason:str=Field(min_length=5,max_length=2000)
    @model_validator(mode='after')
    def check(self):
        if not self.original_source_checked or not self.qualified_scope_checked:raise ValueError('Original source and qualified scope checks required')
        return self
