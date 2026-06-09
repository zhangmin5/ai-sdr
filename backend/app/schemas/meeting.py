from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class MeetingCreate(BaseModel):
    lead_id: int
    campaign_id: Optional[int] = None
    title: str = "Sales Meeting"
    scheduled_at: datetime
    duration_minutes: int = 30
    status: str = "scheduled"
    notes: Optional[str] = None
    location: Optional[str] = None


class MeetingUpdate(BaseModel):
    title: Optional[str] = None
    scheduled_at: Optional[datetime] = None
    duration_minutes: Optional[int] = None
    status: Optional[str] = None
    notes: Optional[str] = None
    location: Optional[str] = None


class MeetingResponse(BaseModel):
    id: int
    lead_id: int
    campaign_id: Optional[int] = None
    title: str
    scheduled_at: datetime
    duration_minutes: int
    status: str
    notes: Optional[str] = None
    location: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = {"from_attributes": True}
