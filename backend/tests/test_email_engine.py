"""Tests for Email Sending Engine."""
import pytest
from unittest.mock import patch, MagicMock
from app.services.email_engine import EmailEngine


class TestEmailEngineMock:
    """Test EmailEngine in mock mode."""

    def test_send_email_mock_returns_success(self):
        engine = EmailEngine(mock=True)
        result = engine.send_email(
            to="test@example.com",
            subject="Test Subject",
            body="Hello World",
        )
        assert result["status"] == "sent"
        assert result["to"] == "test@example.com"
        assert result["subject"] == "Test Subject"
        assert "message_id" in result
        assert "timestamp" in result

    def test_send_email_mock_has_unique_message_ids(self):
        engine = EmailEngine(mock=True)
        r1 = engine.send_email("a@test.com", "S1", "B1")
        r2 = engine.send_email("b@test.com", "S2", "B2")
        assert r1["message_id"] != r2["message_id"]

    def test_send_email_from_addr_default(self):
        engine = EmailEngine(mock=True)
        result = engine.send_email("to@test.com", "Sub", "Body")
        assert "from" in result

    def test_send_email_custom_from_addr(self):
        engine = EmailEngine(mock=True)
        result = engine.send_email(
            "to@test.com", "Sub", "Body", from_addr="custom@sender.com"
        )
        assert result["from"] == "custom@sender.com"

    def test_send_email_from_name_and_email(self):
        engine = EmailEngine(
            mock=True, from_name="TestSender", from_email="sender@test.com"
        )
        result = engine.send_email("to@test.com", "Sub", "Body")
        assert "TestSender" in result["from"]
        assert "sender@test.com" in result["from"]

    def test_send_batch_returns_all_results(self):
        engine = EmailEngine(mock=True)
        emails = [
            {"to": f"test{i}@example.com", "subject": f"Sub{i}", "body": f"Body{i}"}
            for i in range(3)
        ]
        results = engine.send_batch(emails)
        assert len(results) == 3
        for r in results:
            assert r["status"] == "sent"

    def test_send_batch_rate_limiting(self):
        """Verify batch sends complete without error (mock mode has no real delay)."""
        engine = EmailEngine(mock=True)
        emails = [
            {"to": f"r{i}@test.com", "subject": f"S{i}", "body": "B"}
            for i in range(10)
        ]
        results = engine.send_batch(emails, rate_limit=5)
        assert len(results) == 10

    def test_send_batch_empty_list(self):
        engine = EmailEngine(mock=True)
        results = engine.send_batch([])
        assert results == []

    def test_send_batch_custom_from_addr(self):
        engine = EmailEngine(mock=True)
        emails = [
            {
                "to": "a@test.com",
                "subject": "S",
                "body": "B",
                "from_addr": "custom@from.com",
            }
        ]
        results = engine.send_batch(emails)
        assert results[0]["from"] == "custom@from.com"


class TestEmailEngineReal:
    """Test EmailEngine real mode (mocked SMTP)."""

    def test_send_email_smtp_success(self):
        engine = EmailEngine(
            mock=False,
            host="smtp.test.com",
            port=587,
            user="user@test.com",
            password="pass",
            from_name="Test",
            from_email="test@test.com",
        )
        with patch("smtplib.SMTP") as mock_smtp_cls:
            mock_smtp = MagicMock()
            mock_smtp_cls.return_value.__enter__ = MagicMock(return_value=mock_smtp)
            mock_smtp_cls.return_value.__exit__ = MagicMock(return_value=False)

            result = engine.send_email("to@test.com", "Subject", "Body")
            assert result["status"] == "sent"
            assert result["to"] == "to@test.com"

    def test_send_email_smtp_failure(self):
        engine = EmailEngine(
            mock=False,
            host="smtp.test.com",
            port=587,
            user="user@test.com",
            password="pass",
        )
        with patch("smtplib.SMTP") as mock_smtp_cls:
            mock_smtp_cls.return_value.__enter__ = MagicMock(
                side_effect=Exception("Connection refused")
            )
            mock_smtp_cls.return_value.__exit__ = MagicMock(return_value=False)

            result = engine.send_email("to@test.com", "Subject", "Body")
            assert result["status"] == "failed"
            assert "error" in result


class TestSendEmailEndpoint:
    """Test the /api/outreach/send-email endpoint."""

    def test_send_email_endpoint_success(self, client):
        # Create a lead
        resp = client.post("/api/leads/", json={
            "company_name": "测试公司",
            "contact_name": "测试人",
            "email": "test@example.com",
            "industry": "保险",
        })
        lead_id = resp.json()["id"]

        # Create a campaign for the email
        resp = client.post("/api/campaigns/", json={
            "name": "Test Campaign",
            "channel": "email",
            "tone": "professional",
        })
        campaign_id = resp.json()["id"]

        # Send email
        resp = client.post("/api/outreach/send-email", json={
            "lead_id": lead_id,
            "campaign_id": campaign_id,
            "subject": "Test Email Subject",
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "sent"
        assert data["lead_id"] == lead_id
        assert data["to"] == "test@example.com"
        assert data["subject"] == "Test Email Subject"
        assert "message_id" in data
        assert "content" in data

    def test_send_email_endpoint_default_subject(self, client):
        resp = client.post("/api/leads/", json={
            "company_name": "平安保险",
            "contact_name": "张伟",
            "email": "test@pingan.com",
        })
        lead_id = resp.json()["id"]

        resp = client.post("/api/outreach/send-email", json={
            "lead_id": lead_id,
        })
        assert resp.status_code == 200
        assert "平安保险" in resp.json()["subject"]

    def test_send_email_endpoint_lead_not_found(self, client):
        resp = client.post("/api/outreach/send-email", json={
            "lead_id": 99999,
        })
        assert resp.status_code == 404

    def test_send_email_creates_outreach_log(self, client):
        # Create lead
        resp = client.post("/api/leads/", json={
            "company_name": "TestCo",
            "contact_name": "Test",
            "email": "t@t.com",
        })
        lead_id = resp.json()["id"]

        # Send email
        client.post("/api/outreach/send-email", json={"lead_id": lead_id})

        # Check outreach log was created
        resp = client.get("/api/outreach/logs", params={"lead_id": lead_id})
        assert resp.status_code == 200
        logs = resp.json()
        assert len(logs) >= 1
        assert logs[0]["channel"] == "email"
        assert logs[0]["ai_generated"] is True
