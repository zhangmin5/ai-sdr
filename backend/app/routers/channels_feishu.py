"""Feishu channel API endpoints."""

from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel

from app.config import settings
from app.services.channels.feishu import FeishuChannel

router = APIRouter()

# Shared instance (mock by default)
_feishu = FeishuChannel()


class FeishuSendRequest(BaseModel):
    receive_id: str
    msg_type: str = "text"
    content: str = ""


@router.get("/status")
def feishu_status():
    """Check Feishu connection status."""
    configured = bool(settings.FEISHU_APP_ID and settings.FEISHU_APP_SECRET)
    try:
        token = _feishu.get_tenant_access_token()
        connected = bool(token)
    except Exception:
        connected = False
    return {
        "channel": "feishu",
        "configured": configured,
        "mock": settings.FEISHU_MOCK,
        "connected": connected,
        "status": "ready" if (configured or settings.FEISHU_MOCK) else "unconfigured",
    }


@router.post("/send")
def feishu_send(req: FeishuSendRequest):
    """Send a message via Feishu."""
    if req.msg_type == "text":
        return _feishu.send_text_message(req.receive_id, req.content)
    return _feishu.send_message(req.receive_id, req.msg_type, req.content)


@router.get("/chats")
def feishu_chats():
    """List Feishu group chats."""
    return {"chats": _feishu.get_chat_list()}


@router.get("/contacts")
def feishu_contacts(query: str = ""):
    """Search Feishu contacts."""
    if not query:
        return {"contacts": []}
    return {"contacts": _feishu.search_contacts(query)}
