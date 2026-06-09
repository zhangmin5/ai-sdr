from datetime import datetime
from typing import Optional

from pydantic import BaseModel, EmailStr


class LeadCreate(BaseModel):
    company_name: str
    contact_name: str
    email: str
    phone: Optional[str] = None
    industry: Optional[str] = None
    source: str = "manual"
    score: float = 0.0
    status: str = "new"
    notes: Optional[str] = None


class LeadUpdate(BaseModel):
    company_name: Optional[str] = None
    contact_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    industry: Optional[str] = None
    source: Optional[str] = None
    score: Optional[float] = None
    status: Optional[str] = None
    notes: Optional[str] = None


class LeadResponse(BaseModel):
    id: int
    company_name: str
    contact_name: str
    email: str
    phone: Optional[str] = None
    industry: Optional[str] = None
    source: str
    score: float
    status: str
    notes: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    # Enrichment fields
    company_size: Optional[str] = None
    revenue_range: Optional[str] = None
    tech_stack: Optional[list] = None
    funding_stage: Optional[str] = None
    website: Optional[str] = None
    description: Optional[str] = None

    model_config = {"from_attributes": True}


class LeadListResponse(BaseModel):
    """Paginated lead list with metadata."""
    items: list[LeadResponse]
    total: int
    page: int
    per_page: int
    has_next: bool


class LeadImport(BaseModel):
    leads: list[LeadCreate]
