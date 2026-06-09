"""Tests for unified channel router and channel API endpoints."""

import pytest
from fastapi.testclient import TestClient

from app.services.channels.router import ChannelRouter


# ---------------------------------------------------------------------------
# Unit tests for ChannelRouter
# ---------------------------------------------------------------------------

class TestChannelRouter:
    @pytest.fixture
    def router(self):
        return ChannelRouter()

    def test_send_feishu(self, router):
        result = router.send("feishu", "user_001", "Hello Feishu")
        assert result["code"] == 0 or result.get("status")

    def test_send_wecom(self, router):
        result = router.send("wecom", "user_001", "Hello WeCom")
        assert result["errcode"] == 0 or result.get("status")

    def test_send_email_mock(self, router):
        result = router.send("email", "test@example.com", "Hello Email")
        assert result.get("status") or result.get("code") is not None

    def test_send_unknown_channel(self, router):
        result = router.send("sms", "123", "Hello")
        assert "error" in result

    def test_get_available_channels(self, router):
        channels = router.get_available_channels()
        assert isinstance(channels, list)
        assert len(channels) == 3
        names = [c["channel"] for c in channels]
        assert "feishu" in names
        assert "wecom" in names
        assert "email" in names

    def test_validate_recipient_email_valid(self, router):
        assert router.validate_recipient("email", "user@example.com") is True

    def test_validate_recipient_email_invalid(self, router):
        assert router.validate_recipient("email", "not-an-email") is False

    def test_validate_recipient_feishu(self, router):
        assert router.validate_recipient("feishu", "ou_abc123") is True

    def test_validate_recipient_empty(self, router):
        assert router.validate_recipient("feishu", "") is False

    def test_validate_recipient_unknown_channel(self, router):
        assert router.validate_recipient("sms", "123") is False


# ---------------------------------------------------------------------------
# Integration tests via FastAPI test client
# ---------------------------------------------------------------------------

class TestChannelEndpoints:
    """Test the HTTP API endpoints registered in main.py."""

    @pytest.fixture
    def client(self):
        from tests.conftest import test_engine as _make_engine
        from sqlalchemy import create_engine
        from sqlalchemy.pool import StaticPool
        from sqlalchemy.orm import sessionmaker
        from app.database import Base, get_db
        from app.main import create_app

        engine = create_engine(
            "sqlite:///:memory:",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        Base.metadata.create_all(bind=engine)
        TestSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)

        def override_get_db():
            db = TestSession()
            try:
                yield db
            finally:
                db.close()

        app = create_app(test_engine=engine)
        app.dependency_overrides[get_db] = override_get_db
        with TestClient(app) as c:
            yield c
        app.dependency_overrides.clear()

    def test_list_channels(self, client):
        resp = client.get("/api/channels")
        assert resp.status_code == 200
        data = resp.json()
        assert "channels" in data
        assert len(data["channels"]) == 3

    def test_channel_send_feishu(self, client):
        resp = client.post(
            "/api/channels/send",
            json={"channel": "feishu", "to": "user_001", "message": "Hi"},
        )
        assert resp.status_code == 200

    def test_channel_send_wecom(self, client):
        resp = client.post(
            "/api/channels/send",
            json={"channel": "wecom", "to": "user_001", "message": "Hi"},
        )
        assert resp.status_code == 200

    def test_feishu_status(self, client):
        resp = client.get("/api/channels/feishu/status")
        assert resp.status_code == 200
        assert resp.json()["channel"] == "feishu"

    def test_feishu_send(self, client):
        resp = client.post(
            "/api/channels/feishu/send",
            json={"receive_id": "user_001", "msg_type": "text", "content": "Hi"},
        )
        assert resp.status_code == 200

    def test_feishu_chats(self, client):
        resp = client.get("/api/channels/feishu/chats")
        assert resp.status_code == 200
        assert "chats" in resp.json()

    def test_feishu_contacts_with_query(self, client):
        resp = client.get("/api/channels/feishu/contacts", params={"query": "张三"})
        assert resp.status_code == 200
        assert "contacts" in resp.json()

    def test_wecom_status(self, client):
        resp = client.get("/api/channels/wecom/status")
        assert resp.status_code == 200
        assert resp.json()["channel"] == "wecom"

    def test_wecom_send(self, client):
        resp = client.post(
            "/api/channels/wecom/send",
            json={"touser": "user_001", "msgtype": "text", "content": "Hi"},
        )
        assert resp.status_code == 200

    def test_wecom_contacts(self, client):
        resp = client.get("/api/channels/wecom/contacts")
        assert resp.status_code == 200
        assert "contacts" in resp.json()
