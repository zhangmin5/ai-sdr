"""Schemas for enhanced analytics endpoints."""
from pydantic import BaseModel
from typing import List, Optional


class TrendsResponse(BaseModel):
    """Daily counts for the last 30 days."""
    dates: List[str]
    leads: List[int]
    outreach: List[int]
    meetings: List[int]


class LeaderboardEntry(BaseModel):
    """A single lead on the engagement leaderboard."""
    lead_id: int
    company_name: str
    contact_name: str
    email: str
    reply_count: int
    total_outreach: int


class LeaderboardResponse(BaseModel):
    """Top performing leads by engagement."""
    leaderboard: List[LeaderboardEntry]
