"""Follow-up scheduling service for the AI SDR pipeline."""
from datetime import datetime, timedelta

from app.services.ai_engine import AIEngine


class FollowUpScheduler:
    """Determine when and whether to follow up with a lead."""

    DEFAULT_SEQUENCE = [
        {"step": 1, "delay_days": 1, "condition": "no_response"},
        {"step": 2, "delay_days": 3, "condition": "no_response"},
        {"step": 3, "delay_days": 7, "condition": "no_response"},
        {"step": 4, "delay_days": 14, "condition": "no_response"},
    ]

    def __init__(self, ai_engine: AIEngine = None):
        self.ai_engine = ai_engine or AIEngine()

    def get_next_followup_date(
        self, last_contact_date: datetime, step: int
    ) -> datetime:
        """Return the next follow-up date based on the sequence."""
        if step <= len(self.DEFAULT_SEQUENCE):
            delay = self.DEFAULT_SEQUENCE[step - 1]["delay_days"]
        else:
            delay = 14  # Default to 14 days for extra steps
        return last_contact_date + timedelta(days=delay)

    def should_followup(
        self, last_contact_date: datetime, step: int
    ) -> bool:
        """Return True if enough time has elapsed for the next follow-up."""
        next_date = self.get_next_followup_date(last_contact_date, step)
        return datetime.utcnow() >= next_date

    def get_pending_followups(self, outreach_logs: list[dict]) -> list[dict]:
        """Return logs that are due for a follow-up and have not been replied to."""
        pending = []
        for log in outreach_logs:
            if not log.get("replied") and log.get("sent_at"):
                sent_at = (
                    log["sent_at"]
                    if isinstance(log["sent_at"], datetime)
                    else datetime.fromisoformat(log["sent_at"])
                )
                step = log.get("followup_step", 0) + 1
                if self.should_followup(sent_at, step):
                    pending.append({**log, "next_step": step})
        return pending
