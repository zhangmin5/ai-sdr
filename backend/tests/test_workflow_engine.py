"""Tests for the WorkflowEngine – campaign execution, follow-ups, meeting reminders."""
import pytest
from datetime import datetime, timedelta, timezone

from app.services.workflow_engine import WorkflowEngine
from app.services.ai_engine import AIEngine
from app.models.lead import Lead, LeadStatus
from app.models.campaign import Campaign, CampaignStatus, Channel, Tone
from app.models.outreach import OutreachLog, OutreachChannel, Direction
from app.models.meeting import Meeting, MeetingStatus


# ------------------------------------------------------------------ #
# Helpers
# ------------------------------------------------------------------ #

def _create_lead(db, company="TestCo", contact="John Doe", email="john@test.com",
                 industry="Technology", status=LeadStatus.new):
    lead = Lead(
        company_name=company,
        contact_name=contact,
        email=email,
        industry=industry,
        status=status,
    )
    db.add(lead)
    db.commit()
    db.refresh(lead)
    return lead


def _create_campaign(db, name="Test Campaign", industry_target="Technology",
                     status=CampaignStatus.active):
    campaign = Campaign(
        name=name,
        industry_target=industry_target,
        status=status,
        channel=Channel.email,
        tone=Tone.professional,
    )
    db.add(campaign)
    db.commit()
    db.refresh(campaign)
    return campaign


def _create_outreach(db, lead_id, sent_at=None, replied=False):
    log = OutreachLog(
        lead_id=lead_id,
        channel=OutreachChannel.email,
        direction=Direction.outbound,
        content="Test outreach message",
        ai_generated=True,
        sent_at=sent_at or datetime.now(timezone.utc),
        replied=replied,
    )
    db.add(log)
    db.commit()
    db.refresh(log)
    return log


def _create_meeting(db, lead_id, scheduled_at=None, status=MeetingStatus.scheduled):
    meeting = Meeting(
        lead_id=lead_id,
        title="Test Meeting",
        scheduled_at=scheduled_at or datetime.now(timezone.utc) + timedelta(hours=12),
        status=status,
    )
    db.add(meeting)
    db.commit()
    db.refresh(meeting)
    return meeting


# ------------------------------------------------------------------ #
# Fixtures
# ------------------------------------------------------------------ #

@pytest.fixture
def engine():
    return WorkflowEngine(ai_engine=AIEngine())


@pytest.fixture
def db_session(test_engine):
    """Provide a DB session tied to the test engine."""
    from sqlalchemy.orm import sessionmaker
    Session = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)
    db = Session()
    yield db
    db.close()


# ------------------------------------------------------------------ #
# Tests – run_campaign
# ------------------------------------------------------------------ #

class TestRunCampaign:

    @pytest.mark.asyncio
    async def test_run_campaign_contacts_matching_leads(self, engine, db_session):
        lead1 = _create_lead(db_session, company="A", contact="A", email="a@a.com", industry="Technology")
        lead2 = _create_lead(db_session, company="B", contact="B", email="b@b.com", industry="Finance")
        campaign = _create_campaign(db_session, industry_target="Technology")

        result = await engine.run_campaign(campaign.id, db_session)

        assert result["contacted"] == 1
        assert result["campaign_id"] == campaign.id

        # Refresh lead1 to check status update
        db_session.refresh(lead1)
        assert lead1.status == LeadStatus.contacted

        # lead2 should remain "new" because industry doesn't match
        db_session.refresh(lead2)
        assert lead2.status == LeadStatus.new

        # Outreach log should exist for lead1
        logs = db_session.query(OutreachLog).filter(OutreachLog.lead_id == lead1.id).all()
        assert len(logs) == 1
        assert logs[0].campaign_id == campaign.id
        assert logs[0].ai_generated is True

    @pytest.mark.asyncio
    async def test_run_campaign_no_matching_leads(self, engine, db_session):
        _create_lead(db_session, company="A", contact="A", email="a@a.com", industry="Finance")
        campaign = _create_campaign(db_session, industry_target="Technology")

        result = await engine.run_campaign(campaign.id, db_session)
        assert result["contacted"] == 0

    @pytest.mark.asyncio
    async def test_run_campaign_not_found(self, engine, db_session):
        result = await engine.run_campaign(99999, db_session)
        assert "error" in result
        assert result["contacted"] == 0

    @pytest.mark.asyncio
    async def test_run_campaign_no_industry_filter(self, engine, db_session):
        """Campaign with no industry_target should contact all new leads."""
        _create_lead(db_session, company="A", contact="A", email="a@a.com", industry="Tech")
        _create_lead(db_session, company="B", contact="B", email="b@b.com", industry="Finance")
        campaign = _create_campaign(db_session, industry_target=None)

        result = await engine.run_campaign(campaign.id, db_session)
        assert result["contacted"] == 2

    @pytest.mark.asyncio
    async def test_run_campaign_skips_already_contacted(self, engine, db_session):
        """Leads already "contacted" should not be re-contacted."""
        _create_lead(db_session, company="A", contact="A", email="a@a.com",
                     industry="Technology", status=LeadStatus.contacted)
        campaign = _create_campaign(db_session, industry_target="Technology")

        result = await engine.run_campaign(campaign.id, db_session)
        assert result["contacted"] == 0


# ------------------------------------------------------------------ #
# Tests – process_followups
# ------------------------------------------------------------------ #

class TestProcessFollowups:

    @pytest.mark.asyncio
    async def test_process_followups_sends_to_old_contacts(self, engine, db_session):
        lead = _create_lead(db_session, company="A", contact="A", email="a@a.com",
                            status=LeadStatus.contacted)
        # Outreach sent 5 days ago
        _create_outreach(db_session, lead.id, sent_at=datetime.now(timezone.utc) - timedelta(days=5))

        result = await engine.process_followups(db_session)
        assert result["followups_sent"] == 1

        # Should have a new outreach log
        logs = db_session.query(OutreachLog).filter(OutreachLog.lead_id == lead.id).all()
        assert len(logs) == 2  # original + follow-up

    @pytest.mark.asyncio
    async def test_process_followups_skips_recent_contacts(self, engine, db_session):
        lead = _create_lead(db_session, company="A", contact="A", email="a@a.com",
                            status=LeadStatus.contacted)
        # Outreach sent 1 day ago (within threshold)
        _create_outreach(db_session, lead.id, sent_at=datetime.now(timezone.utc) - timedelta(days=1))

        result = await engine.process_followups(db_session)
        assert result["followups_sent"] == 0

    @pytest.mark.asyncio
    async def test_process_followups_no_contacts(self, engine, db_session):
        result = await engine.process_followups(db_session)
        assert result["followups_sent"] == 0

    @pytest.mark.asyncio
    async def test_process_followups_ignores_new_leads(self, engine, db_session):
        """Leads in "new" status should not get follow-ups."""
        lead = _create_lead(db_session, company="A", contact="A", email="a@a.com",
                            status=LeadStatus.new)
        _create_outreach(db_session, lead.id, sent_at=datetime.now(timezone.utc) - timedelta(days=5))

        result = await engine.process_followups(db_session)
        assert result["followups_sent"] == 0


# ------------------------------------------------------------------ #
# Tests – process_meeting_reminders
# ------------------------------------------------------------------ #

class TestProcessMeetingReminders:

    @pytest.mark.asyncio
    async def test_meeting_reminder_within_24h(self, engine, db_session):
        lead = _create_lead(db_session, company="A", contact="A", email="a@a.com")
        _create_meeting(db_session, lead.id, scheduled_at=datetime.now(timezone.utc) + timedelta(hours=12))

        result = await engine.process_meeting_reminders(db_session)
        assert result["reminders_sent"] == 1

    @pytest.mark.asyncio
    async def test_meeting_reminder_outside_24h(self, engine, db_session):
        lead = _create_lead(db_session, company="A", contact="A", email="a@a.com")
        _create_meeting(db_session, lead.id, scheduled_at=datetime.now(timezone.utc) + timedelta(hours=48))

        result = await engine.process_meeting_reminders(db_session)
        assert result["reminders_sent"] == 0

    @pytest.mark.asyncio
    async def test_meeting_reminder_skips_cancelled(self, engine, db_session):
        lead = _create_lead(db_session, company="A", contact="A", email="a@a.com")
        _create_meeting(db_session, lead.id,
                        scheduled_at=datetime.now(timezone.utc) + timedelta(hours=12),
                        status=MeetingStatus.cancelled)

        result = await engine.process_meeting_reminders(db_session)
        assert result["reminders_sent"] == 0

    @pytest.mark.asyncio
    async def test_meeting_reminder_no_meetings(self, engine, db_session):
        result = await engine.process_meeting_reminders(db_session)
        assert result["reminders_sent"] == 0
