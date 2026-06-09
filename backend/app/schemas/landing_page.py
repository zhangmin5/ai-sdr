from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class LandingPageCreate(BaseModel):
    title: str
    slug: str
    headline: Optional[str] = None
    subheadline: Optional[str] = None
    cta_text: Optional[str] = None
    cta_link: Optional[str] = None
    features: Optional[list[dict]] = None
    testimonials: Optional[list[dict]] = None
    theme_color: str = "#f59e0b"
    is_published: bool = False
    created_by: Optional[int] = None


class LandingPageUpdate(BaseModel):
    title: Optional[str] = None
    slug: Optional[str] = None
    headline: Optional[str] = None
    subheadline: Optional[str] = None
    cta_text: Optional[str] = None
    cta_link: Optional[str] = None
    features: Optional[list[dict]] = None
    testimonials: Optional[list[dict]] = None
    theme_color: Optional[str] = None
    is_published: Optional[bool] = None


class LandingPageResponse(BaseModel):
    id: int
    title: str
    slug: str
    headline: Optional[str] = None
    subheadline: Optional[str] = None
    cta_text: Optional[str] = None
    cta_link: Optional[str] = None
    features: Optional[list] = None
    testimonials: Optional[list] = None
    theme_color: str = "#f59e0b"
    is_published: bool = False
    view_count: int = 0
    lead_count: int = 0
    created_by: Optional[int] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class LandingPagePublishResponse(BaseModel):
    id: int
    is_published: bool


class LandingPageStatsResponse(BaseModel):
    view_count: int
    lead_count: int


class LeadSubmission(BaseModel):
    name: str
    email: str
    phone: Optional[str] = None
    company: Optional[str] = None
