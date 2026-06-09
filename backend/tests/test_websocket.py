"""Tests for WebSocket ConnectionManager."""
import pytest
import asyncio
import json

from app.websocket import ConnectionManager, MESSAGE_TYPES


class TestConnectionManager:
    """Unit tests for ConnectionManager connect/disconnect/broadcast."""

    def test_manager_starts_empty(self):
        mgr = ConnectionManager()
        assert len(mgr.active_connections) == 0

    def test_message_types_defined(self):
        assert "lead_scored" in MESSAGE_TYPES
        assert "outreach_sent" in MESSAGE_TYPES
        assert "meeting_booked" in MESSAGE_TYPES
        assert "followup_due" in MESSAGE_TYPES
        assert "campaign_started" in MESSAGE_TYPES

    @pytest.mark.asyncio
    async def test_connect_and_disconnect(self):
        """Test that connect/disconnect track connections properly."""
        mgr = ConnectionManager()

        class FakeWS:
            async def accept(self):
                pass

        ws = FakeWS()
        await mgr.connect(ws)
        assert len(mgr.active_connections) == 1
        assert ws in mgr.active_connections

        mgr.disconnect(ws)
        assert len(mgr.active_connections) == 0

    @pytest.mark.asyncio
    async def test_disconnect_nonexistent(self):
        """Disconnecting a WS that was never connected should not raise."""
        mgr = ConnectionManager()

        class FakeWS:
            pass

        ws = FakeWS()
        mgr.disconnect(ws)  # should not raise
        assert len(mgr.active_connections) == 0

    @pytest.mark.asyncio
    async def test_broadcast_sends_to_all(self):
        """Broadcast should send to every active connection."""
        mgr = ConnectionManager()
        received = []

        class FakeWS:
            async def accept(self):
                pass

            async def send_text(self, data):
                received.append(data)

        ws1 = FakeWS()
        ws2 = FakeWS()
        await mgr.connect(ws1)
        await mgr.connect(ws2)

        await mgr.broadcast("lead_scored", {"lead_id": 1, "score": 85.0})

        assert len(received) == 2
        for msg in received:
            parsed = json.loads(msg)
            assert parsed["type"] == "lead_scored"
            assert parsed["data"]["lead_id"] == 1

    @pytest.mark.asyncio
    async def test_broadcast_unknown_type_skipped(self):
        """Broadcasting an unknown message type should be a no-op."""
        mgr = ConnectionManager()

        class FakeWS:
            async def accept(self):
                pass

            async def send_text(self, data):
                raise AssertionError("Should not be called")

        ws = FakeWS()
        await mgr.connect(ws)
        await mgr.broadcast("unknown_type", {"foo": "bar"})
        # No assertion needed – just confirm no send_text call

    @pytest.mark.asyncio
    async def test_broadcast_removes_broken_connections(self):
        """If a connection raises during send, it should be removed."""
        mgr = ConnectionManager()

        class GoodWS:
            async def accept(self):
                pass

            async def send_text(self, data):
                pass

        class BadWS:
            async def accept(self):
                pass

            async def send_text(self, data):
                raise ConnectionError("broken")

        good = GoodWS()
        bad = BadWS()
        await mgr.connect(good)
        await mgr.connect(bad)

        assert len(mgr.active_connections) == 2

        await mgr.broadcast("meeting_booked", {"meeting_id": 1})
        # Bad connection should have been removed
        assert len(mgr.active_connections) == 1
        assert bad not in mgr.active_connections

    @pytest.mark.asyncio
    async def test_send_personal(self):
        """send_personal should only send to the specified websocket."""
        mgr = ConnectionManager()
        received = []

        class FakeWS:
            async def accept(self):
                pass

            async def send_text(self, data):
                received.append(data)

        ws1 = FakeWS()
        ws2 = FakeWS()
        await mgr.connect(ws1)
        await mgr.connect(ws2)

        await mgr.send_personal(ws1, "outreach_sent", {"lead_id": 5})
        assert len(received) == 1
        parsed = json.loads(received[0])
        assert parsed["type"] == "outreach_sent"
        assert parsed["data"]["lead_id"] == 5

    @pytest.mark.asyncio
    async def test_multiple_connect_same_ws(self):
        """Connecting the same WS twice should add it twice (simple list)."""
        mgr = ConnectionManager()

        class FakeWS:
            async def accept(self):
                pass

        ws = FakeWS()
        await mgr.connect(ws)
        await mgr.connect(ws)
        assert mgr.active_connections.count(ws) == 2

    @pytest.mark.asyncio
    async def test_websocket_endpoint_integration(self, client):
        """Test the /ws WebSocket endpoint is reachable."""
        with client.websocket_connect("/ws") as ws:
            ws.send_text("ping")
            # Connection established successfully – no close frame expected
