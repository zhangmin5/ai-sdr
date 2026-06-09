"""Tests for outreach: send, generate message, logs."""
import pytest


class TestOutreachSend:
    def test_send_outreach(self, client):
        # Create a lead first
        lead = client.post("/api/leads/", json={
            "company_name": "OutreachCorp",
            "contact_name": "Otto",
            "email": "otto@outreachcorp.com",
        }).json()

        resp = client.post("/api/outreach/send", json={
            "lead_id": lead["id"],
            "channel": "email",
            "content": "Hello Otto!",
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["lead_id"] == lead["id"]
        assert data["content"] == "Hello Otto!"
        assert data["channel"] == "email"
        assert data["direction"] == "outbound"
        assert data["ai_generated"] is True


class TestOutreachGenerate:
    def test_generate_message(self, client):
        lead = client.post("/api/leads/", json={
            "company_name": "GenCorp",
            "contact_name": "Gina",
            "email": "gina@gencorp.com",
            "industry": "Tech",
        }).json()

        resp = client.post("/api/outreach/generate", json={
            "lead_id": lead["id"],
            "channel": "email",
            "tone": "professional",
        })
        assert resp.status_code == 200
        data = resp.json()
        assert "message" in data
        assert len(data["message"]) > 0
        assert data["lead_id"] == lead["id"]


class TestOutreachLogs:
    def test_list_outreach_logs(self, client):
        lead = client.post("/api/leads/", json={
            "company_name": "LogCorp",
            "contact_name": "Logan",
            "email": "logan@logcorp.com",
        }).json()

        client.post("/api/outreach/send", json={
            "lead_id": lead["id"],
            "channel": "email",
            "content": "Test log message",
        })

        resp = client.get("/api/outreach/logs")
        assert resp.status_code == 200
        assert isinstance(resp.json(), list)
        assert len(resp.json()) >= 1

    def test_update_outreach_log(self, client):
        lead = client.post("/api/leads/", json={
            "company_name": "UpdateLogCorp",
            "contact_name": "Uma",
            "email": "uma@updatelogcorp.com",
        }).json()

        outreach = client.post("/api/outreach/send", json={
            "lead_id": lead["id"],
            "channel": "email",
            "content": "Test",
        }).json()

        resp = client.put(f"/api/outreach/{outreach['id']}", json={
            "opened": True,
            "replied": True,
            "response_sentiment": "positive",
        })
        assert resp.status_code == 200
        assert resp.json()["opened"] is True
        assert resp.json()["replied"] is True
        assert resp.json()["response_sentiment"] == "positive"

    def test_outreach_logs_by_lead(self, client):
        lead = client.post("/api/leads/", json={
            "company_name": "FilterCorp",
            "contact_name": "Fil",
            "email": "fil@filtercorp.com",
        }).json()

        client.post("/api/outreach/send", json={
            "lead_id": lead["id"],
            "channel": "email",
            "content": "Msg 1",
        })
        client.post("/api/outreach/send", json={
            "lead_id": lead["id"],
            "channel": "feishu",
            "content": "Msg 2",
        })

        resp = client.get(f"/api/outreach/logs?lead_id={lead['id']}")
        assert resp.status_code == 200
        assert len(resp.json()) == 2
