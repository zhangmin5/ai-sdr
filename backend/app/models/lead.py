import enum
from datetime import datetime, timezone

from sqlalchemy import (
    Integer, String, Float, Text, Boolean, DateTime, Enum, ForeignKey, JSON,
)
from sqlalchemy.orm import relationship, Mapped, mapped_column
from app.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class LeadStatus(str, enum.Enum):
    new = "new"
    contacted = "contacted"
    interested = "interested"
    meeting_booked = "meeting_booked"
    closed = "closed"
    lost = "lost"


class Lead(Base):
    __tablename__ = "leads"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    company_name: Mapped[str] = mapped_column(String(200))
    contact_name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(200), index=True)
    phone: Mapped[str | None] = mapped_column(String(50), nullable=True)
    industry: Mapped[str | None] = mapped_column(String(100), nullable=True)
    source: Mapped[str] = mapped_column(String(100), default="manual")
    score: Mapped[float] = mapped_column(Float, default=0.0)
    status: Mapped[str] = mapped_column(Enum(LeadStatus), default=LeadStatus.new)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime | None] = mapped_column(DateTime, onupdate=utcnow, nullable=True)

    # Enrichment fields
    company_size: Mapped[str | None] = mapped_column(String(100), nullable=True)
    revenue_range: Mapped[str | None] = mapped_column(String(100), nullable=True)
    tech_stack: Mapped[str | None] = mapped_column(JSON, nullable=True)
    funding_stage: Mapped[str | None] = mapped_column(String(100), nullable=True)
    website: Mapped[str | None] = mapped_column(String(500), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)

    outreach_logs = relationship("OutreachLog", back_populates="lead")
    meetings = relationship("Meeting", back_populates="lead")
