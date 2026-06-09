"""Tests for leads CRUD, import, and scoring."""
import pytest


class TestLeadsCRUD:
    def test_create_lead(self, client):
        resp = client.post("/api/leads/", json={
            "company_name": "TestCorp",
            "contact_name": "John Doe",
            "email": "john@testcorp.com",
            "industry": "Tech",
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["company_name"] == "TestCorp"
        assert data["contact_name"] == "John Doe"
        assert data["email"] == "john@testcorp.com"
        assert data["status"] == "new"
        assert data["score"] == 0.0
        assert data["source"] == "manual"
        assert "id" in data

    def test_list_leads(self, client):
        # Create two leads
        client.post("/api/leads/", json={
            "company_name": "Corp1",
            "contact_name": "A",
            "email": "a@corp1.com",
        })
        client.post("/api/leads/", json={
            "company_name": "Corp2",
            "contact_name": "B",
            "email": "b@corp2.com",
        })
        resp = client.get("/api/leads/")
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) >= 2

    def test_get_lead_by_id(self, client):
        create_resp = client.post("/api/leads/", json={
            "company_name": "GetCorp",
            "contact_name": "Jane",
            "email": "jane@getcorp.com",
        })
        lead_id = create_resp.json()["id"]
        resp = client.get(f"/api/leads/{lead_id}")
        assert resp.status_code == 200
        assert resp.json()["company_name"] == "GetCorp"

    def test_get_lead_not_found(self, client):
        resp = client.get("/api/leads/9999")
        assert resp.status_code == 404

    def test_update_lead(self, client):
        create_resp = client.post("/api/leads/", json={
            "company_name": "UpdateCorp",
            "contact_name": "Jim",
            "email": "jim@updatecorp.com",
        })
        lead_id = create_resp.json()["id"]
        resp = client.put(f"/api/leads/{lead_id}", json={
            "company_name": "UpdatedCorp",
            "status": "contacted",
            "score": 75.0,
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["company_name"] == "UpdatedCorp"
        assert data["status"] == "contacted"
        assert data["score"] == 75.0

    def test_delete_lead(self, client):
        create_resp = client.post("/api/leads/", json={
            "company_name": "DeleteCorp",
            "contact_name": "Dan",
            "email": "dan@deletecorp.com",
        })
        lead_id = create_resp.json()["id"]
        resp = client.delete(f"/api/leads/{lead_id}")
        assert resp.status_code == 200
        # Verify deleted
        resp = client.get(f"/api/leads/{lead_id}")
        assert resp.status_code == 404


class TestLeadImport:
    def test_import_leads(self, client):
        resp = client.post("/api/leads/import", json={
            "leads": [
                {"company_name": "Import1", "contact_name": "A", "email": "a@import1.com"},
                {"company_name": "Import2", "contact_name": "B", "email": "b@import2.com"},
                {"company_name": "Import3", "contact_name": "C", "email": "c@import3.com"},
            ]
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["count"] == 3

    def test_import_empty_list(self, client):
        resp = client.post("/api/leads/import", json={"leads": []})
        assert resp.status_code == 200
        assert resp.json()["count"] == 0


class TestLeadScoring:
    def test_score_lead(self, client):
        create_resp = client.post("/api/leads/", json={
            "company_name": "ScoreCorp",
            "contact_name": "Sam",
            "email": "sam@scorecorp.com",
        })
        lead_id = create_resp.json()["id"]
        resp = client.post(f"/api/leads/{lead_id}/score")
        assert resp.status_code == 200
        data = resp.json()
        assert "score" in data
        assert isinstance(data["score"], (int, float))
        assert data["id"] == lead_id
