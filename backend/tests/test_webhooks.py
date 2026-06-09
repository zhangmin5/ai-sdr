"""Tests for Webhook System - CRUD, test trigger, logs, signature verification."""
import pytest


class TestWebhookCRUD:
    def test_create_webhook(self, client):
        resp = client.post("/api/webhooks/", json={
            "url": "https://example.com/hook",
            "events": ["lead.created", "outreach.sent"],
            "secret": "mysecret",
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["url"] == "https://example.com/hook"
        assert "lead.created" in data["events"]
        assert data["is_active"] is True
        assert "id" in data

    def test_list_webhooks(self, client):
        client.post("/api/webhooks/", json={
            "url": "https://a.com/hook", "events": ["lead.created"],
        })
        client.post("/api/webhooks/", json={
            "url": "https://b.com/hook", "events": ["outreach.sent"],
        })
        resp = client.get("/api/webhooks/")
        assert resp.status_code == 200
        assert len(resp.json()) >= 2

    def test_get_webhook(self, client):
        create = client.post("/api/webhooks/", json={
            "url": "https://example.com/get", "events": ["lead.created"],
        })
        wh_id = create.json()["id"]
        resp = client.get(f"/api/webhooks/{wh_id}")
        assert resp.status_code == 200
        assert resp.json()["url"] == "https://example.com/get"

    def test_get_webhook_not_found(self, client):
        resp = client.get("/api/webhooks/9999")
        assert resp.status_code == 404

    def test_update_webhook(self, client):
        create = client.post("/api/webhooks/", json={
            "url": "https://old.com/hook", "events": ["lead.created"],
        })
        wh_id = create.json()["id"]
        resp = client.put(f"/api/webhooks/{wh_id}", json={
            "url": "https://new.com/hook",
            "is_active": False,
        })
        assert resp.status_code == 200
        assert resp.json()["url"] == "https://new.com/hook"
        assert resp.json()["is_active"] is False

    def test_delete_webhook(self, client):
        create = client.post("/api/webhooks/", json={
            "url": "https://delete.com/hook", "events": ["lead.created"],
        })
        wh_id = create.json()["id"]
        resp = client.delete(f"/api/webhooks/{wh_id}")
        assert resp.status_code == 200
        resp = client.get(f"/api/webhooks/{wh_id}")
        assert resp.status_code == 404


class TestWebhookTestAndLogs:
    def test_trigger_test_webhook(self, client):
        # Create webhook that listens for "test" event
        create = client.post("/api/webhooks/", json={
            "url": "https://example.com/test",
            "events": ["test", "lead.created"],
            "secret": "testsecret",
        })
        wh_id = create.json()["id"]
        resp = client.post(f"/api/webhooks/{wh_id}/test")
        assert resp.status_code == 200
        assert resp.json()["status"] == "ok"

    def test_webhook_logs(self, client):
        create = client.post("/api/webhooks/", json={
            "url": "https://example.com/logs",
            "events": ["test"],
            "secret": "logsecret",
        })
        wh_id = create.json()["id"]
        # Trigger test to create a log
        client.post(f"/api/webhooks/{wh_id}/test")
        resp = client.get(f"/api/webhooks/{wh_id}/logs")
        assert resp.status_code == 200
        data = resp.json()
        assert "logs" in data
        assert len(data["logs"]) >= 1

    def test_webhook_logs_not_found(self, client):
        resp = client.get("/api/webhooks/9999/logs")
        assert resp.status_code == 404

    def test_test_webhook_not_found(self, client):
        resp = client.post("/api/webhooks/9999/test")
        assert resp.status_code == 404


class TestWebhookSignature:
    def test_verify_signature_valid(self):
        from app.services.webhook_service import verify_signature, _compute_signature
        secret = "mysecret"
        payload = b'{"event":"test"}'
        sig = _compute_signature(payload, secret)
        assert verify_signature(payload, sig, secret) is True

    def test_verify_signature_invalid(self):
        from app.services.webhook_service import verify_signature
        assert verify_signature(b'{"event":"test"}', "badsig", "mysecret") is False

    def test_verify_signature_empty_secret(self):
        from app.services.webhook_service import verify_signature
        assert verify_signature(b'{}', "somesig", "") is False

    def test_verify_signature_empty_signature(self):
        from app.services.webhook_service import verify_signature
        assert verify_signature(b'{}', "", "secret") is False
