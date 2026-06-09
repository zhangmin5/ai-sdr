from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func, Integer
from pydantic import BaseModel
from typing import Optional

from app.database import get_db
from app.models.lead import Lead, LeadStatus
from app.models.outreach import OutreachLog
from app.models.campaign import Campaign
from app.models.analytics import AnalyticsEvent
from app.schemas.analytics import TrendsResponse, LeaderboardEntry, LeaderboardResponse

router = APIRouter()


class EventCreate(BaseModel):
    event_type: str
    lead_id: Optional[int] = None
    campaign_id: Optional[int] = None
    event_data: Optional[dict] = None


class EventResponse(BaseModel):
    id: int
    event_type: str
    lead_id: Optional[int] = None
    campaign_id: Optional[int] = None
    event_data: Optional[dict] = None

    model_config = {"from_attributes": True}


@router.get("/dashboard")
def get_dashboard(db: Session = Depends(get_db)):
    total_leads = db.query(func.count(Lead.id)).scalar() or 0
    total_outreach = db.query(func.count(OutreachLog.id)).scalar() or 0
    total_campaigns = db.query(func.count(Campaign.id)).filter(Campaign.status == "active").scalar() or 0

    # Count leads by status
    status_counts = {}
    for status in LeadStatus:
        count = db.query(func.count(Lead.id)).filter(Lead.status == status).scalar() or 0
        status_counts[status.value] = count

    # Meetings booked
    from app.models.meeting import Meeting, MeetingStatus
    meetings_booked = db.query(func.count(Meeting.id)).filter(
        Meeting.status == MeetingStatus.scheduled
    ).scalar() or 0

    return {
        "total_leads": total_leads,
        "total_outreach": total_outreach,
        "active_campaigns": total_campaigns,
        "meetings_booked": meetings_booked,
        "leads_by_status": status_counts,
    }


@router.get("/funnel")
def get_funnel(db: Session = Depends(get_db)):
    stages = ["new", "contacted", "interested", "meeting_booked", "closed"]
    funnel = []
    for stage in stages:
        count = db.query(func.count(Lead.id)).filter(Lead.status == stage).scalar() or 0
        funnel.append({"stage": stage, "count": count})
    return funnel


@router.post("/events", response_model=EventResponse)
def create_event(data: EventCreate, db: Session = Depends(get_db)):
    event = AnalyticsEvent(
        event_type=data.event_type,
        lead_id=data.lead_id,
        campaign_id=data.campaign_id,
        event_data=data.event_data,
    )
    db.add(event)
    db.commit()
    db.refresh(event)
    return event


@router.get("/events", response_model=list[EventResponse])
def list_events(
    event_type: str = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    query = db.query(AnalyticsEvent)
    if event_type:
        query = query.filter(AnalyticsEvent.event_type == event_type)
    return query.order_by(AnalyticsEvent.id.desc()).offset(skip).limit(limit).all()


@router.get("/trends", response_model=TrendsResponse)
def get_trends(db: Session = Depends(get_db)):
    """Return daily counts for leads, outreach, and meetings over the last 30 days."""
    today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    dates = []
    leads_counts = []
    outreach_counts = []
    meeting_counts = []

    from app.models.meeting import Meeting

    for i in range(29, -1, -1):
        day_start = today - timedelta(days=i)
        day_end = day_start + timedelta(days=1)
        date_str = day_start.strftime("%Y-%m-%d")
        dates.append(date_str)

        leads_counts.append(
            db.query(func.count(Lead.id))
            .filter(Lead.created_at >= day_start, Lead.created_at < day_end)
            .scalar() or 0
        )

        outreach_counts.append(
            db.query(func.count(OutreachLog.id))
            .filter(OutreachLog.sent_at >= day_start, OutreachLog.sent_at < day_end)
            .scalar() or 0
        )

        meeting_counts.append(
            db.query(func.count(Meeting.id))
            .filter(Meeting.created_at >= day_start, Meeting.created_at < day_end)
            .scalar() or 0
        )

    return TrendsResponse(
        dates=dates,
        leads=leads_counts,
        outreach=outreach_counts,
        meetings=meeting_counts,
    )


@router.get("/leaderboard", response_model=LeaderboardResponse)
def get_leaderboard(limit: int = 10, db: Session = Depends(get_db)):
    """Top performing leads by engagement (replied=True count)."""
    reply_counts = (
        db.query(
            OutreachLog.lead_id,
            func.count(OutreachLog.id).label("total_outreach"),
            func.sum(func.cast(OutreachLog.replied, Integer)).label("reply_count"),
        )
        .group_by(OutreachLog.lead_id)
        .order_by(func.sum(func.cast(OutreachLog.replied, Integer)).desc())
        .limit(limit)
        .all()
    )

    entries = []
    for row in reply_counts:
        lead = db.query(Lead).filter(Lead.id == row.lead_id).first()
        if lead:
            entries.append(LeaderboardEntry(
                lead_id=lead.id,
                company_name=lead.company_name,
                contact_name=lead.contact_name,
                email=lead.email,
                reply_count=row.reply_count or 0,
                total_outreach=row.total_outreach or 0,
            ))

    return LeaderboardResponse(leaderboard=entries)
