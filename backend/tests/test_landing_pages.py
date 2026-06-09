"""Tests for Landing Page Generator - CRUD, publish, public pages, form submission."""
import pytest


class TestLandingPageCRUD:
    def test_create_landing_page(self, client):
        resp = client.post("/api/landing-pages/", json={
            "title": "Test Page",
            "slug": "test-page",
            "headline": "Test Headline",
            "subheadline": "Test Sub",
            "cta_text": "Click Me",
            "theme_color": "#ff0000",
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["title"] == "Test Page"
        assert data["slug"] == "test-page"
        assert data["headline"] == "Test Headline"
        assert data["is_published"] is False
        assert data["view_count"] == 0
        assert data["lead_count"] == 0
        assert "id" in data

    def test_create_landing_page_duplicate_slug(self, client):
        client.post("/api/landing-pages/", json={
            "title": "Page1", "slug": "dup-slug",
        })
        resp = client.post("/api/landing-pages/", json={
            "title": "Page2", "slug": "dup-slug",
        })
        assert resp.status_code == 400

    def test_list_landing_pages(self, client):
        client.post("/api/landing-pages/", json={
            "title": "Page A", "slug": "page-a",
        })
        client.post("/api/landing-pages/", json={
            "title": "Page B", "slug": "page-b",
        })
        resp = client.get("/api/landing-pages/")
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) >= 2

    def test_get_landing_page(self, client):
        create = client.post("/api/landing-pages/", json={
            "title": "Get Page", "slug": "get-page",
        })
        page_id = create.json()["id"]
        resp = client.get(f"/api/landing-pages/{page_id}")
        assert resp.status_code == 200
        assert resp.json()["title"] == "Get Page"

    def test_get_landing_page_not_found(self, client):
        resp = client.get("/api/landing-pages/9999")
        assert resp.status_code == 404

    def test_update_landing_page(self, client):
        create = client.post("/api/landing-pages/", json={
            "title": "Old Title", "slug": "update-page",
        })
        page_id = create.json()["id"]
        resp = client.put(f"/api/landing-pages/{page_id}", json={
            "title": "New Title",
            "headline": "New Headline",
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["title"] == "New Title"
        assert data["headline"] == "New Headline"

    def test_delete_landing_page(self, client):
        create = client.post("/api/landing-pages/", json={
            "title": "Delete Me", "slug": "delete-page",
        })
        page_id = create.json()["id"]
        resp = client.delete(f"/api/landing-pages/{page_id}")
        assert resp.status_code == 200
        resp = client.get(f"/api/landing-pages/{page_id}")
        assert resp.status_code == 404


class TestLandingPagePublish:
    def test_publish_toggle(self, client):
        create = client.post("/api/landing-pages/", json={
            "title": "Publish Test", "slug": "publish-test",
            "is_published": False,
        })
        page_id = create.json()["id"]
        # Toggle to published
        resp = client.post(f"/api/landing-pages/{page_id}/publish")
        assert resp.status_code == 200
        assert resp.json()["is_published"] is True
        # Toggle back
        resp = client.post(f"/api/landing-pages/{page_id}/publish")
        assert resp.status_code == 200
        assert resp.json()["is_published"] is False

    def test_publish_not_found(self, client):
        resp = client.post("/api/landing-pages/9999/publish")
        assert resp.status_code == 404


class TestLandingPagePublic:
    def test_serve_published_page(self, client):
        client.post("/api/landing-pages/", json={
            "title": "Public Page",
            "slug": "public-page",
            "headline": "Hello World",
            "subheadline": "Sub text",
            "is_published": True,
        })
        resp = client.get("/api/landing-pages/public/public-page")
        assert resp.status_code == 200
        assert "Hello World" in resp.text
        assert "text/html" in resp.headers.get("content-type", "")

    def test_serve_unpublished_page_404(self, client):
        client.post("/api/landing-pages/", json={
            "title": "Hidden Page",
            "slug": "hidden-page",
            "is_published": False,
        })
        resp = client.get("/api/landing-pages/public/hidden-page")
        assert resp.status_code == 404

    def test_serve_nonexistent_page_404(self, client):
        resp = client.get("/api/landing-pages/public/no-such-page")
        assert resp.status_code == 404

    def test_view_count_increments(self, client):
        client.post("/api/landing-pages/", json={
            "title": "Counter Page",
            "slug": "counter-page",
            "is_published": True,
        })
        client.get("/api/landing-pages/public/counter-page")
        client.get("/api/landing-pages/public/counter-page")
        # Get stats via list
        pages = client.get("/api/landing-pages/").json()
        page = [p for p in pages if p["slug"] == "counter-page"][0]
        assert page["view_count"] >= 2


class TestLandingPageStats:
    def test_get_stats(self, client):
        create = client.post("/api/landing-pages/", json={
            "title": "Stats Page", "slug": "stats-page",
        })
        page_id = create.json()["id"]
        resp = client.get(f"/api/landing-pages/{page_id}/stats")
        assert resp.status_code == 200
        data = resp.json()
        assert "view_count" in data
        assert "lead_count" in data


class TestLandingPageLeadSubmission:
    def test_submit_lead(self, client):
        client.post("/api/landing-pages/", json={
            "title": "Lead Page",
            "slug": "lead-page",
            "is_published": True,
        })
        resp = client.post("/api/landing-pages/public/lead-page/submit", json={
            "name": "Test User",
            "email": "test@example.com",
            "phone": "13800138000",
            "company": "Test Corp",
        })
        assert resp.status_code == 200
        assert resp.json()["status"] == "ok"

        # Check lead_count incremented
        pages = client.get("/api/landing-pages/").json()
        page = [p for p in pages if p["slug"] == "lead-page"][0]
        assert page["lead_count"] == 1

    def test_submit_lead_unpublished_page(self, client):
        client.post("/api/landing-pages/", json={
            "title": "Unpub Lead", "slug": "unpub-lead", "is_published": False,
        })
        resp = client.post("/api/landing-pages/public/unpub-lead/submit", json={
            "name": "Test", "email": "test@example.com",
        })
        assert resp.status_code == 404

    def test_submit_lead_nonexistent_page(self, client):
        resp = client.post("/api/landing-pages/public/no-page/submit", json={
            "name": "Test", "email": "test@example.com",
        })
        assert resp.status_code == 404


class TestLandingPageWithFeatures:
    def test_create_with_features_and_testimonials(self, client):
        resp = client.post("/api/landing-pages/", json={
            "title": "Full Page",
            "slug": "full-page",
            "headline": "Full Headline",
            "features": [
                {"icon": "🤖", "title": "AI", "desc": "Smart AI"},
                {"icon": "📊", "title": "Data", "desc": "Data analytics"},
            ],
            "testimonials": [
                {"name": "张伟", "company": "平安保险", "quote": "Great product!"},
            ],
            "is_published": True,
        })
        assert resp.status_code == 200
        data = resp.json()
        assert len(data["features"]) == 2
        assert len(data["testimonials"]) == 1

        # Verify HTML generation
        html_resp = client.get("/api/landing-pages/public/full-page")
        assert html_resp.status_code == 200
        assert "🤖" in html_resp.text
        assert "张伟" in html_resp.text
