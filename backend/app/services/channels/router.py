"""Unified channel router – routes messages to the correct channel backend."""

from __future__ import annotations

import logging
import re
from typing import Any

from app.config import settings
from app.services.channels.feishu import FeishuChannel
from app.services.channels.wecom import WeComChannel

logger = logging.getLogger(__name__)

# Basic email regex (good enough for validation)
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class ChannelRouter:
    """Route messages through the appropriate channel (feishu / wecom / email).

    Email sending is delegated to the existing SMTP/email service when
    configured; otherwise it falls back to mock behaviour.
    """

    def __init__(self):
        self._feishu = FeishuChannel()
        self._wecom = WeComChannel()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def send(self, channel: str, to: str, message: str, **kwargs) -> dict[str, Any]:
        """Send *message* to *to* via the specified *channel*.

        Supported channels: ``feishu``, ``wecom``, ``email``.
        """
        channel = (channel or "").lower().strip()

        if channel == "feishu":
            return self._feishu.send_text_message(to, message)
        elif channel == "wecom":
            return self._wecom.send_text_message(to, message)
        elif channel == "email":
            return self._send_email(to, message, **kwargs)
        else:
            return {"error": f"Unknown channel: {channel}", "code": 400}

    def get_available_channels(self) -> list[dict[str, Any]]:
        """Return a list of configured channels with their status."""
        channels: list[dict[str, Any]] = []

        # Feishu
        feishu_configured = bool(settings.FEISHU_APP_ID and settings.FEISHU_APP_SECRET)
        channels.append(
            {
                "channel": "feishu",
                "configured": feishu_configured,
                "mock": settings.FEISHU_MOCK,
                "status": "ready" if (feishu_configured or settings.FEISHU_MOCK) else "unconfigured",
            }
        )

        # WeCom
        wecom_configured = bool(settings.WECOM_CORP_ID and settings.WECOM_CORP_SECRET)
        channels.append(
            {
                "channel": "wecom",
                "configured": wecom_configured,
                "mock": settings.WECOM_MOCK,
                "status": "ready" if (wecom_configured or settings.WECOM_MOCK) else "unconfigured",
            }
        )

        # Email (SMTP)
        email_configured = bool(settings.SMTP_HOST and settings.SMTP_USER)
        channels.append(
            {
                "channel": "email",
                "configured": email_configured,
                "mock": settings.SMTP_MOCK,
                "status": "ready" if (email_configured or settings.SMTP_MOCK) else "unconfigured",
            }
        )

        return channels

    def validate_recipient(self, channel: str, recipient: str) -> bool:
        """Perform basic validation on *recipient* for the given *channel*."""
        channel = (channel or "").lower().strip()
        if not recipient:
            return False

        if channel == "email":
            return bool(_EMAIL_RE.match(recipient))
        elif channel in ("feishu", "wecom"):
            # Accept any non-empty string as a valid user/chat id
            return len(recipient) > 0
        return False

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _send_email(self, to: str, message: str, **kwargs) -> dict[str, Any]:
        """Send email via SMTP (or mock)."""
        if settings.SMTP_MOCK:
            return {
                "status": "sent (mock)",
                "channel": "email",
                "to": to,
                "message": message,
            }

        # Try to import and use existing email service
        try:
            from app.services.email_engine import EmailEngine  # type: ignore[import-untyped]

            engine = EmailEngine()
            engine.send_email(to=to, subject=kwargs.get("subject", ""), body=message)
            return {"status": "sent", "channel": "email", "to": to}
        except Exception as exc:
            logger.error("Email send failed: %s", exc)
            return {"error": str(exc), "channel": "email", "status": "failed"}
