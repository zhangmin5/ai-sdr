"""A/B Testing models for outreach messages."""
import enum
from datetime import datetime, timezone

from sqlalchemy import Integer, String, Text, DateTime, Enum, ForeignKey, JSON
from sqlalchemy.orm import relationship, Mapped, mapped_column
from app.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class ABTestStatus(str, enum.Enum):
    draft = "draft"
    running = "running"
    completed = "completed"


class ABTest(Base):
    __tablename__ = "ab_tests"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(200))
    campaign_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("campaigns.id"), nullable=True
    )
    status: Mapped[str] = mapped_column(
        Enum(ABTestStatus), default=ABTestStatus.draft
    )
    winner_variant_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    variants = relationship(
        "ABTestVariant", back_populates="test", cascade="all, delete-orphan"
    )


class ABTestVariant(Base):
    __tablename__ = "ab_test_variants"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    test_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("ab_tests.id"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(50))  # A, B, C, etc.
    subject: Mapped[str | None] = mapped_column(String(500), nullable=True)
    body_template: Mapped[str] = mapped_column(Text)
    send_count: Mapped[int] = mapped_column(Integer, default=0)
    open_count: Mapped[int] = mapped_column(Integer, default=0)
    reply_count: Mapped[int] = mapped_column(Integer, default=0)
    meeting_count: Mapped[int] = mapped_column(Integer, default=0)

    test = relationship("ABTest", back_populates="variants")
