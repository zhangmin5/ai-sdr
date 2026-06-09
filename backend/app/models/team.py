import enum
from datetime import datetime, timezone

from sqlalchemy import (
    Integer, String, DateTime, Enum, ForeignKey, Boolean,
)
from sqlalchemy.orm import relationship, Mapped, mapped_column
from app.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class TeamPlan(str, enum.Enum):
    free = "free"
    pro = "pro"
    enterprise = "enterprise"


class TeamMemberRole(str, enum.Enum):
    owner = "owner"
    admin = "admin"
    member = "member"


class Team(Base):
    __tablename__ = "teams"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(200))
    slug: Mapped[str] = mapped_column(String(200), unique=True, index=True)
    plan: Mapped[str] = mapped_column(Enum(TeamPlan), default=TeamPlan.free)
    max_members: Mapped[int] = mapped_column(Integer, default=5)
    max_leads: Mapped[int] = mapped_column(Integer, default=500)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    members = relationship("TeamMember", back_populates="team", cascade="all, delete-orphan")


class TeamMember(Base):
    __tablename__ = "team_members"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    team_id: Mapped[int] = mapped_column(Integer, ForeignKey("teams.id"))
    user_name: Mapped[str] = mapped_column(String(200))
    email: Mapped[str] = mapped_column(String(200))
    role: Mapped[str] = mapped_column(Enum(TeamMemberRole), default=TeamMemberRole.member)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    joined_at: Mapped[datetime] = mapped_column(DateTime, default=utcnow)

    team = relationship("Team", back_populates="members")
