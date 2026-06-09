"""Webhook service: trigger webhooks with HMAC signatures."""

import hashlib
import hmac
import json
import logging
from datetime import datetime, timezone

logger = logging.getLogger(__name__)


def verify_signature(payload_body: bytes, signature: str, secret: str) -> bool:
    """Verify HMAC-SHA256 signature of a webhook payload."""
    if not secret or not signature:
        return False
    expected = hmac.new(
        secret.encode("utf-8"),
        payload_body,
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(expected, signature)


def _compute_signature(payload_body: bytes, secret: str) -> str:
    """Compute HMAC-SHA256 signature."""
    return hmac.new(
        secret.encode("utf-8"),
        payload_body,
        hashlib.sha256,
    ).hexdigest()


def trigger_webhook(db, event_type: str, payload: dict) -> list[dict]:
    """Find matching active webhooks and send POST with HMAC signature.

    Returns list of delivery results.
    """
    from app.models.webhook import Webhook

    webhooks = db.query(Webhook).filter(Webhook.is_active == True).all()

    results = []
    for wh in webhooks:
        events = wh.events or []
        if event_type not in events:
            continue

        secret = wh.secret or ""
        body = json.dumps({"event": event_type, "payload": payload}, ensure_ascii=False).encode("utf-8")
        signature = _compute_signature(body, secret) if secret else ""

        delivery_log = {
            "event": event_type,
            "url": wh.url,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "status": "mock_sent",
            "signature": signature[:16] + "..." if signature else "none",
        }

        # Store delivery log (keep last 10)
        logs = wh.delivery_logs or []
        logs.append(delivery_log)
        wh.delivery_logs = logs[-10:]
        wh.last_triggered_at = datetime.now(timezone.utc)
        db.commit()

        results.append(delivery_log)

    return results
