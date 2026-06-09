import enum
from datetime import datetime, timezone

from sqlalchemy import Integer, String, Text, DateTime, Enum
from sqlalchemy.orm import relationship, Mapped, mapped_column
from app.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class CampaignStatus(str, enum.Enum):
    draft = "draft"
    active = "active"
    paused = "paused"
    completed = "completed"


class Channel(str, enum.Enum):
    email = "email"
    feishu = "feishu"
    wechat = "wechat"
    all = "all"


class Tone(str, enum.Enum):
    professional = "professional"
    casual = "casual"
    aggressive = "aggressive"


class Campaign(Base):
    __tablename__ = "campaigns"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(200))
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(Enum(CampaignStatus), default=CampaignStatus.draft)
    industry_target: Mapped[str | None] = mapped_column(String(100), nullable=True)
    channel: Mapped[str] = mapped_column(Enum(Channel), default=Channel.email)
    message_template: Mapped[str | None] = mapped_column(Text, nullable=True)
    tone: Mapped[str] = mapped_column(Enum(Tone), default=Tone.professional)
    created_by: Mapped[str] = mapped_column(String(100), default="system")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)
    updated_at: Mapped[datetime | None] = mapped_column(DateTime, onupdate=utcnow, nullable=True)

    outreach_logs = relationship("OutreachLog", back_populates="campaign")
    followup_sequences = relationship("FollowUpSequence", back_populates="campaign")
    meetings = relationship("Meeting", back_populates="campaign")
