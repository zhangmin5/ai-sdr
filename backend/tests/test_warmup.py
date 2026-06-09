"""Tests for Email Warmup Engine - unit and API tests."""
import pytest
from datetime import date

from app.services.warmup import EmailWarmup


class TestEmailWarmupUnit:
    def setup_method(self):
        self.warmup = EmailWarmup()

    def test_get_daily_limit_day1(self):
        assert self.warmup.get_daily_limit(1) == 5

    def test_get_daily_limit_day7(self):
        assert self.warmup.get_daily_limit(7) == 20

    def test_get_daily_limit_day30(self):
        assert self.warmup.get_daily_limit(30) == 100

    def test_get_daily_limit_day60(self):
        # Beyond max configured threshold
        assert self.warmup.get_daily_limit(60) == 100

    def test_get_daily_limit_day0(self):
        # No threshold met
        assert self.warmup.get_daily_limit(0) == 0

    def test_check_can_send_true(self):
        assert self.warmup.check_can_send(0, 1) is True
        assert self.warmup.check_can_send(4, 1) is True

    def test_check_can_send_false(self):
        assert self.warmup.check_can_send(5, 1) is False
        assert self.warmup.check_can_send(10, 1) is False

    def test_warmup_progress(self):
        progress = self.warmup.warmup_progress(3, 1)
        assert progress["current_limit"] == 5
        assert progress["sent_today"] == 3
        assert progress["remaining"] == 2
        assert progress["progress_pct"] == 60.0
        assert progress["next_milestone"] is not None
        assert progress["next_milestone"]["days"] == 3
        assert progress["next_milestone"]["limit"] == 10

    def test_warmup_progress_no_next_milestone(self):
        progress = self.warmup.warmup_progress(50, 100)
        assert progress["next_milestone"] is None

    def test_get_send_schedule_count(self):
        schedule = self.warmup.get_send_schedule(5, date(2025, 1, 15))
        assert len(schedule) == 5
        for item in schedule:
            assert "scheduled_at" in item
            assert "jitter_minutes" in item

    def test_get_send_schedule_zero(self):
        schedule = self.warmup.get_send_schedule(0, date(2025, 1, 15))
        assert schedule == []

    def test_get_recommended_next_send(self):
        rec = self.warmup.get_recommended_next_send(1)
        assert rec["limit"] == 5
        assert rec["suggested_interval_minutes"] > 0

    def test_get_recommended_next_send_day0(self):
        rec = self.warmup.get_recommended_next_send(0)
        assert rec["limit"] == 0
        assert rec["suggested_interval_minutes"] == 0

    def test_custom_daily_limits(self):
        custom = EmailWarmup(daily_limits={1: 2, 7: 50})
        assert custom.get_daily_limit(1) == 2
        assert custom.get_daily_limit(7) == 50
        assert custom.get_daily_limit(5) == 2


class TestWarmupAPI:
    def test_warmup_schedule_endpoint(self, client):
        resp = client.post("/api/outreach/warmup/schedule", json={
            "count": 5,
            "date": "2025-01-15",
        })
        assert resp.status_code == 200
        data = resp.json()
        assert "schedule" in data
        assert len(data["schedule"]) == 5

    def test_warmup_schedule_zero_count(self, client):
        resp = client.post("/api/outreach/warmup/schedule", json={
            "count": 0,
            "date": "2025-01-15",
        })
        assert resp.status_code == 200
        assert resp.json()["schedule"] == []

    def test_warmup_progress_endpoint(self, client):
        resp = client.get("/api/outreach/warmup/progress?today_sent=3&domain_age_days=1")
        assert resp.status_code == 200
        data = resp.json()
        assert "progress" in data
        assert "recommended" in data
        assert "can_send" in data
        assert data["progress"]["current_limit"] == 5
        assert data["can_send"] is True

    def test_warmup_progress_cannot_send(self, client):
        resp = client.get("/api/outreach/warmup/progress?today_sent=5&domain_age_days=1")
        assert resp.status_code == 200
        assert resp.json()["can_send"] is False
