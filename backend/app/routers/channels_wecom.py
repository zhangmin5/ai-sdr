"""WeCom (企业微信) channel API endpoints."""

from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel

from app.config import settings
from app.services.channels.wecom import WeComChannel

router = APIRouter()

_wecom = WeComChannel()


class WeComSendRequest(BaseModel):
    touser: str
    msgtype: str = "text"
    content: str = ""


@router.get("/status")
def wecom_status():
    """Check WeCom connection status."""
    configured = bool(settings.WECOM_CORP_ID and settings.WECOM_CORP_SECRET)
    try:
        token = _wecom.get_access_token()
        connected = bool(token)
    except Exception:
        connected = False
    return {
        "channel": "wecom",
        "configured": configured,
        "mock": settings.WECOM_MOCK,
        "connected": connected,
        "status": "ready" if (configured or settings.WECOM_MOCK) else "unconfigured",
    }


@router.post("/send")
def wecom_send(req: WeComSendRequest):
    """Send a message via WeCom."""
    if req.msgtype == "markdown":
        return _wecom.send_markdown_message(req.touser, req.content)
    return _wecom.send_text_message(req.touser, req.content)


@router.get("/contacts")
def wecom_contacts():
    """List WeCom external contacts."""
    return {"contacts": _wecom.get_external_contacts()}
