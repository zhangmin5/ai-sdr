import enum

from sqlalchemy import Integer, Text, Enum, ForeignKey
from sqlalchemy.orm import relationship, Mapped, mapped_column
from app.database import Base


class FollowUpCondition(str, enum.Enum):
    no_response = "no_response"
    opened = "opened"
    not_opened = "not_opened"
    always = "always"


class FollowUpSequence(Base):
    __tablename__ = "followup_sequences"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    campaign_id: Mapped[int] = mapped_column(Integer, ForeignKey("campaigns.id"))
    step_number: Mapped[int] = mapped_column(Integer)
    delay_days: Mapped[int] = mapped_column(Integer)
    message_template: Mapped[str] = mapped_column(Text)
    condition: Mapped[str] = mapped_column(Enum(FollowUpCondition), default=FollowUpCondition.no_response)

    campaign = relationship("Campaign", back_populates="followup_sequences")
