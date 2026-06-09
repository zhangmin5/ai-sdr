from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class TeamCreate(BaseModel):
    name: str
    slug: str
    plan: str = "free"
    max_members: int = 5
    max_leads: int = 500


class TeamUpdate(BaseModel):
    name: Optional[str] = None
    slug: Optional[str] = None
    plan: Optional[str] = None
    max_members: Optional[int] = None
    max_leads: Optional[int] = None


class TeamResponse(BaseModel):
    id: int
    name: str
    slug: str
    plan: str
    max_members: int
    max_leads: int
    created_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class TeamDetailResponse(BaseModel):
    id: int
    name: str
    slug: str
    plan: str
    max_members: int
    max_leads: int
    created_at: Optional[datetime] = None
    members: list["TeamMemberResponse"] = []

    model_config = {"from_attributes": True}


class TeamMemberCreate(BaseModel):
    user_name: str
    email: str
    role: str = "member"


class TeamMemberUpdate(BaseModel):
    role: Optional[str] = None
    is_active: Optional[bool] = None


class TeamMemberResponse(BaseModel):
    id: int
    team_id: int
    user_name: str
    email: str
    role: str
    is_active: bool
    joined_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class TeamUsageResponse(BaseModel):
    member_count: int
    max_members: int
    lead_count: int
    max_leads: int
