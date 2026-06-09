"""Tests for enhanced analytics endpoints: trends and leaderboard."""
import pytest
from datetime import datetime, timedelta, timezone


class TestAnalyticsTrends:

    def test_trends_returns_30_days(self, client):
        resp = client.get("/api/analytics/trends")
        assert resp.status_code == 200
        data = resp.json()
        assert "dates" in data
        assert "leads" in data
        assert "outreach" in data
        assert "meetings" in data
        assert len(data["dates"]) == 30
        assert len(data["leads"]) == 30
        assert len(data["outreach"]) == 30
        assert len(data["meetings"]) == 30

    def test_trends_empty_database(self, client):
        resp = client.get("/api/analytics/trends")
        data = resp.json()
        # All counts should be 0 on empty DB
        assert all(c == 0 for c in data["leads"])
        assert all(c == 0 for c in data["outreach"])
        assert all(c == 0 for c in data["meetings"])

    def test_trends_date_format(self, client):
        resp = client.get("/api/analytics/trends")
        data = resp.json()
        for date_str in data["dates"]:
            # Should be YYYY-MM-DD
            assert len(date_str) == 10
            assert date_str[4] == "-"
            assert date_str[7] == "-"

    def test_trends_with_data(self, client):
        """Create a lead and verify today's count reflects it."""
        resp = client.get("/api/analytics/trends")
        before = resp.json()
        today_leads_before = before["leads"][-1]  # last entry is today

        client.post("/api/leads/", json={
            "company_name": "TrendCo",
            "contact_name": "Alice",
            "email": "alice@trend.com",
        })

        resp = client.get("/api/analytics/trends")
        after = resp.json()
        today_leads_after = after["leads"][-1]

        assert today_leads_after == today_leads_before + 1


class TestAnalyticsLeaderboard:

    def test_leaderboard_empty(self, client):
        resp = client.get("/api/analytics/leaderboard")
        assert resp.status_code == 200
        data = resp.json()
        assert "leaderboard" in data
        assert isinstance(data["leaderboard"], list)
        assert len(data["leaderboard"]) == 0

    def test_leaderboard_with_outreach(self, client):
        """Create leads with outreach logs, some replied, verify ranking."""
        # Create leads
        l1 = client.post("/api/leads/", json={
            "company_name": "LBoard1",
            "contact_name": "Lead1",
            "email": "lb1@test.com",
        }).json()

        l2 = client.post("/api/leads/", json={
            "company_name": "LBoard2",
            "contact_name": "Lead2",
            "email": "lb2@test.com",
        }).json()

        # Create outreach for l1 (no reply)
        client.post("/api/outreach/send", json={
            "lead_id": l1["id"],
            "channel": "email",
            "content": "Outreach to l1",
        })

        # Create outreach for l2 (with reply)
        o2 = client.post("/api/outreach/send", json={
            "lead_id": l2["id"],
            "channel": "email",
            "content": "Outreach to l2",
        }).json()
        client.put(f"/api/outreach/{o2['id']}", json={"replied": True})

        resp = client.get("/api/analytics/leaderboard")
        assert resp.status_code == 200
        data = resp.json()
        assert len(data["leaderboard"]) == 2

        # l2 should be first (has a reply)
        assert data["leaderboard"][0]["lead_id"] == l2["id"]
        assert data["leaderboard"][0]["reply_count"] == 1
        assert data["leaderboard"][1]["lead_id"] == l1["id"]
        assert data["leaderboard"][1]["reply_count"] == 0

    def test_leaderboard_respects_limit(self, client):
        """Leaderboard limit parameter should be respected."""
        # Create 5 leads with outreach
        for i in range(5):
            lead = client.post("/api/leads/", json={
                "company_name": f"LBD{i}",
                "contact_name": f"Lead{i}",
                "email": f"lbd{i}@test.com",
            }).json()
            client.post("/api/outreach/send", json={
                "lead_id": lead["id"],
                "channel": "email",
                "content": f"Outreach {i}",
            })

        resp = client.get("/api/analytics/leaderboard?limit=3")
        assert resp.status_code == 200
        data = resp.json()
        assert len(data["leaderboard"]) <= 3

    def test_leaderboard_entry_fields(self, client):
        """Each leaderboard entry should have required fields."""
        lead = client.post("/api/leads/", json={
            "company_name": "FieldsCo",
            "contact_name": "Fields Person",
            "email": "fields@test.com",
        }).json()
        client.post("/api/outreach/send", json={
            "lead_id": lead["id"],
            "channel": "email",
            "content": "Test",
        })

        resp = client.get("/api/analytics/leaderboard")
        data = resp.json()
        assert len(data["leaderboard"]) == 1
        entry = data["leaderboard"][0]
        assert "lead_id" in entry
        assert "company_name" in entry
        assert "contact_name" in entry
        assert "email" in entry
        assert "reply_count" in entry
        assert "total_outreach" in entry

    def test_leaderboard_only_leads_with_outreach(self, client):
        """Leads without outreach should not appear."""
        client.post("/api/leads/", json={
            "company_name": "NoOutreach",
            "contact_name": "Nobody",
            "email": "nobody@test.com",
        })

        resp = client.get("/api/analytics/leaderboard")
        data = resp.json()
        assert len(data["leaderboard"]) == 0
