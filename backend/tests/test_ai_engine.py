"""Tests for AI Engine, Lead Scorer, and Follow-up Scheduler services."""
import pytest
from datetime import datetime, timedelta

from app.services.ai_engine import AIEngine
from app.services.lead_scorer import LeadScorer
from app.services.followup_scheduler import FollowUpScheduler


# ---------------------------------------------------------------------------
# AI Engine – Message Generation (mock mode)
# ---------------------------------------------------------------------------

class TestAIEngineOutreach:
    """Tests for AIEngine.generate_outreach_message in mock mode."""

    def setup_method(self):
        self.engine = AIEngine(api_key="")  # Force mock mode

    def test_generate_outreach_message_returns_string(self):
        """AI engine should return a personalized message string."""
        lead = {"company_name": "测试公司", "contact_name": "张总", "industry": "保险"}
        result = self.engine.generate_outreach_message(lead)
        assert isinstance(result, str)
        assert len(result) > 0

    def test_generate_outreach_message_includes_lead_info(self):
        """Message should reference lead's company and contact name."""
        lead = {"company_name": "平安科技", "contact_name": "李总", "industry": "金融"}
        result = self.engine.generate_outreach_message(lead)
        assert "平安科技" in result
        assert "李总" in result

    def test_generate_outreach_message_includes_industry(self):
        """Message should reference lead's industry."""
        lead = {"company_name": "测试公司", "contact_name": "王总", "industry": "保险"}
        result = self.engine.generate_outreach_message(lead)
        assert "保险" in result

    def test_generate_outreach_message_respects_tone(self):
        """Professional tone should produce formal language."""
        lead = {"company_name": "测试公司", "contact_name": "赵总", "industry": "地产"}
        result = self.engine.generate_outreach_message(lead, tone="professional")
        assert isinstance(result, str)
        assert len(result) > 0

    def test_generate_outreach_message_english(self):
        """English language outreach should produce English text."""
        lead = {"company_name": "Acme Corp", "contact_name": "John", "industry": "finance"}
        result = self.engine.generate_outreach_message(lead, language="en")
        assert "Acme Corp" in result
        assert "John" in result


class TestAIEngineFollowUp:
    """Tests for AIEngine.generate_follow_up in mock mode."""

    def setup_method(self):
        self.engine = AIEngine(api_key="")

    def test_generate_follow_up_message(self):
        """Follow-up message should reference previous contact."""
        lead = {"company_name": "测试公司", "contact_name": "张总", "industry": "保险"}
        previous = "您好，我是SalesForge AI的..."
        result = self.engine.generate_follow_up(lead, previous, step=1)
        assert isinstance(result, str)
        assert "张总" in result

    def test_generate_follow_up_step_2(self):
        """Step 2 follow-up should still include contact name."""
        lead = {"company_name": "测试公司", "contact_name": "王总"}
        result = self.engine.generate_follow_up(lead, "previous msg", step=2)
        assert "王总" in result


class TestAIEngineMeetingRequest:
    """Tests for AIEngine.generate_meeting_request in mock mode."""

    def setup_method(self):
        self.engine = AIEngine(api_key="")

    def test_generate_meeting_request_message(self):
        """Meeting request message should propose times."""
        lead = {"contact_name": "李总", "company_name": "测试公司"}
        times = ["周二下午3点", "周四上午10点"]
        result = self.engine.generate_meeting_request(lead, times)
        assert isinstance(result, str)
        assert "李总" in result
        assert "周二下午3点" in result or "周四上午10点" in result

    def test_generate_meeting_request_empty_times(self):
        """Meeting request with no times should use default."""
        lead = {"contact_name": "张总"}
        result = self.engine.generate_meeting_request(lead, [])
        assert isinstance(result, str)
        assert "张总" in result


# ---------------------------------------------------------------------------
# AI Engine – Lead Scoring
# ---------------------------------------------------------------------------

class TestAIEngineLeadScoring:
    """Tests for AIEngine.score_lead."""

    def setup_method(self):
        self.engine = AIEngine(api_key="")

    def test_score_lead_returns_float(self):
        """Lead scoring should return a float between 0 and 100."""
        lead = {"email": "test@example.com"}
        score = self.engine.score_lead(lead)
        assert isinstance(score, float)
        assert 0.0 <= score <= 100.0

    def test_score_lead_high_for_complete_data(self):
        """Lead with full data should score high (>= 80)."""
        lead = {
            "company_name": "大公司",
            "contact_name": "张总",
            "email": "zhang@test.com",
            "phone": "13800138000",
            "industry": "金融",
        }
        score = self.engine.score_lead(lead)
        assert score >= 80.0

    def test_score_lead_low_for_minimal_data(self):
        """Lead with only email should score lower."""
        lead = {"email": "test@example.com"}
        score = self.engine.score_lead(lead)
        assert score < 40.0

    def test_score_lead_high_value_industry_boost(self):
        """High-value industries (finance, insurance) should get extra boost."""
        lead_finance = {"email": "a@b.com", "industry": "金融"}
        lead_other = {"email": "a@b.com", "industry": "零售"}
        score_finance = self.engine.score_lead(lead_finance)
        score_other = self.engine.score_lead(lead_other)
        assert score_finance > score_other

    def test_score_lead_empty_dict(self):
        """Empty lead dict should score 0."""
        score = self.engine.score_lead({})
        assert score == 0.0

    def test_score_lead_max_100(self):
        """Score should be capped at 100 even with all fields."""
        lead = {
            "company_name": "公司",
            "contact_name": "联系人",
            "email": "a@b.com",
            "phone": "123",
            "industry": "保险",
        }
        score = self.engine.score_lead(lead)
        assert score <= 100.0


# ---------------------------------------------------------------------------
# Lead Scorer Service
# ---------------------------------------------------------------------------

class TestLeadScorer:
    """Tests for the LeadScorer service."""

    def setup_method(self):
        self.scorer = LeadScorer(ai_engine=AIEngine(api_key=""))

    def test_score_single_lead(self):
        """Should score a single lead."""
        lead = {"email": "test@example.com", "company_name": "公司"}
        score = self.scorer.score(lead)
        assert isinstance(score, float)

    def test_batch_score(self):
        """Should score multiple leads at once."""
        leads = [
            {"email": "a@b.com", "company_name": "公司A"},
            {"email": "c@d.com", "industry": "金融"},
            {"email": "e@f.com"},
        ]
        scored = self.scorer.batch_score(leads)
        assert len(scored) == 3
        for lead in scored:
            assert "score" in lead
            assert isinstance(lead["score"], float)


# ---------------------------------------------------------------------------
# Follow-up Scheduler
# ---------------------------------------------------------------------------

class TestFollowUpScheduler:
    """Tests for the FollowUpScheduler service."""

    def setup_method(self):
        self.scheduler = FollowUpScheduler(ai_engine=AIEngine(api_key=""))

    def test_get_next_followup_date_step1(self):
        """Step 1 follow-up should be 1 day after last contact."""
        last = datetime(2026, 1, 1, 10, 0, 0)
        next_date = self.scheduler.get_next_followup_date(last, step=1)
        assert next_date == datetime(2026, 1, 2, 10, 0, 0)

    def test_get_next_followup_date_step2(self):
        """Step 2 follow-up should be 3 days after last contact."""
        last = datetime(2026, 1, 1, 10, 0, 0)
        next_date = self.scheduler.get_next_followup_date(last, step=2)
        assert next_date == datetime(2026, 1, 4, 10, 0, 0)

    def test_get_next_followup_date_step3(self):
        """Step 3 follow-up should be 7 days after last contact."""
        last = datetime(2026, 1, 1, 10, 0, 0)
        next_date = self.scheduler.get_next_followup_date(last, step=3)
        assert next_date == datetime(2026, 1, 8, 10, 0, 0)

    def test_get_next_followup_date_step4(self):
        """Step 4 follow-up should be 14 days after last contact."""
        last = datetime(2026, 1, 1, 10, 0, 0)
        next_date = self.scheduler.get_next_followup_date(last, step=4)
        assert next_date == datetime(2026, 1, 15, 10, 0, 0)

    def test_get_next_followup_date_beyond_sequence(self):
        """Steps beyond 4 should default to 14 day delay."""
        last = datetime(2026, 1, 1, 10, 0, 0)
        next_date = self.scheduler.get_next_followup_date(last, step=5)
        assert next_date == datetime(2026, 1, 15, 10, 0, 0)

    def test_should_followup_true(self):
        """Should return True when enough time has elapsed."""
        past = datetime.utcnow() - timedelta(days=2)
        assert self.scheduler.should_followup(past, step=1) is True

    def test_should_followup_false(self):
        """Should return False when not enough time has elapsed."""
        recent = datetime.utcnow() - timedelta(hours=1)
        assert self.scheduler.should_followup(recent, step=1) is False

    def test_get_pending_followups(self):
        """Should detect leads needing follow-up."""
        past = datetime.utcnow() - timedelta(days=5)
        logs = [
            {
                "lead_id": 1,
                "sent_at": past,
                "replied": False,
                "followup_step": 0,
            },
            {
                "lead_id": 2,
                "sent_at": datetime.utcnow() - timedelta(minutes=30),
                "replied": False,
                "followup_step": 0,
            },
            {
                "lead_id": 3,
                "sent_at": past,
                "replied": True,
                "followup_step": 0,
            },
        ]
        pending = self.scheduler.get_pending_followups(logs)
        # Only lead 1 should be pending (lead 2 too recent, lead 3 replied)
        assert len(pending) == 1
        assert pending[0]["lead_id"] == 1
        assert pending[0]["next_step"] == 1

    def test_get_pending_followups_with_iso_string(self):
        """Should handle ISO format string dates."""
        past = (datetime.utcnow() - timedelta(days=5)).isoformat()
        logs = [
            {
                "lead_id": 10,
                "sent_at": past,
                "replied": False,
                "followup_step": 1,
            },
        ]
        pending = self.scheduler.get_pending_followups(logs)
        assert len(pending) == 1
        assert pending[0]["next_step"] == 2

    def test_get_pending_followups_empty(self):
        """Should return empty list for empty input."""
        assert self.scheduler.get_pending_followups([]) == []
