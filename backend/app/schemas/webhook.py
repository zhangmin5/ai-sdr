from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class WebhookCreate(BaseModel):
    url: str
    events: list[str]
    team_id: Optional[int] = None
    is_active: bool = True
    secret: Optional[str] = None


class WebhookUpdate(BaseModel):
    url: Optional[str] = None
    events: Optional[list[str]] = None
    is_active: Optional[bool] = None
    secret: Optional[str] = None


class WebhookResponse(BaseModel):
    id: int
    team_id: Optional[int] = None
    url: str
    events: Optional[list] = None
    is_active: bool = True
    secret: Optional[str] = None
    last_triggered_at: Optional[datetime] = None
    failure_count: int = 0
    created_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class WebhookTestResponse(BaseModel):
    status: str
    message: str
