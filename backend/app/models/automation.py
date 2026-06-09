"""AutomationRule model – persistent automation rules engine storage."""

from __future__ import annotations

import enum
from datetime import datetime, timezone

from sqlalchemy import Integer, String, Text, Boolean, DateTime, Enum, JSON
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class TriggerType(str, enum.Enum):
    lead_created = "lead_created"
    lead_scored = "lead_scored"
    outreach_opened = "outreach_opened"
    outreach_replied = "outreach_replied"
    meeting_booked = "meeting_booked"


class AutomationRule(Base):
    __tablename__ = "automation_rules"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(200))
    trigger: Mapped[str] = mapped_column(Enum(TriggerType))
    conditions: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    # conditions schema: list of {"field": ..., "operator": ..., "value": ...}
    actions: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    # actions schema: list of {"type": ..., "params": {...}}
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    priority: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
