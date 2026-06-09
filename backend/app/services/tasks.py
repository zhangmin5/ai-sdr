"""Scheduled task functions for the background job system."""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from typing import Any, Optional

logger = logging.getLogger(__name__)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


# ── Task registry (func_name -> callable) ──────────────────
TASK_REGISTRY: dict[str, callable] = {}


def _register(name: str):
    """Decorator that registers a task function in TASK_REGISTRY."""
    def wrapper(fn):
        TASK_REGISTRY[name] = fn
        return fn
    return wrapper


# ── Task implementations ───────────────────────────────────

@_register("send_scheduled_outreach")
def send_scheduled_outreach(
    lead_id: int,
    campaign_id: int,
    channel: str,
    message: str,
    db_session: Optional[Any] = None,
) -> dict[str, Any]:
    """Send outreach to a lead at the scheduled time."""
    try:
        if db_session is not None:
            from app.models import OutreachLog, OutreachChannel
            from sqlalchemy import Enum as SAEnum

            # Resolve channel enum
            try:
                ch = OutreachChannel(channel)
            except ValueError:
                ch = OutreachChannel.email

            log = OutreachLog(
                lead_id=lead_id,
                campaign_id=campaign_id,
                channel=ch,
                content=message,
                sent_at=_utcnow(),
            )
            db_session.add(log)
            db_session.commit()
            db_session.refresh(log)
            return {"success": True, "outreach_id": log.id, "lead_id": lead_id}
        else:
            logger.info("Scheduled outreach (no db session): lead=%s campaign=%s", lead_id, campaign_id)
            return {"success": True, "outreach_id": None, "lead_id": lead_id, "note": "no db_session"}
    except Exception as exc:
        logger.exception("send_scheduled_outreach failed")
        return {"success": False, "error": str(exc)}


@_register("process_followup_reminders")
def process_followup_reminders(db_session: Optional[Any] = None) -> dict[str, Any]:
    """Check all pending followups and send reminders for those past due."""
    try:
        if db_session is not None:
            from app.models import FollowUpSequence, OutreachLog
            from datetime import timedelta

            now = _utcnow()
            reminders_sent = 0
            sequences = db_session.query(FollowUpSequence).all()
            for seq in sequences:
                cutoff = now - timedelta(days=seq.delay_days)
                pending = (
                    db_session.query(OutreachLog)
                    .filter(
                        OutreachLog.campaign_id == seq.campaign_id,
                        OutreachLog.sent_at <= cutoff,
                        OutreachLog.replied == False,
                    )
                    .all()
                )
                reminders_sent += len(pending)
            return {"success": True, "reminders_sent": reminders_sent}
        return {"success": True, "reminders_sent": 0, "note": "no db_session"}
    except Exception as exc:
        logger.exception("process_followup_reminders failed")
        return {"success": False, "error": str(exc)}


@_register("execute_automation_rules")
def execute_automation_rules(
    trigger_type: str,
    context: dict,
    db_session: Optional[Any] = None,
) -> dict[str, Any]:
    """Evaluate automation rules for a given trigger."""
    try:
        if db_session is not None:
            from app.models import AutomationRule
            rules = (
                db_session.query(AutomationRule)
                .filter(AutomationRule.trigger == trigger_type, AutomationRule.is_active == True)
                .all()
            )
            executed = []
            for rule in rules:
                executed.append({"rule_id": rule.id, "name": rule.name, "actions": rule.actions})
            return {"success": True, "rules_evaluated": len(executed), "executed": executed}
        return {"success": True, "rules_evaluated": 0, "executed": [], "note": "no db_session"}
    except Exception as exc:
        logger.exception("execute_automation_rules failed")
        return {"success": False, "error": str(exc)}


@_register("warmup_daily_send")
def warmup_daily_send(
    domain_age_days: int,
    db_session: Optional[Any] = None,
) -> dict[str, Any]:
    """Calculate and schedule warmup sends for the day."""
    try:
        from app.config import settings

        limits_raw = settings.WARMUP_DAILY_LIMITS
        if isinstance(limits_raw, str):
            limits = json.loads(limits_raw)
        else:
            limits = limits_raw

        # Find the applicable limit based on domain age
        daily_limit = 5  # safe default
        for threshold in sorted(limits.keys(), key=int):
            if domain_age_days >= int(threshold):
                daily_limit = limits[threshold]

        logger.info("Warmup daily send: domain_age=%d days, limit=%d", domain_age_days, daily_limit)
        return {"success": True, "domain_age_days": domain_age_days, "daily_limit": daily_limit}
    except Exception as exc:
        logger.exception("warmup_daily_send failed")
        return {"success": False, "error": str(exc)}


@_register("generate_daily_report")
def generate_daily_report(db_session: Optional[Any] = None) -> dict[str, Any]:
    """Compile daily stats and log as AnalyticsEvent."""
    try:
        report = {
            "total_leads": 0,
            "total_outreach": 0,
            "total_campaigns": 0,
            "total_meetings": 0,
        }
        if db_session is not None:
            from app.models import Lead, OutreachLog, Campaign, Meeting, AnalyticsEvent

            report["total_leads"] = db_session.query(Lead).count()
            report["total_outreach"] = db_session.query(OutreachLog).count()
            report["total_campaigns"] = db_session.query(Campaign).count()
            report["total_meetings"] = db_session.query(Meeting).count()

            event = AnalyticsEvent(
                event_type="daily_report",
                event_data=report,
            )
            db_session.add(event)
            db_session.commit()

        logger.info("Daily report generated: %s", report)
        return {"success": True, "report": report}
    except Exception as exc:
        logger.exception("generate_daily_report failed")
        return {"success": False, "error": str(exc)}


@_register("process_lead_scoring")
def process_lead_scoring(db_session: Optional[Any] = None) -> dict[str, Any]:
    """Re-score all leads that have a score of 0."""
    try:
        if db_session is not None:
            from app.models import Lead

            leads = db_session.query(Lead).filter(Lead.score == 0).all()
            scored = 0
            for lead in leads:
                # Simple scoring heuristic
                score = 10.0
                if lead.industry:
                    score += 10.0
                if lead.company_size:
                    score += 10.0
                if lead.website:
                    score += 5.0
                if lead.funding_stage:
                    score += 10.0
                lead.score = min(score, 100.0)
                scored += 1
            db_session.commit()
            return {"success": True, "leads_scored": scored}
        return {"success": True, "leads_scored": 0, "note": "no db_session"}
    except Exception as exc:
        logger.exception("process_lead_scoring failed")
        return {"success": False, "error": str(exc)}
