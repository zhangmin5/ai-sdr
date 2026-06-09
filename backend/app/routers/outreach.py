from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func, Integer
from pydantic import BaseModel
from typing import Optional

from app.database import get_db
from app.models.outreach import OutreachLog, OutreachChannel, Direction, Sentiment
from app.models.lead import Lead
from app.schemas.outreach import (
    OutreachCreate, OutreachUpdate, OutreachResponse,
    GenerateMessageRequest, GenerateMessageResponse,
)
from app.services.ai_engine import AIEngine
from app.services.email_engine import EmailEngine
from app.services.deliverability import email_deliverability

router = APIRouter()


# ---- Schemas for new workflow endpoints ----

class BatchSendItem(BaseModel):
    lead_id: int
    campaign_id: Optional[int] = None
    channel: str = "email"


class BatchSendRequest(BaseModel):
    items: list[BatchSendItem]


class BatchSendResult(BaseModel):
    lead_id: int
    campaign_id: Optional[int] = None
    channel: str
    content: str


class BatchSendResponse(BaseModel):
    sent_count: int
    results: list[BatchSendResult]


class CampaignStats(BaseModel):
    campaign_id: Optional[int] = None
    sent: int
    opened: int
    replied: int


class SequenceStep(BaseModel):
    step_number: int
    delay_days: int
    message_template: str
    condition: str = "no_response"


class CreateSequenceRequest(BaseModel):
    campaign_id: int
    steps: list[SequenceStep]


class SequenceItemResponse(BaseModel):
    id: int
    campaign_id: int
    step_number: int
    delay_days: int
    message_template: str
    condition: str

    model_config = {"from_attributes": True}


class CreateSequenceResponse(BaseModel):
    count: int
    sequences: list[SequenceItemResponse]


# ---- Existing endpoints ----

@router.post("/send", response_model=OutreachResponse)
def send_outreach(data: OutreachCreate, db: Session = Depends(get_db)):
    # Verify lead exists
    lead = db.query(Lead).filter(Lead.id == data.lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")

    log = OutreachLog(
        lead_id=data.lead_id,
        campaign_id=data.campaign_id,
        channel=OutreachChannel(data.channel),
        direction=Direction(data.direction),
        content=data.content,
        ai_generated=data.ai_generated,
        sent_at=datetime.now(timezone.utc),
    )
    db.add(log)
    db.commit()
    db.refresh(log)
    return log


@router.post("/generate-message", response_model=GenerateMessageResponse)
@router.post("/generate", response_model=GenerateMessageResponse, include_in_schema=False)
def generate_message(req: GenerateMessageRequest, db: Session = Depends(get_db)):
    lead = db.query(Lead).filter(Lead.id == req.lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")

    engine = AIEngine()
    message = engine.generate_outreach_message(
        lead_info={
            "company_name": lead.company_name,
            "contact_name": lead.contact_name,
            "email": lead.email,
            "phone": lead.phone,
            "industry": lead.industry,
        },
        tone=req.tone,
        channel=req.channel,
    )
    return GenerateMessageResponse(message=message, lead_id=req.lead_id)


@router.get("/logs", response_model=list[OutreachResponse])
def list_outreach_logs(
    lead_id: int = None,
    campaign_id: int = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    query = db.query(OutreachLog)
    if lead_id:
        query = query.filter(OutreachLog.lead_id == lead_id)
    if campaign_id:
        query = query.filter(OutreachLog.campaign_id == campaign_id)
    return query.order_by(OutreachLog.id.desc()).offset(skip).limit(limit).all()


@router.put("/{outreach_id}", response_model=OutreachResponse)
def update_outreach_log(outreach_id: int, update: OutreachUpdate, db: Session = Depends(get_db)):
    log = db.query(OutreachLog).filter(OutreachLog.id == outreach_id).first()
    if not log:
        raise HTTPException(status_code=404, detail="Outreach log not found")
    update_data = update.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        if key == "response_sentiment" and isinstance(value, str):
            value = Sentiment(value)
        setattr(log, key, value)
    db.commit()
    db.refresh(log)
    return log


# ---- New workflow endpoints ----

@router.post("/batch-send", response_model=BatchSendResponse)
def batch_send(data: BatchSendRequest, db: Session = Depends(get_db)):
    """Generate and log outreach for a batch of leads."""
    engine = AIEngine()
    results = []
    for item in data.items:
        lead = db.query(Lead).filter(Lead.id == item.lead_id).first()
        if not lead:
            raise HTTPException(
                status_code=404,
                detail=f"Lead {item.lead_id} not found",
            )

        # Generate outreach message
        message = engine.generate_outreach_message(
            lead_info={
                "company_name": lead.company_name,
                "contact_name": lead.contact_name,
                "email": lead.email,
                "phone": lead.phone,
                "industry": lead.industry,
            },
            channel=item.channel,
        )

        # Log it
        log = OutreachLog(
            lead_id=item.lead_id,
            campaign_id=item.campaign_id,
            channel=OutreachChannel(item.channel),
            direction=Direction.outbound,
            content=message,
            ai_generated=True,
            sent_at=datetime.now(timezone.utc),
        )
        db.add(log)
        results.append(BatchSendResult(
            lead_id=item.lead_id,
            campaign_id=item.campaign_id,
            channel=item.channel,
            content=message,
        ))

    db.commit()
    return BatchSendResponse(sent_count=len(results), results=results)


@router.get("/stats", response_model=list[CampaignStats])
def outreach_stats(
    campaign_id: int = None,
    db: Session = Depends(get_db),
):
    """Return sent/opened/replied counts per campaign."""
    query = db.query(
        OutreachLog.campaign_id,
        func.count(OutreachLog.id).label("sent"),
        func.sum(
            func.cast(OutreachLog.opened, Integer)
        ).label("opened"),
        func.sum(
            func.cast(OutreachLog.replied, Integer)
        ).label("replied"),
    ).group_by(OutreachLog.campaign_id)

    if campaign_id is not None:
        query = query.filter(OutreachLog.campaign_id == campaign_id)

    rows = query.all()
    return [
        CampaignStats(
            campaign_id=row.campaign_id,
            sent=row.sent or 0,
            opened=row.opened or 0,
            replied=row.replied or 0,
        )
        for row in rows
    ]


# ---- Email Sending Endpoint ----

class SendEmailRequest(BaseModel):
    lead_id: int
    campaign_id: Optional[int] = None
    subject: Optional[str] = None
    tone: str = "professional"


class SendEmailResponse(BaseModel):
    status: str
    message_id: str
    lead_id: int
    to: str
    subject: str
    content: str


@router.post("/send-email", response_model=SendEmailResponse)
def send_email_endpoint(data: SendEmailRequest, db: Session = Depends(get_db)):
    """Generate AI message -> send via email engine -> log in outreach_logs."""
    lead = db.query(Lead).filter(Lead.id == data.lead_id).first()
    if not lead:
        raise HTTPException(status_code=404, detail="Lead not found")

    # Generate AI message
    ai = AIEngine()
    message = ai.generate_outreach_message(
        lead_info={
            "company_name": lead.company_name,
            "contact_name": lead.contact_name,
            "email": lead.email,
            "phone": lead.phone,
            "industry": lead.industry,
        },
        tone=data.tone,
        channel="email",
    )

    # Determine subject
    subject = data.subject or f"关于{lead.company_name}的合作机会"

    # Send via email engine
    engine = EmailEngine()
    result = engine.send_email(
        to=lead.email,
        subject=subject,
        body=message,
    )

    # Log in outreach_logs
    log = OutreachLog(
        lead_id=data.lead_id,
        campaign_id=data.campaign_id,
        channel=OutreachChannel.email,
        direction=Direction.outbound,
        content=message,
        ai_generated=True,
        sent_at=datetime.now(timezone.utc),
    )
    db.add(log)
    db.commit()

    return SendEmailResponse(
        status=result["status"],
        message_id=result["message_id"],
        lead_id=data.lead_id,
        to=lead.email,
        subject=subject,
        content=message,
    )


# ---- Deliverability endpoints ----

@router.get("/deliverability/check")
def deliverability_check(content: str = ""):
    """Check spam score of email content."""
    return email_deliverability.check_spam_score(content)


@router.get("/deliverability/warmup-status")
def deliverability_warmup():
    """Return current warmup / daily-send status."""
    return email_deliverability.warmup_status()


# ---- Warmup endpoints ----

class WarmupScheduleRequest(BaseModel):
    count: int
    date: str  # YYYY-MM-DD format


class WarmupProgressRequest(BaseModel):
    today_sent: int = 0
    domain_age_days: int = 1


@router.post("/warmup/schedule")
def warmup_schedule(data: WarmupScheduleRequest):
    """Get send schedule for warmup."""
    import json
    from datetime import date as date_type
    from app.services.warmup import EmailWarmup
    from app.config import settings

    limits_config = json.loads(settings.WARMUP_DAILY_LIMITS)
    limits = {int(k): v for k, v in limits_config.items()}
    warmup = EmailWarmup(daily_limits=limits)

    send_date = date_type.fromisoformat(data.date)
    schedule = warmup.get_send_schedule(data.count, send_date)
    return {"schedule": schedule}


@router.get("/warmup/progress")
def warmup_progress(
    today_sent: int = 0,
    domain_age_days: int = 1,
):
    """Get warmup progress."""
    import json
    from app.services.warmup import EmailWarmup
    from app.config import settings

    limits_config = json.loads(settings.WARMUP_DAILY_LIMITS)
    limits = {int(k): v for k, v in limits_config.items()}
    warmup = EmailWarmup(daily_limits=limits)

    progress = warmup.warmup_progress(today_sent, domain_age_days)
    recommended = warmup.get_recommended_next_send(domain_age_days)
    can_send = warmup.check_can_send(today_sent, domain_age_days)

    return {
        "progress": progress,
        "recommended": recommended,
        "can_send": can_send,
    }

