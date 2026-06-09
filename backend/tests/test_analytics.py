"""Tests for analytics: dashboard and funnel."""
import pytest


class TestAnalyticsDashboard:
    def test_dashboard(self, client):
        # Create some leads for stats
        client.post("/api/leads/", json={
            "company_name": "A1", "contact_name": "A", "email": "a@a1.com",
            "status": "new",
        })
        client.post("/api/leads/", json={
            "company_name": "A2", "contact_name": "B", "email": "b@a2.com",
            "status": "contacted",
        })
        client.post("/api/leads/", json={
            "company_name": "A3", "contact_name": "C", "email": "c@a3.com",
            "status": "meeting_booked",
        })

        resp = client.get("/api/analytics/dashboard")
        assert resp.status_code == 200
        data = resp.json()
        assert "total_leads" in data
        assert "leads_by_status" in data
        assert isinstance(data["total_leads"], int)
        assert isinstance(data["leads_by_status"], dict)


class TestAnalyticsFunnel:
    def test_funnel(self, client):
        client.post("/api/leads/", json={
            "company_name": "F1", "contact_name": "F", "email": "f@f1.com",
            "status": "new",
        })
        client.post("/api/leads/", json={
            "company_name": "F2", "contact_name": "G", "email": "g@f2.com",
            "status": "interested",
        })

        resp = client.get("/api/analytics/funnel")
        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, list)
        # Funnel should have stages
        assert len(data) > 0
        for stage in data:
            assert "stage" in stage
            assert "count" in stage


class TestAnalyticsEvents:
    def test_create_event(self, client):
        resp = client.post("/api/analytics/events", json={
            "event_type": "page_view",
            "lead_id": 1,
            "event_data": {"page": "/pricing"},
        })
        assert resp.status_code == 200
        assert resp.json()["event_type"] == "page_view"

    def test_list_events(self, client):
        client.post("/api/analytics/events", json={
            "event_type": "email_opened",
            "event_data": {"campaign_id": 1},
        })
        resp = client.get("/api/analytics/events")
        assert resp.status_code == 200
        assert isinstance(resp.json(), list)
