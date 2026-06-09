"""Email Sending Engine - sends emails via SMTP with mock/real modes."""
import asyncio
import logging
import uuid
from datetime import datetime, timezone
from typing import Optional

from app.config import settings

logger = logging.getLogger(__name__)


class EmailEngine:
    """Send emails via SMTP. Supports mock and real modes.

    Mock mode: logs emails and returns mock success responses.
    Real mode: sends via SMTP (smtplib/aiosmtplib).
    """

    def __init__(
        self,
        mock: Optional[bool] = None,
        host: Optional[str] = None,
        port: Optional[int] = None,
        user: Optional[str] = None,
        password: Optional[str] = None,
        from_name: Optional[str] = None,
        from_email: Optional[str] = None,
    ):
        self.mock = mock if mock is not None else settings.SMTP_MOCK
        self.host = host or settings.SMTP_HOST
        self.port = port or settings.SMTP_PORT
        self.user = user or settings.SMTP_USER
        self.password = password or settings.SMTP_PASS
        self.from_name = from_name or settings.SMTP_FROM_NAME
        self.from_email = from_email or settings.SMTP_FROM_EMAIL

    def _from_address(self, from_addr: Optional[str] = None) -> str:
        if from_addr:
            return from_addr
        if self.from_name and self.from_email:
            return f"{self.from_name} <{self.from_email}>"
        if self.from_email:
            return self.from_email
        return "SalesForge AI <noreply@salesforge.ai>"

    def send_email(
        self,
        to: str,
        subject: str,
        body: str,
        from_addr: Optional[str] = None,
    ) -> dict:
        """Send a single email.

        Returns:
            dict with status, message_id, to, subject, timestamp.
        """
        sender = self._from_address(from_addr)
        message_id = str(uuid.uuid4())

        if self.mock:
            logger.info(
                f"[MOCK EMAIL] To: {to}, Subject: {subject}, "
                f"From: {sender}, Message-ID: {message_id}"
            )
            return {
                "status": "sent",
                "message_id": message_id,
                "to": to,
                "subject": subject,
                "from": sender,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }

        # Real SMTP sending
        return self._send_smtp(to, subject, body, sender, message_id)

    def _send_smtp(
        self, to: str, subject: str, body: str, sender: str, message_id: str
    ) -> dict:
        """Send email via real SMTP (synchronous)."""
        import smtplib as _smtplib
        from email.mime.text import MIMEText

        msg = MIMEText(body, "plain", "utf-8")
        msg["Subject"] = subject
        msg["From"] = sender
        msg["To"] = to
        msg["Message-ID"] = f"<{message_id}@salesforge.ai>"

        try:
            with _smtplib.SMTP(self.host, self.port) as server:
                server.starttls()
                if self.user and self.password:
                    server.login(self.user, self.password)
                server.sendmail(sender, [to], msg.as_string())

            return {
                "status": "sent",
                "message_id": message_id,
                "to": to,
                "subject": subject,
                "from": sender,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
        except Exception as e:
            logger.error(f"SMTP error: {e}")
            return {
                "status": "failed",
                "message_id": message_id,
                "to": to,
                "subject": subject,
                "from": sender,
                "error": str(e),
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }

    async def send_email_async(
        self,
        to: str,
        subject: str,
        body: str,
        from_addr: Optional[str] = None,
    ) -> dict:
        """Send a single email asynchronously."""
        sender = self._from_address(from_addr)
        message_id = str(uuid.uuid4())

        if self.mock:
            logger.info(
                f"[MOCK EMAIL] To: {to}, Subject: {subject}, "
                f"From: {sender}, Message-ID: {message_id}"
            )
            return {
                "status": "sent",
                "message_id": message_id,
                "to": to,
                "subject": subject,
                "from": sender,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }

        try:
            import aiosmtplib
            from email.mime.text import MIMEText

            msg = MIMEText(body, "plain", "utf-8")
            msg["Subject"] = subject
            msg["From"] = sender
            msg["To"] = to

            await aiosmtplib.send(
                msg.as_string(),
                hostname=self.host,
                port=self.port,
                username=self.user or None,
                password=self.password or None,
                use_tls=True,
            )
            return {
                "status": "sent",
                "message_id": message_id,
                "to": to,
                "subject": subject,
                "from": sender,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
        except ImportError:
            # aiosmtplib not installed, fall back to sync
            return self.send_email(to, subject, body, from_addr)
        except Exception as e:
            logger.error(f"SMTP async error: {e}")
            return {
                "status": "failed",
                "message_id": message_id,
                "to": to,
                "subject": subject,
                "from": sender,
                "error": str(e),
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }

    def send_batch(self, emails: list[dict], rate_limit: int = 5) -> list[dict]:
        """Send multiple emails with rate limiting.

        Args:
            emails: List of dicts with keys: to, subject, body, from_addr (optional).
            rate_limit: Max emails per second (default 5).

        Returns:
            List of result dicts from send_email.
        """
        import time

        results = []
        interval = 1.0 / rate_limit if rate_limit > 0 else 0

        for i, email_data in enumerate(emails):
            if i > 0 and interval > 0:
                time.sleep(interval)
            result = self.send_email(
                to=email_data["to"],
                subject=email_data["subject"],
                body=email_data["body"],
                from_addr=email_data.get("from_addr"),
            )
            results.append(result)

        return results
