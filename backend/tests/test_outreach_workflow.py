"""Tests for outreach workflow: batch-send, stats, and follow-up sequences."""
import pytest


class TestBatchSend:
    """Tests for POST /api/outreach/batch-send."""

    def test_batch_send_outreach(self, client):
        """Should generate and log outreach for multiple leads."""
        # Create leads
        l1 = client.post("/api/leads/", json={
            "company_name": "BatchCorp1",
            "contact_name": "张三",
            "email": "zhangsan@batch1.com",
            "industry": "保险",
        }).json()
        l2 = client.post("/api/leads/", json={
            "company_name": "BatchCorp2",
            "contact_name": "李四",
            "email": "lisi@batch2.com",
            "industry": "金融",
        }).json()
        # Create a campaign
        camp = client.post("/api/campaigns/", json={
            "name": "BatchCamp",
            "industry_target": "金融",
            "channel": "email",
        }).json()

        resp = client.post("/api/outreach/batch-send", json={
            "items": [
                {"lead_id": l1["id"], "campaign_id": camp["id"], "channel": "email"},
                {"lead_id": l2["id"], "campaign_id": camp["id"], "channel": "email"},
            ]
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["sent_count"] == 2
        assert len(data["results"]) == 2
        for r in data["results"]:
            assert "lead_id" in r
            assert "content" in r
            assert len(r["content"]) > 0

    def test_batch_send_empty_list(self, client):
        """Should handle empty batch gracefully."""
        resp = client.post("/api/outreach/batch-send", json={"items": []})
        assert resp.status_code == 200
        assert resp.json()["sent_count"] == 0

    def test_batch_send_invalid_lead(self, client):
        """Should return 404 for non-existent lead."""
        resp = client.post("/api/outreach/batch-send", json={
            "items": [{"lead_id": 99999, "campaign_id": 1, "channel": "email"}]
        })
        assert resp.status_code == 404


class TestOutreachStats:
    """Tests for GET /api/outreach/stats."""

    def test_outreach_stats(self, client):
        """Should return sent/opened/replied counts per campaign."""
        lead = client.post("/api/leads/", json={
            "company_name": "StatsCorp",
            "contact_name": "统计",
            "email": "stats@statscorp.com",
        }).json()
        camp = client.post("/api/campaigns/", json={"name": "StatsCamp"}).json()

        # Send some outreach
        client.post("/api/outreach/send", json={
            "lead_id": lead["id"],
            "campaign_id": camp["id"],
            "channel": "email",
            "content": "Hello!",
        })

        resp = client.get("/api/outreach/stats")
        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, list)
        assert len(data) > 0
        for stat in data:
            assert "campaign_id" in stat
            assert "sent" in stat
            assert "opened" in stat
            assert "replied" in stat

    def test_outreach_stats_by_campaign(self, client):
        """Should filter stats by campaign_id."""
        lead = client.post("/api/leads/", json={
            "company_name": "FilterStatsCorp",
            "contact_name": "过滤",
            "email": "filter@statscorp.com",
        }).json()
        camp = client.post("/api/campaigns/", json={"name": "FilterStatsCamp"}).json()

        client.post("/api/outreach/send", json={
            "lead_id": lead["id"],
            "campaign_id": camp["id"],
            "channel": "email",
            "content": "Filtered!",
        })

        resp = client.get(f"/api/outreach/stats?campaign_id={camp['id']}")
        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, list)
        assert len(data) == 1
        assert data[0]["campaign_id"] == camp["id"]
        assert data[0]["sent"] >= 1


class TestCreateFollowUpSequence:
    """Tests for POST /api/followups/create-sequence."""

    def test_create_sequence(self, client):
        """Should create a multi-step follow-up sequence."""
        camp = client.post("/api/campaigns/", json={"name": "SeqCamp"}).json()

        resp = client.post("/api/followups/create-sequence", json={
            "campaign_id": camp["id"],
            "steps": [
                {"step_number": 1, "delay_days": 1, "message_template": "Step 1: Hello {contact_name}"},
                {"step_number": 2, "delay_days": 3, "message_template": "Step 2: Checking in"},
                {"step_number": 3, "delay_days": 7, "message_template": "Step 3: Last attempt"},
            ]
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["count"] == 3
        assert len(data["sequences"]) == 3
        for seq in data["sequences"]:
            assert "id" in seq
            assert "step_number" in seq
            assert "delay_days" in seq

    def test_create_sequence_invalid_campaign(self, client):
        """Should return 404 for non-existent campaign."""
        resp = client.post("/api/followups/create-sequence", json={
            "campaign_id": 99999,
            "steps": [
                {"step_number": 1, "delay_days": 1, "message_template": "Hello"},
            ]
        })
        assert resp.status_code == 404

    def test_create_sequence_empty_steps(self, client):
        """Should handle empty steps list."""
        camp = client.post("/api/campaigns/", json={"name": "EmptySeqCamp"}).json()

        resp = client.post("/api/followups/create-sequence", json={
            "campaign_id": camp["id"],
            "steps": []
        })
        assert resp.status_code == 200
        assert resp.json()["count"] == 0
