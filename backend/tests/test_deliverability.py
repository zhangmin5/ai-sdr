"""Tests for email deliverability service and endpoints."""

import pytest
from fastapi.testclient import TestClient

from app.services.deliverability import EmailDeliverability


# ---------------------------------------------------------------------------
# Unit tests – EmailDeliverability
# ---------------------------------------------------------------------------


class TestSpamScore:
    def setup_method(self):
        self.d = EmailDeliverability()

    def test_clean_content(self):
        result = self.d.check_spam_score("您好，想跟您探讨合作机会。")
        assert result["score"] == 0
        assert result["risk"] == "low"
        assert result["flags"] == []

    def test_spammy_content(self):
        result = self.d.check_spam_score("免费中奖！赶紧点击领取！限时优惠！！！")
        assert result["score"] > 0
        assert len(result["flags"]) > 0

    def test_english_spam(self):
        result = self.d.check_spam_score("Click here to earn money! Act now! 100% free!!!")
        assert result["score"] > 0
        assert result["risk"] in ("medium", "high")

    def test_excessive_caps(self):
        result = self.d.check_spam_score("HELLO THIS IS ALL CAPS EMAIL")
        assert "excessive_caps" in result["flags"]

    def test_empty_content(self):
        result = self.d.check_spam_score("")
        assert result["score"] == 0
        assert result["risk"] == "none"

    def test_score_capped_at_100(self):
        # Use many spam keywords
        content = " ".join(["免费", "中奖", "优惠", "限时", "赶紧", "点击领取", "赚钱",
                           "free", "winner", "click here", "act now"])
        result = self.d.check_spam_score(content)
        assert result["score"] <= 100


class TestValidateEmail:
    def setup_method(self):
        self.d = EmailDeliverability()

    def test_valid_email(self):
        result = self.d.validate_email("user@example.org")
        assert result["valid"] is True

    def test_empty_email(self):
        result = self.d.validate_email("")
        assert result["valid"] is False

    def test_no_at_sign(self):
        result = self.d.validate_email("userexample.org")
        assert result["valid"] is False
        assert "format" in result["reason"]

    def test_spaces(self):
        result = self.d.validate_email("user @example.org")
        assert result["valid"] is False

    def test_disposable_domain(self):
        result = self.d.validate_email("user@example.com")
        assert result["valid"] is False
        assert "disposable" in result["reason"]

    def test_no_domain_tld(self):
        result = self.d.validate_email("user@localhost")
        # localhost is in bad_domains
        assert result["valid"] is False


class TestWarmupStatus:
    def setup_method(self):
        self.d = EmailDeliverability()

    def test_default_status(self):
        status = self.d.warmup_status()
        assert "daily_limit" in status
        assert "sent_today" in status
        assert "remaining" in status
        assert status["remaining"] >= 0

    def test_daily_limit_positive(self):
        status = self.d.warmup_status()
        assert status["daily_limit"] > 0


class TestSendingSchedule:
    def setup_method(self):
        self.d = EmailDeliverability()

    def test_basic_schedule(self):
        schedule = self.d.get_sending_schedule(daily_limit=50)
        assert len(schedule) > 0
        total = sum(s["count"] for s in schedule)
        assert total == 50

    def test_zero_limit(self):
        schedule = self.d.get_sending_schedule(daily_limit=0)
        assert schedule == []

    def test_schedule_hours(self):
        schedule = self.d.get_sending_schedule(daily_limit=100)
        for entry in schedule:
            assert 9 <= entry["hour"] < 18

    def test_total_matches_limit(self):
        for limit in [1, 10, 37, 100, 200]:
            schedule = self.d.get_sending_schedule(daily_limit=limit)
            total = sum(s["count"] for s in schedule)
            assert total == limit, f"limit={limit}, total={total}"


# ---------------------------------------------------------------------------
# Integration tests – API endpoints
# ---------------------------------------------------------------------------


def test_deliverability_check_clean(client: TestClient):
    resp = client.get("/api/outreach/deliverability/check?content=你好，合作愉快")
    assert resp.status_code == 200
    data = resp.json()
    assert data["risk"] == "low"
    assert data["score"] == 0


def test_deliverability_check_spammy(client: TestClient):
    resp = client.get("/api/outreach/deliverability/check?content=免费中奖赶紧点击领取")
    assert resp.status_code == 200
    data = resp.json()
    assert data["score"] > 0


def test_deliverability_check_empty(client: TestClient):
    resp = client.get("/api/outreach/deliverability/check")
    assert resp.status_code == 200
    assert resp.json()["risk"] == "none"


def test_deliverability_warmup_status(client: TestClient):
    resp = client.get("/api/outreach/deliverability/warmup-status")
    assert resp.status_code == 200
    data = resp.json()
    assert "daily_limit" in data
    assert "sent_today" in data
    assert "remaining" in data
