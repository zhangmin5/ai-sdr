"""Tests for CRM integration layer."""

import pytest
from fastapi.testclient import TestClient

from app.services.crm_integration import (
    BaseCRMProvider,
    MockCRMProvider,
    FeishuCRMProvider,
    SalesforceCRMProvider,
    HubspotCRMProvider,
    get_crm_provider,
)


# ---------------------------------------------------------------------------
# Unit tests – provider classes
# ---------------------------------------------------------------------------


class TestMockCRMProvider:
    def setup_method(self):
        self.provider = MockCRMProvider()

    def test_push_lead(self):
        result = self.provider.push_lead({
            "company_name": "TestCo",
            "contact_name": "Alice",
            "email": "alice@testco.com",
        })
        assert "id" in result
        assert result["data"]["company_name"] == "TestCo"

    def test_push_lead_with_custom_id(self):
        result = self.provider.push_lead({"id": "42", "email": "a@b.com"})
        assert result["id"] == "42"

    def test_get_lead(self):
        r = self.provider.push_lead({"email": "x@y.com"})
        fetched = self.provider.get_lead(r["id"])
        assert fetched is not None
        assert fetched["data"]["email"] == "x@y.com"

    def test_get_lead_missing(self):
        assert self.provider.get_lead("nonexistent") is None

    def test_update_lead_status(self):
        r = self.provider.push_lead({"email": "a@b.com"})
        updated = self.provider.update_lead_status(r["id"], "contacted")
        assert updated["status"] == "contacted"

    def test_update_lead_status_not_found(self):
        result = self.provider.update_lead_status("nope", "lost")
        assert "error" in result

    def test_sync_contacts_new(self):
        contacts = [
            {"email": "one@test.com"},
            {"email": "two@test.com"},
        ]
        result = self.provider.sync_contacts(contacts)
        assert result["pushed"] == 2
        assert result["skipped"] == 0

    def test_sync_contacts_dedup(self):
        self.provider.push_lead({"email": "dup@test.com"})
        result = self.provider.sync_contacts([{"email": "dup@test.com"}])
        assert result["pushed"] == 0
        assert result["skipped"] == 1

    def test_check_connection(self):
        status = self.provider.check_connection()
        assert status["connected"] is True
        assert "MockCRMProvider" in status["provider"]


class TestStubProviders:
    @pytest.mark.parametrize("cls", [FeishuCRMProvider, SalesforceCRMProvider, HubspotCRMProvider])
    def test_push_lead_not_implemented(self, cls):
        p = cls()
        with pytest.raises(NotImplementedError):
            p.push_lead({"email": "a@b.com"})

    @pytest.mark.parametrize("cls", [FeishuCRMProvider, SalesforceCRMProvider, HubspotCRMProvider])
    def test_check_connection(self, cls):
        p = cls()
        assert p.check_connection()["connected"] is True


class TestFactory:
    def test_get_mock(self):
        assert isinstance(get_crm_provider("mock"), MockCRMProvider)

    def test_get_feishu(self):
        assert isinstance(get_crm_provider("feishu"), FeishuCRMProvider)

    def test_get_salesforce(self):
        assert isinstance(get_crm_provider("salesforce"), SalesforceCRMProvider)

    def test_get_hubspot(self):
        assert isinstance(get_crm_provider("hubspot"), HubspotCRMProvider)

    def test_unknown_raises(self):
        with pytest.raises(ValueError):
            get_crm_provider("nonexistent")


# ---------------------------------------------------------------------------
# Integration tests – API endpoints
# ---------------------------------------------------------------------------


def test_crm_status_endpoint(client: TestClient):
    resp = client.get("/api/integrations/crm/status")
    assert resp.status_code == 200
    data = resp.json()
    assert data["connected"] is True


def test_crm_sync_all(client: TestClient):
    # Create a lead first
    client.post("/api/leads", json={
        "company_name": "SyncCo",
        "contact_name": "Bob",
        "email": "bob@syncco.com",
    })
    resp = client.post("/api/integrations/crm/sync", json={})
    assert resp.status_code == 200
    data = resp.json()
    assert data["synced"] >= 1


def test_crm_sync_specific_leads(client: TestClient):
    r = client.post("/api/leads", json={
        "company_name": "Target",
        "contact_name": "Eve",
        "email": "eve@target.com",
    })
    lead_id = r.json()["id"]
    resp = client.post("/api/integrations/crm/sync", json={"lead_ids": [lead_id]})
    assert resp.status_code == 200
    assert resp.json()["synced"] == 1
