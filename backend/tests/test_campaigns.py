"""Tests for campaigns CRUD and status changes."""
import pytest


class TestCampaignsCRUD:
    def test_create_campaign(self, client):
        resp = client.post("/api/campaigns/", json={
            "name": "Test Campaign",
            "description": "A test campaign",
            "industry_target": "Technology",
            "channel": "email",
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["name"] == "Test Campaign"
        assert data["status"] == "draft"
        assert data["channel"] == "email"
        assert data["tone"] == "professional"
        assert data["created_by"] == "system"

    def test_list_campaigns(self, client):
        client.post("/api/campaigns/", json={"name": "Camp1"})
        client.post("/api/campaigns/", json={"name": "Camp2"})
        resp = client.get("/api/campaigns/")
        assert resp.status_code == 200
        assert len(resp.json()) >= 2

    def test_get_campaign(self, client):
        create = client.post("/api/campaigns/", json={"name": "GetCamp"})
        cid = create.json()["id"]
        resp = client.get(f"/api/campaigns/{cid}")
        assert resp.status_code == 200
        assert resp.json()["name"] == "GetCamp"

    def test_get_campaign_not_found(self, client):
        resp = client.get("/api/campaigns/9999")
        assert resp.status_code == 404

    def test_update_campaign(self, client):
        create = client.post("/api/campaigns/", json={"name": "UpdateCamp"})
        cid = create.json()["id"]
        resp = client.put(f"/api/campaigns/{cid}", json={
            "name": "Updated",
            "description": "Updated desc",
        })
        assert resp.status_code == 200
        assert resp.json()["name"] == "Updated"
        assert resp.json()["description"] == "Updated desc"

    def test_delete_campaign(self, client):
        create = client.post("/api/campaigns/", json={"name": "DeleteCamp"})
        cid = create.json()["id"]
        resp = client.delete(f"/api/campaigns/{cid}")
        assert resp.status_code == 200
        resp = client.get(f"/api/campaigns/{cid}")
        assert resp.status_code == 404


class TestCampaignStatus:
    def test_start_campaign(self, client):
        create = client.post("/api/campaigns/", json={"name": "StartCamp"})
        cid = create.json()["id"]
        resp = client.post(f"/api/campaigns/{cid}/start")
        assert resp.status_code == 200
        assert resp.json()["status"] == "active"

    def test_pause_campaign(self, client):
        create = client.post("/api/campaigns/", json={"name": "PauseCamp"})
        cid = create.json()["id"]
        # Must start first
        client.post(f"/api/campaigns/{cid}/start")
        resp = client.post(f"/api/campaigns/{cid}/pause")
        assert resp.status_code == 200
        assert resp.json()["status"] == "paused"

    def test_complete_campaign(self, client):
        create = client.post("/api/campaigns/", json={"name": "CompleteCamp"})
        cid = create.json()["id"]
        client.post(f"/api/campaigns/{cid}/start")
        resp = client.post(f"/api/campaigns/{cid}/complete")
        assert resp.status_code == 200
        assert resp.json()["status"] == "completed"
