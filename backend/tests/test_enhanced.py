"""Tests for enhanced leads API: search, sort, pagination."""
import pytest


class TestLeadSearch:
    def test_search_by_company_name(self, client):
        client.post("/api/leads/", json={
            "company_name": "SearchCorp",
            "contact_name": "Alice",
            "email": "alice@searchcorp.com",
        })
        client.post("/api/leads/", json={
            "company_name": "OtherCorp",
            "contact_name": "Bob",
            "email": "bob@othercorp.com",
        })
        resp = client.get("/api/leads/?search=Search")
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] >= 1
        assert any(l["company_name"] == "SearchCorp" for l in data["items"])

    def test_search_by_contact_name(self, client):
        client.post("/api/leads/", json={
            "company_name": "FindCorp",
            "contact_name": "UniqueContact",
            "email": "uc@findcorp.com",
        })
        resp = client.get("/api/leads/?search=UniqueContact")
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] >= 1

    def test_search_by_email(self, client):
        client.post("/api/leads/", json={
            "company_name": "EmailCorp",
            "contact_name": "Email Person",
            "email": "veryunique@emailcorp.com",
        })
        resp = client.get("/api/leads/?search=veryunique")
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] >= 1

    def test_search_no_results(self, client):
        resp = client.get("/api/leads/?search=zzz_nonexistent_zzz")
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 0
        assert data["items"] == []


class TestLeadSort:
    def test_sort_by_score_desc(self, client):
        client.post("/api/leads/", json={
            "company_name": "HighScore",
            "contact_name": "A",
            "email": "a@high.com",
            "score": 90.0,
        })
        client.post("/api/leads/", json={
            "company_name": "LowScore",
            "contact_name": "B",
            "email": "b@low.com",
            "score": 10.0,
        })
        resp = client.get("/api/leads/?sort_by=score&sort_order=desc&per_page=100")
        assert resp.status_code == 200
        data = resp.json()
        scores = [l["score"] for l in data["items"]]
        # Should be descending
        for i in range(len(scores) - 1):
            assert scores[i] >= scores[i + 1]

    def test_sort_by_company_name_asc(self, client):
        client.post("/api/leads/", json={
            "company_name": "Alpha",
            "contact_name": "A",
            "email": "a@alpha.com",
        })
        client.post("/api/leads/", json={
            "company_name": "Zeta",
            "contact_name": "Z",
            "email": "z@zeta.com",
        })
        resp = client.get("/api/leads/?sort_by=company_name&sort_order=asc&per_page=100")
        assert resp.status_code == 200
        data = resp.json()
        names = [l["company_name"] for l in data["items"]]
        for i in range(len(names) - 1):
            assert names[i] <= names[i + 1]


class TestLeadPagination:
    def test_pagination_metadata(self, client):
        # Create 3 leads
        for i in range(3):
            client.post("/api/leads/", json={
                "company_name": f"PageCorp{i}",
                "contact_name": f"Page{i}",
                "email": f"page{i}@corp.com",
            })
        resp = client.get("/api/leads/?page=1&per_page=2")
        assert resp.status_code == 200
        data = resp.json()
        assert "total" in data
        assert "page" in data
        assert "per_page" in data
        assert "has_next" in data
        assert data["page"] == 1
        assert data["per_page"] == 2
        assert len(data["items"]) <= 2
        assert data["has_next"] is True

    def test_pagination_page_2(self, client):
        for i in range(5):
            client.post("/api/leads/", json={
                "company_name": f"Page2Corp{i}",
                "contact_name": f"P2_{i}",
                "email": f"p2_{i}@corp.com",
            })
        resp = client.get("/api/leads/?page=2&per_page=2")
        assert resp.status_code == 200
        data = resp.json()
        assert data["page"] == 2
        assert len(data["items"]) <= 2


class TestTimingMiddleware:
    def test_health_has_process_time_header(self, client):
        resp = client.get("/health")
        assert resp.status_code == 200
        assert "X-Process-Time" in resp.headers


class TestExceptionHandler:
    def test_health_check_version(self, client):
        resp = client.get("/health")
        assert resp.status_code == 200
        data = resp.json()
        assert "version" in data
