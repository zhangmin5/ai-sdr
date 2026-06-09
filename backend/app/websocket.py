"""WebSocket connection manager for real-time notifications."""
from fastapi import WebSocket
from typing import List
import json
import logging

logger = logging.getLogger(__name__)

# Supported message types
MESSAGE_TYPES = {
    "lead_scored",
    "outreach_sent",
    "meeting_booked",
    "followup_due",
    "campaign_started",
}


class ConnectionManager:
    """Manages active WebSocket connections and broadcasts."""

    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        """Accept and register a new WebSocket connection."""
        await websocket.accept()
        self.active_connections.append(websocket)
        logger.info(
            "WebSocket connected. Total connections: %d",
            len(self.active_connections),
        )

    def disconnect(self, websocket: WebSocket):
        """Remove a WebSocket connection."""
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
        logger.info(
            "WebSocket disconnected. Total connections: %d",
            len(self.active_connections),
        )

    async def broadcast(self, message_type: str, data: dict):
        """Broadcast a message to all active connections.

        Args:
            message_type: One of the supported MESSAGE_TYPES.
            data: Payload dict to send alongside the type.
        """
        if message_type not in MESSAGE_TYPES:
            logger.warning("Unknown message type: %s", message_type)
            return

        payload = json.dumps({"type": message_type, "data": data})
        disconnected = []
        for connection in self.active_connections:
            try:
                await connection.send_text(payload)
            except Exception:
                disconnected.append(connection)
        for conn in disconnected:
            self.disconnect(conn)

    async def send_personal(self, websocket: WebSocket, message_type: str, data: dict):
        """Send a message to a single connection."""
        payload = json.dumps({"type": message_type, "data": data})
        try:
            await websocket.send_text(payload)
        except Exception:
            self.disconnect(websocket)


# Module-level singleton so it can be imported everywhere
manager = ConnectionManager()
