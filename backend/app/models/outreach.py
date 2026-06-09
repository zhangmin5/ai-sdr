import enum
from datetime import datetime, timezone

from sqlalchemy import Integer, Text, Boolean, DateTime, Enum, ForeignKey
from sqlalchemy.orm import relationship, Mapped, mapped_column
from app.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class OutreachChannel(str, enum.Enum):
    email = "email"
    feishu = "feishu"
    wechat = "wechat"


class Direction(str, enum.Enum):
    outbound = "outbound"
    inbound = "inbound"


class Sentiment(str, enum.Enum):
    positive = "positive"
    negative = "negative"
    neutral = "neutral"
    none = "none"


class OutreachLog(Base):
    __tablename__ = "outreach_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    lead_id: Mapped[int] = mapped_column(Integer, ForeignKey("leads.id"))
    campaign_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("campaigns.id"), nullable=True)
    channel: Mapped[str] = mapped_column(Enum(OutreachChannel))
    direction: Mapped[str] = mapped_column(Enum(Direction), default=Direction.outbound)
    content: Mapped[str] = mapped_column(Text)
    ai_generated: Mapped[bool] = mapped_column(Boolean, default=True)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    delivered_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    opened: Mapped[bool] = mapped_column(Boolean, default=False)
    opened_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    replied: Mapped[bool] = mapped_column(Boolean, default=False)
    replied_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    response_sentiment: Mapped[str] = mapped_column(Enum(Sentiment), default=Sentiment.none)

    # Click tracking
    clicked: Mapped[bool] = mapped_column(Boolean, default=False)
    clicked_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    click_count: Mapped[int] = mapped_column(Integer, default=0)

    lead = relationship("Lead", back_populates="outreach_logs")
    campaign = relationship("Campaign", back_populates="outreach_logs")
