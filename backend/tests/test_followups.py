"""Tests for followup sequences: CRUD + pending list."""
import pytest


class TestFollowUpCRUD:
    def test_create_followup(self, client):
        campaign = client.post("/api/campaigns/", json={"name": "FUCamp"}).json()

        resp = client.post("/api/followups/", json={
            "campaign_id": campaign["id"],
            "step_number": 1,
            "delay_days": 3,
            "message_template": "Just checking in, {contact_name}!",
            "condition": "no_response",
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["campaign_id"] == campaign["id"]
        assert data["step_number"] == 1
        assert data["delay_days"] == 3
        assert data["condition"] == "no_response"

    def test_list_followups(self, client):
        campaign = client.post("/api/campaigns/", json={"name": "ListFUCamp"}).json()

        client.post("/api/followups/", json={
            "campaign_id": campaign["id"],
            "step_number": 1,
            "delay_days": 2,
            "message_template": "Step 1",
        })
        client.post("/api/followups/", json={
            "campaign_id": campaign["id"],
            "step_number": 2,
            "delay_days": 5,
            "message_template": "Step 2",
        })

        resp = client.get(f"/api/followups/?campaign_id={campaign['id']}")
        assert resp.status_code == 200
        assert len(resp.json()) == 2

    def test_get_followup(self, client):
        campaign = client.post("/api/campaigns/", json={"name": "GetFUCamp"}).json()
        create = client.post("/api/followups/", json={
            "campaign_id": campaign["id"],
            "step_number": 1,
            "delay_days": 3,
            "message_template": "Hello",
        })
        fuid = create.json()["id"]

        resp = client.get(f"/api/followups/{fuid}")
        assert resp.status_code == 200
        assert resp.json()["step_number"] == 1

    def test_update_followup(self, client):
        campaign = client.post("/api/campaigns/", json={"name": "UpdateFUCamp"}).json()
        create = client.post("/api/followups/", json={
            "campaign_id": campaign["id"],
            "step_number": 1,
            "delay_days": 3,
            "message_template": "Original",
        })
        fuid = create.json()["id"]

        resp = client.put(f"/api/followups/{fuid}", json={
            "delay_days": 7,
            "message_template": "Updated template",
        })
        assert resp.status_code == 200
        assert resp.json()["delay_days"] == 7
        assert resp.json()["message_template"] == "Updated template"

    def test_delete_followup(self, client):
        campaign = client.post("/api/campaigns/", json={"name": "DeleteFUCamp"}).json()
        create = client.post("/api/followups/", json={
            "campaign_id": campaign["id"],
            "step_number": 1,
            "delay_days": 3,
            "message_template": "Bye",
        })
        fuid = create.json()["id"]

        resp = client.delete(f"/api/followups/{fuid}")
        assert resp.status_code == 200
        resp = client.get(f"/api/followups/{fuid}")
        assert resp.status_code == 404


class TestFollowUpPending:
    def test_pending_followups(self, client):
        resp = client.get("/api/followups/pending")
        assert resp.status_code == 200
        assert isinstance(resp.json(), list)
