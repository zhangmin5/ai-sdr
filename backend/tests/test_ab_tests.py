"""Tests for A/B Testing endpoints."""
import pytest


class TestABTestCRUD:
    """Test A/B test creation and lifecycle."""

    def test_create_ab_test(self, client):
        resp = client.post("/api/ab-tests/", json={
            "name": "Subject Line Test",
            "variants": [
                {"name": "A", "subject": "正式邀请", "body_template": "尊敬的{contact_name}..."},
                {"name": "B", "subject": "轻松邀请", "body_template": "Hi {contact_name}!"},
            ],
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["name"] == "Subject Line Test"
        assert data["status"] == "draft"
        assert len(data["variants"]) == 2
        assert data["variants"][0]["name"] == "A"
        assert data["variants"][1]["name"] == "B"

    def test_create_ab_test_with_campaign(self, client):
        # Create campaign first
        camp = client.post("/api/campaigns/", json={
            "name": "Test Campaign",
            "channel": "email",
        })
        campaign_id = camp.json()["id"]

        resp = client.post("/api/ab-tests/", json={
            "name": "Test with Campaign",
            "campaign_id": campaign_id,
            "variants": [
                {"name": "A", "body_template": "Template A"},
                {"name": "B", "body_template": "Template B"},
            ],
        })
        assert resp.status_code == 200
        assert resp.json()["campaign_id"] == campaign_id

    def test_start_ab_test(self, client):
        resp = client.post("/api/ab-tests/", json={
            "name": "Test Start",
            "variants": [
                {"name": "A", "body_template": "A content"},
                {"name": "B", "body_template": "B content"},
            ],
        })
        test_id = resp.json()["id"]

        resp = client.post(f"/api/ab-tests/{test_id}/start")
        assert resp.status_code == 200
        assert resp.json()["status"] == "running"

    def test_start_non_draft_test_fails(self, client):
        resp = client.post("/api/ab-tests/", json={
            "name": "Double Start Test",
            "variants": [{"name": "A", "body_template": "A"}],
        })
        test_id = resp.json()["id"]

        # Start once
        client.post(f"/api/ab-tests/{test_id}/start")
        # Start again should fail
        resp = client.post(f"/api/ab-tests/{test_id}/start")
        assert resp.status_code == 400

    def test_start_nonexistent_test(self, client):
        resp = client.post("/api/ab-tests/99999/start")
        assert resp.status_code == 404


class TestABTestMetrics:
    """Test recording metrics for A/B tests."""

    def _create_and_start_test(self, client):
        resp = client.post("/api/ab-tests/", json={
            "name": "Metric Test",
            "variants": [
                {"name": "A", "body_template": "A"},
                {"name": "B", "body_template": "B"},
            ],
        })
        test_id = resp.json()["id"]
        variant_a_id = resp.json()["variants"][0]["id"]
        variant_b_id = resp.json()["variants"][1]["id"]
        client.post(f"/api/ab-tests/{test_id}/start")
        return test_id, variant_a_id, variant_b_id

    def test_record_open_metric(self, client):
        test_id, va, vb = self._create_and_start_test(client)
        resp = client.post(f"/api/ab-tests/{test_id}/record-metric", json={
            "variant_id": va,
            "metric_type": "open",
        })
        assert resp.status_code == 200
        assert resp.json()["open_count"] == 1

    def test_record_reply_metric(self, client):
        test_id, va, vb = self._create_and_start_test(client)
        resp = client.post(f"/api/ab-tests/{test_id}/record-metric", json={
            "variant_id": va,
            "metric_type": "reply",
        })
        assert resp.status_code == 200
        assert resp.json()["reply_count"] == 1

    def test_record_meeting_metric(self, client):
        test_id, va, vb = self._create_and_start_test(client)
        resp = client.post(f"/api/ab-tests/{test_id}/record-metric", json={
            "variant_id": va,
            "metric_type": "meeting",
        })
        assert resp.status_code == 200
        assert resp.json()["meeting_count"] == 1

    def test_record_metric_increments(self, client):
        test_id, va, vb = self._create_and_start_test(client)
        for _ in range(3):
            client.post(f"/api/ab-tests/{test_id}/record-metric", json={
                "variant_id": va,
                "metric_type": "open",
            })
        resp = client.post(f"/api/ab-tests/{test_id}/record-metric", json={
            "variant_id": va,
            "metric_type": "open",
        })
        assert resp.json()["open_count"] == 4

    def test_record_metric_wrong_variant(self, client):
        test_id, va, vb = self._create_and_start_test(client)
        resp = client.post(f"/api/ab-tests/{test_id}/record-metric", json={
            "variant_id": 99999,
            "metric_type": "open",
        })
        assert resp.status_code == 404

    def test_record_metric_invalid_type(self, client):
        test_id, va, vb = self._create_and_start_test(client)
        resp = client.post(f"/api/ab-tests/{test_id}/record-metric", json={
            "variant_id": va,
            "metric_type": "invalid",
        })
        assert resp.status_code == 400

    def test_record_metric_draft_test_fails(self, client):
        resp = client.post("/api/ab-tests/", json={
            "name": "Draft Test",
            "variants": [{"name": "A", "body_template": "A"}],
        })
        test_id = resp.json()["id"]
        va = resp.json()["variants"][0]["id"]

        resp = client.post(f"/api/ab-tests/{test_id}/record-metric", json={
            "variant_id": va,
            "metric_type": "open",
        })
        assert resp.status_code == 400


class TestABTestResults:
    """Test A/B test results endpoint."""

    def test_get_results_with_conversion_rates(self, client):
        # Create and start test
        resp = client.post("/api/ab-tests/", json={
            "name": "Results Test",
            "variants": [
                {"name": "A", "body_template": "A"},
                {"name": "B", "body_template": "B"},
            ],
        })
        test_id = resp.json()["id"]
        va = resp.json()["variants"][0]["id"]
        vb = resp.json()["variants"][1]["id"]

        client.post(f"/api/ab-tests/{test_id}/start")

        # Record some metrics
        client.post(f"/api/ab-tests/{test_id}/record-metric", json={"variant_id": va, "metric_type": "open"})
        client.post(f"/api/ab-tests/{test_id}/record-metric", json={"variant_id": va, "metric_type": "reply"})
        client.post(f"/api/ab-tests/{test_id}/record-metric", json={"variant_id": vb, "metric_type": "open"})

        # Get results
        resp = client.get(f"/api/ab-tests/{test_id}/results")
        assert resp.status_code == 200
        data = resp.json()
        assert data["test_id"] == test_id
        assert len(data["variants"]) == 2

        # Find variant A results
        va_result = next(v for v in data["variants"] if v["variant_id"] == va)
        assert va_result["open_count"] == 1
        assert va_result["reply_count"] == 1
        assert "open_rate" in va_result
        assert "reply_rate" in va_result
        assert "meeting_rate" in va_result

    def test_get_results_nonexistent_test(self, client):
        resp = client.get("/api/ab-tests/99999/results")
        assert resp.status_code == 404


class TestABTestSelectWinner:
    """Test selecting a winner for A/B tests."""

    def test_select_winner_auto(self, client):
        resp = client.post("/api/ab-tests/", json={
            "name": "Winner Test",
            "variants": [
                {"name": "A", "body_template": "A"},
                {"name": "B", "body_template": "B"},
            ],
        })
        test_id = resp.json()["id"]
        va = resp.json()["variants"][0]["id"]
        vb = resp.json()["variants"][1]["id"]

        client.post(f"/api/ab-tests/{test_id}/start")

        # Make B have more replies
        client.post(f"/api/ab-tests/{test_id}/record-metric", json={"variant_id": vb, "metric_type": "reply"})
        client.post(f"/api/ab-tests/{test_id}/record-metric", json={"variant_id": vb, "metric_type": "reply"})

        # Auto-select winner (no variant_id)
        resp = client.post(f"/api/ab-tests/{test_id}/select-winner")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "completed"
        assert data["winner_variant_id"] == vb

    def test_select_winner_explicit(self, client):
        resp = client.post("/api/ab-tests/", json={
            "name": "Explicit Winner",
            "variants": [
                {"name": "A", "body_template": "A"},
                {"name": "B", "body_template": "B"},
            ],
        })
        test_id = resp.json()["id"]
        va = resp.json()["variants"][0]["id"]

        client.post(f"/api/ab-tests/{test_id}/start")

        resp = client.post(
            f"/api/ab-tests/{test_id}/select-winner?variant_id={va}"
        )
        assert resp.status_code == 200
        assert resp.json()["winner_variant_id"] == va
        assert resp.json()["status"] == "completed"

    def test_select_winner_invalid_variant(self, client):
        resp = client.post("/api/ab-tests/", json={
            "name": "Invalid Winner",
            "variants": [{"name": "A", "body_template": "A"}],
        })
        test_id = resp.json()["id"]
        client.post(f"/api/ab-tests/{test_id}/start")

        resp = client.post(
            f"/api/ab-tests/{test_id}/select-winner?variant_id=99999"
        )
        assert resp.status_code == 400

    def test_select_winner_nonexistent_test(self, client):
        resp = client.post("/api/ab-tests/99999/select-winner")
        assert resp.status_code == 404
