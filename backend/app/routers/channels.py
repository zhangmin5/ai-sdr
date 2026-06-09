"""Unified channel API endpoints – list channels and send via any channel."""

from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel

from app.services.channels.router import ChannelRouter

router = APIRouter()

_channel_router = ChannelRouter()


class ChannelSendRequest(BaseModel):
    channel: str  # feishu / wecom / email
    to: str
    message: str
    subject: str = ""


@router.get("")
def list_channels():
    """List all configured channels with status."""
    return {"channels": _channel_router.get_available_channels()}


@router.post("/send")
def channel_send(req: ChannelSendRequest):
    """Send a message through the specified channel."""
    result = _channel_router.send(
        channel=req.channel,
        to=req.to,
        message=req.message,
        subject=req.subject,
    )
    return result
