from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class OutreachCreate(BaseModel):
    lead_id: int
    campaign_id: Optional[int] = None
    channel: str = "email"
    direction: str = "outbound"
    content: str
    ai_generated: bool = True


class OutreachUpdate(BaseModel):
    opened: Optional[bool] = None
    opened_at: Optional[datetime] = None
    replied: Optional[bool] = None
    replied_at: Optional[datetime] = None
    response_sentiment: Optional[str] = None
    delivered_at: Optional[datetime] = None
    sent_at: Optional[datetime] = None
    clicked: Optional[bool] = None
    clicked_at: Optional[datetime] = None
    click_count: Optional[int] = None


class OutreachResponse(BaseModel):
    id: int
    lead_id: int
    campaign_id: Optional[int] = None
    channel: str
    direction: str
    content: str
    ai_generated: bool
    sent_at: Optional[datetime] = None
    delivered_at: Optional[datetime] = None
    opened: bool
    opened_at: Optional[datetime] = None
    replied: bool
    replied_at: Optional[datetime] = None
    response_sentiment: str
    clicked: bool = False
    clicked_at: Optional[datetime] = None
    click_count: int = 0

    model_config = {"from_attributes": True}


class GenerateMessageRequest(BaseModel):
    lead_id: int
    campaign_id: Optional[int] = None
    channel: str = "email"
    tone: str = "professional"


class GenerateMessageResponse(BaseModel):
    message: str
    lead_id: int
