"""Email warmup engine for safe domain reputation building."""

import json
import random
from datetime import date, datetime, timedelta, timezone


class EmailWarmup:
    """Manages email warmup schedules with progressive daily limits."""

    def __init__(self, daily_limits: dict[int, int] | None = None):
        if daily_limits is None:
            daily_limits = {1: 5, 3: 10, 7: 20, 14: 50, 30: 100}
        self.daily_limits = daily_limits

    def get_daily_limit(self, domain_age_days: int) -> int:
        """Return the daily send limit for the given domain age in days."""
        applicable = 0
        for day_threshold, limit in sorted(self.daily_limits.items()):
            if domain_age_days >= day_threshold:
                applicable = limit
        return applicable

    def get_send_schedule(self, count: int, send_date: date) -> list[dict]:
        """Distribute sends across business hours (9-18) with random jitter.

        Returns list of dicts with datetime and jitter info.
        """
        if count <= 0:
            return []

        schedule = []
        business_start = 9
        business_end = 18
        total_minutes = (business_end - business_start) * 60  # 540 minutes

        for i in range(count):
            # Evenly distribute across the window
            base_offset = int(total_minutes * (i / count))
            jitter = random.randint(-15, 15)
            offset_minutes = max(0, min(total_minutes - 1, base_offset + jitter))

            hour = business_start + offset_minutes // 60
            minute = offset_minutes % 60
            second = random.randint(0, 59)

            scheduled_dt = datetime(
                send_date.year, send_date.month, send_date.day,
                hour, minute, second, tzinfo=timezone.utc,
            )
            schedule.append({
                "index": i,
                "scheduled_at": scheduled_dt.isoformat(),
                "jitter_minutes": jitter,
            })

        return schedule

    def check_can_send(self, today_sent: int, domain_age_days: int) -> bool:
        """Check whether more emails can be sent today."""
        limit = self.get_daily_limit(domain_age_days)
        return today_sent < limit

    def warmup_progress(self, today_sent: int, domain_age_days: int) -> dict:
        """Return warmup progress details."""
        current_limit = self.get_daily_limit(domain_age_days)
        remaining = max(0, current_limit - today_sent)
        progress_pct = round((today_sent / current_limit * 100) if current_limit > 0 else 0, 1)

        # Find next milestone
        next_milestone = None
        for day_threshold in sorted(self.daily_limits.keys()):
            if day_threshold > domain_age_days:
                next_milestone = {
                    "days": day_threshold,
                    "limit": self.daily_limits[day_threshold],
                }
                break

        return {
            "current_limit": current_limit,
            "sent_today": today_sent,
            "remaining": remaining,
            "progress_pct": progress_pct,
            "next_milestone": next_milestone,
        }

    def get_recommended_next_send(self, domain_age_days: int) -> dict:
        """Get recommended send interval based on domain age."""
        limit = self.get_daily_limit(domain_age_days)
        if limit <= 0:
            return {"limit": 0, "suggested_interval_minutes": 0}

        # Distribute across business hours
        business_hours = 9  # 9 hours (9-18)
        interval = max(10, int((business_hours * 60) / limit))

        return {
            "limit": limit,
            "suggested_interval_minutes": interval,
        }
