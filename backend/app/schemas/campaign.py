from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class CampaignCreate(BaseModel):
    name: str
    description: Optional[str] = None
    status: str = "draft"
    industry_target: Optional[str] = None
    channel: str = "email"
    message_template: Optional[str] = None
    tone: str = "professional"
    created_by: str = "system"


class CampaignUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None
    industry_target: Optional[str] = None
    channel: Optional[str] = None
    message_template: Optional[str] = None
    tone: Optional[str] = None


class CampaignResponse(BaseModel):
    id: int
    name: str
    description: Optional[str] = None
    status: str
    industry_target: Optional[str] = None
    channel: str
    message_template: Optional[str] = None
    tone: str
    created_by: str
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = {"from_attributes": True}
