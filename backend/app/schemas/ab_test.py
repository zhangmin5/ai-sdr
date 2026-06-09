"""Schemas for A/B Testing."""
from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class ABTestVariantCreate(BaseModel):
    name: str  # A, B, C, etc.
    subject: Optional[str] = None
    body_template: str


class ABTestCreate(BaseModel):
    name: str
    campaign_id: Optional[int] = None
    variants: list[ABTestVariantCreate]


class ABTestVariantResponse(BaseModel):
    id: int
    test_id: int
    name: str
    subject: Optional[str] = None
    body_template: str
    send_count: int
    open_count: int
    reply_count: int
    meeting_count: int

    model_config = {"from_attributes": True}


class ABTestResponse(BaseModel):
    id: int
    name: str
    campaign_id: Optional[int] = None
    status: str
    winner_variant_id: Optional[int] = None
    created_at: Optional[datetime] = None
    variants: list[ABTestVariantResponse] = []

    model_config = {"from_attributes": True}


class RecordMetricRequest(BaseModel):
    variant_id: int
    metric_type: str  # open, reply, meeting


class ABTestVariantResult(BaseModel):
    variant_id: int
    variant_name: str
    send_count: int
    open_count: int
    reply_count: int
    meeting_count: int
    open_rate: float
    reply_rate: float
    meeting_rate: float


class ABTestResultsResponse(BaseModel):
    test_id: int
    test_name: str
    status: str
    variants: list[ABTestVariantResult]
    winner_variant_id: Optional[int] = None
