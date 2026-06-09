"""Email deliverability helpers – spam scoring, validation, warm-up, scheduling."""

from __future__ import annotations

import math
import os
import re
from datetime import datetime, timezone
from typing import Optional

# ---------------------------------------------------------------------------
# Config
# ---------------------------------------------------------------------------

DAILY_SEND_LIMIT: int = int(os.getenv("DAILY_SEND_LIMIT", "100"))
WARMUP_ENABLED: bool = os.getenv("WARMUP_ENABLED", "false").lower() in ("true", "1", "yes")
BUSINESS_HOURS_START: int = int(os.getenv("BUSINESS_HOURS_START", "9"))
BUSINESS_HOURS_END: int = int(os.getenv("BUSINESS_HOURS_END", "18"))

# ---------------------------------------------------------------------------
# Spam keywords (Chinese + English)
# ---------------------------------------------------------------------------

_SPAM_KEYWORDS: list[str] = [
    "免费", "中奖", "优惠", "限时", "赶紧", "点击领取", "赚钱",
    "free", "winner", "click here", "act now", "limited time",
    "congratulations", "cash", "bonus", "no obligation",
    "risk-free", "100% free", "earn money", "unsubscribe",
    "!!!", "$$$", "###",
]

# Simple email regex
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class EmailDeliverability:
    """Stateless utility class for deliverability checks."""

    # ------------------------------------------------------------------
    # Spam score
    # ------------------------------------------------------------------

    def check_spam_score(self, content: str) -> dict:
        """Return a basic spam-risk assessment of *content*."""
        if not content:
            return {"score": 0, "risk": "none", "flags": []}

        flags: list[str] = []
        content_lower = content.lower()
        for kw in _SPAM_KEYWORDS:
            if kw.lower() in content_lower:
                flags.append(kw)

        # Caps-ratio check
        alpha_chars = [c for c in content if c.isalpha()]
        if alpha_chars:
            caps_ratio = sum(1 for c in alpha_chars if c.isupper()) / len(alpha_chars)
            if caps_ratio > 0.4:
                flags.append("excessive_caps")

        score = min(len(flags) * 15, 100)
        if score == 0:
            risk = "low"
        elif score <= 30:
            risk = "medium"
        else:
            risk = "high"

        return {"score": score, "risk": risk, "flags": flags}

    # ------------------------------------------------------------------
    # Email validation
    # ------------------------------------------------------------------

    def validate_email(self, email: str) -> dict:
        """Validate format and domain of *email*."""
        if not email:
            return {"valid": False, "reason": "empty"}

        if not _EMAIL_RE.match(email):
            return {"valid": False, "reason": "invalid_format"}

        domain = email.split("@")[1].lower()
        # A few obviously bad domains
        _bad_domains = {"example.com", "test.com", "localhost"}
        if domain in _bad_domains:
            return {"valid": False, "reason": "disposable_domain"}

        # Basic domain format check
        if "." not in domain:
            return {"valid": False, "reason": "invalid_domain"}

        return {"valid": True, "reason": "ok", "domain": domain}

    # ------------------------------------------------------------------
    # Warm-up status
    # ------------------------------------------------------------------

    # In-memory daily counter (resets on process restart)
    _sent_today: int = 0
    _sent_date: Optional[str] = None

    def warmup_status(self) -> dict:
        """Return current sending / warm-up status."""
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        if self._sent_date != today:
            self._sent_date = today
            self._sent_today = 0

        limit = DAILY_SEND_LIMIT
        remaining = max(limit - self._sent_today, 0)
        progress_pct = round(self._sent_today / limit * 100, 1) if limit else 0

        return {
            "warmup_enabled": WARMUP_ENABLED,
            "daily_limit": limit,
            "sent_today": self._sent_today,
            "remaining": remaining,
            "progress_pct": progress_pct,
        }

    # ------------------------------------------------------------------
    # Sending schedule
    # ------------------------------------------------------------------

    def get_sending_schedule(self, daily_limit: int | None = None) -> list[dict]:
        """Distribute *daily_limit* sends across business hours.

        Returns a list of {hour, count} dicts.
        """
        limit = daily_limit if daily_limit is not None else DAILY_SEND_LIMIT
        hours = list(range(BUSINESS_HOURS_START, BUSINESS_HOURS_END))
        if not hours or limit <= 0:
            return []

        per_hour = limit / len(hours)
        schedule: list[dict] = []
        remainder = limit

        for i, h in enumerate(hours):
            if i == len(hours) - 1:
                cnt = remainder
            else:
                cnt = math.ceil(per_hour) if (i % 2 == 0) else math.floor(per_hour)
                cnt = min(cnt, remainder)
            remainder -= cnt
            if cnt > 0:
                schedule.append({"hour": h, "count": cnt})

        return schedule


# Singleton
email_deliverability = EmailDeliverability()
