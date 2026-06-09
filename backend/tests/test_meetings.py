"""Tests for meetings CRUD."""
import pytest
from datetime import datetime, timedelta


class TestMeetingsCRUD:
    def _create_lead(self, client):
        return client.post("/api/leads/", json={
            "company_name": "MeetCorp",
            "contact_name": "Matt",
            "email": "matt@meetcorp.com",
        }).json()

    def test_create_meeting(self, client):
        lead = self._create_lead(client)
        scheduled = (datetime.utcnow() + timedelta(days=2)).isoformat()

        resp = client.post("/api/meetings/", json={
            "lead_id": lead["id"],
            "title": "Intro Call",
            "scheduled_at": scheduled,
            "duration_minutes": 30,
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["title"] == "Intro Call"
        assert data["lead_id"] == lead["id"]
        assert data["status"] == "scheduled"
        assert data["duration_minutes"] == 30

    def test_list_meetings(self, client):
        lead = self._create_lead(client)
        scheduled = (datetime.utcnow() + timedelta(days=1)).isoformat()

        client.post("/api/meetings/", json={
            "lead_id": lead["id"],
            "scheduled_at": scheduled,
        })
        client.post("/api/meetings/", json={
            "lead_id": lead["id"],
            "scheduled_at": scheduled,
            "title": "Second Meeting",
        })

        resp = client.get("/api/meetings/")
        assert resp.status_code == 200
        assert len(resp.json()) >= 2

    def test_get_meeting(self, client):
        lead = self._create_lead(client)
        scheduled = (datetime.utcnow() + timedelta(days=1)).isoformat()

        create = client.post("/api/meetings/", json={
            "lead_id": lead["id"],
            "scheduled_at": scheduled,
        })
        mid = create.json()["id"]

        resp = client.get(f"/api/meetings/{mid}")
        assert resp.status_code == 200
        assert resp.json()["id"] == mid

    def test_get_meeting_not_found(self, client):
        resp = client.get("/api/meetings/9999")
        assert resp.status_code == 404

    def test_update_meeting(self, client):
        lead = self._create_lead(client)
        scheduled = (datetime.utcnow() + timedelta(days=1)).isoformat()

        create = client.post("/api/meetings/", json={
            "lead_id": lead["id"],
            "scheduled_at": scheduled,
        })
        mid = create.json()["id"]

        resp = client.put(f"/api/meetings/{mid}", json={
            "status": "completed",
            "notes": "Great meeting!",
        })
        assert resp.status_code == 200
        assert resp.json()["status"] == "completed"
        assert resp.json()["notes"] == "Great meeting!"

    def test_delete_meeting(self, client):
        lead = self._create_lead(client)
        scheduled = (datetime.utcnow() + timedelta(days=1)).isoformat()

        create = client.post("/api/meetings/", json={
            "lead_id": lead["id"],
            "scheduled_at": scheduled,
        })
        mid = create.json()["id"]

        resp = client.delete(f"/api/meetings/{mid}")
        assert resp.status_code == 200
        resp = client.get(f"/api/meetings/{mid}")
        assert resp.status_code == 404
