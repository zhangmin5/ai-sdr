"""Workflow Engine – background task scheduler for campaign execution, follow-ups, and meeting reminders."""
import asyncio
import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.models.lead import Lead, LeadStatus
from app.models.campaign import Campaign, CampaignStatus
from app.models.outreach import OutreachLog, OutreachChannel, Direction
from app.models.meeting import Meeting, MeetingStatus
from app.services.ai_engine import AIEngine
from app.websocket import manager as ws_manager

logger = logging.getLogger(__name__)

# Number of days before a contacted lead is considered overdue for follow-up
FOLLOWUP_THRESHOLD_DAYS = 3


class WorkflowEngine:
    """Automated workflow execution engine.

    All public methods are async so they can be scheduled as background tasks.
    """

    def __init__(self, ai_engine: AIEngine | None = None):
        self.ai_engine = ai_engine or AIEngine()

    # ------------------------------------------------------------------
    # Campaign execution
    # ------------------------------------------------------------------

    async def run_campaign(self, campaign_id: int, db: Session) -> dict:
        """Iterate all leads matching campaign target criteria, generate
        personalised messages, create outreach logs, and update lead status.

        Returns a summary dict with counts.
        """
        campaign = db.query(Campaign).filter(Campaign.id == campaign_id).first()
        if not campaign:
            logger.error("Campaign %d not found", campaign_id)
            return {"error": "Campaign not found", "contacted": 0}

        # Build query for matching leads
        query = db.query(Lead)
        if campaign.industry_target:
            query = query.filter(Lead.industry == campaign.industry_target)
        # Only contact leads that are still "new"
        query = query.filter(Lead.status == LeadStatus.new)
        leads = query.all()

        contacted = 0
        channel_enum = OutreachChannel.email  # default
        try:
            channel_enum = OutreachChannel(campaign.channel.value)
        except Exception:
            pass

        for lead in leads:
            # Generate personalised message (run sync in executor so we don't block)
            message = await asyncio.to_thread(
                self.ai_engine.generate_outreach_message,
                {
                    "company_name": lead.company_name,
                    "contact_name": lead.contact_name,
                    "email": lead.email,
                    "phone": lead.phone,
                    "industry": lead.industry,
                },
                campaign.tone.value,
                campaign.channel.value,
            )

            # Create outreach log
            log = OutreachLog(
                lead_id=lead.id,
                campaign_id=campaign.id,
                channel=channel_enum,
                direction=Direction.outbound,
                content=message,
                ai_generated=True,
                sent_at=datetime.now(timezone.utc),
            )
            db.add(log)

            # Update lead status
            lead.status = LeadStatus.contacted
            contacted += 1

            # Broadcast via WebSocket
            await ws_manager.broadcast("outreach_sent", {
                "lead_id": lead.id,
                "campaign_id": campaign.id,
                "message_type": "campaign_outreach",
            })

        db.commit()

        await ws_manager.broadcast("campaign_started", {
            "campaign_id": campaign.id,
            "contacted_count": contacted,
        })

        return {"campaign_id": campaign_id, "contacted": contacted}

    # ------------------------------------------------------------------
    # Follow-up processing
    # ------------------------------------------------------------------

    async def process_followups(self, db: Session) -> dict:
        """Find leads with status "contacted" that haven't been contacted in
        ``FOLLOWUP_THRESHOLD_DAYS`` days, generate a follow-up, and log it.
        """
        cutoff = datetime.now(timezone.utc) - timedelta(days=FOLLOWUP_THRESHOLD_DAYS)

        # Subquery: most recent outreach per lead
        from sqlalchemy import func as sa_func

        latest_outreach = (
            db.query(
                OutreachLog.lead_id,
                sa_func.max(OutreachLog.sent_at).label("last_sent"),
            )
            .group_by(OutreachLog.lead_id)
            .subquery()
        )

        # Leads that are "contacted" and whose last outreach was before cutoff
        leads = (
            db.query(Lead)
            .join(latest_outreach, Lead.id == latest_outreach.c.lead_id)
            .filter(Lead.status == LeadStatus.contacted)
            .filter(latest_outreach.c.last_sent < cutoff)
            .all()
        )

        followups_sent = 0
        for lead in leads:
            # Get last outreach content for context
            last_log = (
                db.query(OutreachLog)
                .filter(OutreachLog.lead_id == lead.id)
                .order_by(OutreachLog.sent_at.desc())
                .first()
            )
            previous_message = last_log.content if last_log else ""

            # Determine follow-up step
            outreach_count = (
                db.query(OutreachLog)
                .filter(OutreachLog.lead_id == lead.id)
                .count()
            )

            message = await asyncio.to_thread(
                self.ai_engine.generate_follow_up,
                {
                    "company_name": lead.company_name,
                    "contact_name": lead.contact_name,
                    "email": lead.email,
                    "phone": lead.phone,
                    "industry": lead.industry,
                },
                previous_message,
                outreach_count,
            )

            log = OutreachLog(
                lead_id=lead.id,
                channel=OutreachChannel.email,
                direction=Direction.outbound,
                content=message,
                ai_generated=True,
                sent_at=datetime.now(timezone.utc),
            )
            db.add(log)
            followups_sent += 1

            await ws_manager.broadcast("followup_due", {
                "lead_id": lead.id,
                "followup_step": outreach_count + 1,
            })

        db.commit()
        return {"followups_sent": followups_sent}

    # ------------------------------------------------------------------
    # Meeting reminders
    # ------------------------------------------------------------------

    async def process_meeting_reminders(self, db: Session) -> dict:
        """Find meetings scheduled in the next 24 hours and send reminders."""
        now = datetime.now(timezone.utc)
        deadline = now + timedelta(hours=24)

        meetings = (
            db.query(Meeting)
            .filter(Meeting.status == MeetingStatus.scheduled)
            .filter(Meeting.scheduled_at >= now)
            .filter(Meeting.scheduled_at <= deadline)
            .all()
        )

        reminders_sent = 0
        for meeting in meetings:
            lead = db.query(Lead).filter(Lead.id == meeting.lead_id).first()
            await ws_manager.broadcast("meeting_booked", {
                "meeting_id": meeting.id,
                "lead_id": meeting.lead_id,
                "scheduled_at": meeting.scheduled_at.isoformat() if meeting.scheduled_at else None,
                "lead_name": lead.contact_name if lead else "Unknown",
                "reminder": True,
            })
            reminders_sent += 1

        return {"reminders_sent": reminders_sent}
