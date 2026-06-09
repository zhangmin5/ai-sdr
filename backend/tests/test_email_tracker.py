"""Tests for email tracker service and tracking endpoints."""

import pytest
from fastapi.testclient import TestClient

from app.services.email_tracker import EmailTracker, email_tracker


# ---------------------------------------------------------------------------
# Unit tests – EmailTracker
# ---------------------------------------------------------------------------


class TestEmailTracker:
    def setup_method(self):
        self.tracker = EmailTracker(base_url="http://testserver")

    def test_generate_tracking_pixel(self):
        url = self.tracker.generate_tracking_pixel(42)
        assert url == "http://testserver/api/t/pixel/42"

    def test_generate_tracked_link(self):
        url = self.tracker.generate_tracked_link(42, "https://example.com/page")
        assert "/api/t/link/42/" in url

    def test_register_and_resolve_link(self):
        tracked = self.tracker.register_link(99, "https://example.com/landing")
        assert "/api/t/link/99/" in tracked
        link_id = tracked.rstrip("/").split("/")[-1]
        resolved = self.tracker.resolve_link(99, link_id)
        assert resolved == "https://example.com/landing"

    def test_resolve_missing_link(self):
        assert self.tracker.resolve_link(999, "abc") is None

    def test_link_id_deterministic(self):
        id1 = self.tracker._make_link_id("https://a.com")
        id2 = self.tracker._make_link_id("https://a.com")
        assert id1 == id2

    def test_different_urls_different_ids(self):
        id1 = self.tracker._make_link_id("https://a.com")
        id2 = self.tracker._make_link_id("https://b.com")
        assert id1 != id2


# ---------------------------------------------------------------------------
# Integration tests – endpoints
# ---------------------------------------------------------------------------


def _create_outreach(client: TestClient) -> int:
    # Create a lead first
    r = client.post("/api/leads", json={
        "company_name": "TrackCo",
        "contact_name": "Carol",
        "email": "carol@trackco.com",
    })
    lead_id = r.json()["id"]
    r = client.post("/api/outreach/send", json={
        "lead_id": lead_id,
        "channel": "email",
        "content": "Hello Carol!",
    })
    return r.json()["id"]


def test_pixel_tracking_marks_opened(client: TestClient):
    oid = _create_outreach(client)
    # Confirm not opened yet
    log = client.get(f"/api/outreach/logs?lead_id={1}&limit=50").json()
    entry = [l for l in log if l["id"] == oid][0]
    assert entry["opened"] is False

    # Hit the pixel endpoint
    resp = client.get(f"/api/t/pixel/{oid}")
    assert resp.status_code == 200
    assert resp.headers["content-type"] == "image/png"

    # Check it's now opened
    log = client.get(f"/api/outreach/logs?limit=50").json()
    entry = [l for l in log if l["id"] == oid][0]
    assert entry["opened"] is True


def test_pixel_idempotent(client: TestClient):
    oid = _create_outreach(client)
    client.get(f"/api/t/pixel/{oid}")
    resp = client.get(f"/api/t/pixel/{oid}")
    assert resp.status_code == 200


def test_link_tracking_redirects(client: TestClient):
    oid = _create_outreach(client)
    tracker = EmailTracker(base_url="http://testserver")
    tracked = tracker.register_link(oid, "https://example.com/target")
    link_id = tracked.rstrip("/").split("/")[-1]

    resp = client.get(f"/api/t/link/{oid}/{link_id}", follow_redirects=False)
    assert resp.status_code == 302
    assert "example.com/target" in resp.headers["location"]


def test_link_tracking_records_click(client: TestClient):
    oid = _create_outreach(client)
    tracker = EmailTracker(base_url="http://testserver")
    tracked = tracker.register_link(oid, "https://example.com/click")
    link_id = tracked.rstrip("/").split("/")[-1]

    client.get(f"/api/t/link/{oid}/{link_id}", follow_redirects=False)

    log = client.get("/api/outreach/logs?limit=50").json()
    entry = [l for l in log if l["id"] == oid][0]
    assert entry["clicked"] is True
    assert entry["click_count"] == 1


def test_link_unknown_link_id(client: TestClient):
    oid = _create_outreach(client)
    resp = client.get(f"/api/t/link/{oid}/deadbeef", follow_redirects=False)
    assert resp.status_code == 302
    # Should redirect to /
    assert resp.headers["location"] == "/"
