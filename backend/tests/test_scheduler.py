"""Tests for the scheduler subsystem – JobScheduler, tasks, and API endpoints."""

from __future__ import annotations

import pytest
from datetime import datetime, timezone, timedelta
from unittest.mock import patch, MagicMock

from app.services.scheduler import JobScheduler, scheduler
from app.services import tasks as task_mod


# ── Fixtures ───────────────────────────────────────────────

@pytest.fixture(autouse=True)
def _reset_scheduler():
    """Reset the singleton between tests."""
    JobScheduler.reset()
    # Also rebind the module-level convenience instance
    import app.services.scheduler as _sched_mod
    _sched_mod.scheduler = JobScheduler()
    yield
    JobScheduler.reset()
    _sched_mod.scheduler = JobScheduler()


@pytest.fixture
def sched():
    return JobScheduler()


# ────────────────────────────────────────────────────────────
# 1. JobScheduler unit tests
# ────────────────────────────────────────────────────────────

class TestJobScheduler:
    def test_singleton(self):
        a = JobScheduler()
        b = JobScheduler()
        assert a is b

    def test_add_job_returns_id(self, sched):
        job_id = sched.add_job(func="send_scheduled_outreach", trigger_type="manual", params={"lead_id": 1})
        assert isinstance(job_id, str)
        assert len(job_id) > 0

    def test_get_job(self, sched):
        job_id = sched.add_job(func="generate_daily_report", params={})
        job = sched.get_job(job_id)
        assert job is not None
        assert job["id"] == job_id
        assert job["func_name"] == "generate_daily_report"
        assert job["status"] == "pending"

    def test_get_job_not_found(self, sched):
        assert sched.get_job("nonexistent") is None

    def test_list_jobs_empty(self, sched):
        assert sched.list_jobs() == []

    def test_list_jobs_returns_pending(self, sched):
        id1 = sched.add_job(func="f1", params={})
        id2 = sched.add_job(func="f2", params={})
        jobs = sched.list_jobs()
        ids = {j["id"] for j in jobs}
        assert ids == {id1, id2}

    def test_list_jobs_excludes_completed(self, sched):
        job_id = sched.add_job(func="generate_daily_report", params={})
        job = sched.get_job(job_id)
        job["status"] = "completed"
        assert sched.list_jobs() == []

    def test_cancel_job_pending(self, sched):
        job_id = sched.add_job(func="f1", params={})
        assert sched.cancel_job(job_id) is True
        assert sched.get_job(job_id)["status"] == "cancelled"

    def test_cancel_job_not_found(self, sched):
        assert sched.cancel_job("nope") is False

    def test_cancel_completed_job_fails(self, sched):
        job_id = sched.add_job(func="f1", params={})
        sched.get_job(job_id)["status"] = "completed"
        assert sched.cancel_job(job_id) is False

    def test_stats_empty(self, sched):
        stats = sched.get_stats()
        assert stats == {"total": 0, "pending": 0, "running": 0, "completed": 0, "failed": 0}

    def test_stats_mixed(self, sched):
        id1 = sched.add_job(func="f1", params={})
        id2 = sched.add_job(func="f2", params={})
        id3 = sched.add_job(func="f3", params={})
        sched.get_job(id1)["status"] = "completed"
        sched.get_job(id2)["status"] = "failed"
        stats = sched.get_stats()
        assert stats["total"] == 3
        assert stats["pending"] == 1
        assert stats["completed"] == 1
        assert stats["failed"] == 1

    def test_process_pending_jobs_unknown_func(self, sched):
        job_id = sched.add_job(func="nonexistent_func", params={}, run_at=datetime.now(timezone.utc) - timedelta(seconds=10))
        processed = sched.process_pending_jobs()
        assert processed == 1
        job = sched.get_job(job_id)
        assert job["status"] == "failed"
        assert "Unknown function" in job["error"]

    def test_process_pending_jobs_runs_task(self, sched):
        mock_fn = MagicMock(return_value={"success": True})
        with patch.dict(task_mod.TASK_REGISTRY, {"mock_task": mock_fn}):
            job_id = sched.add_job(func="mock_task", params={"a": 1}, run_at=datetime.now(timezone.utc) - timedelta(seconds=10))
            processed = sched.process_pending_jobs()
            assert processed == 1
            mock_fn.assert_called_once_with(a=1)
            job = sched.get_job(job_id)
            assert job["status"] == "completed"
            assert job["result"] == {"success": True}
            assert job["completed_at"] is not None

    def test_process_pending_job_with_exception(self, sched):
        def boom(**kw):
            raise RuntimeError("kaboom")
        with patch.dict(task_mod.TASK_REGISTRY, {"boom": boom}):
            job_id = sched.add_job(func="boom", params={}, run_at=datetime.now(timezone.utc) - timedelta(seconds=10))
            sched.process_pending_jobs()
            job = sched.get_job(job_id)
            assert job["status"] == "failed"
            assert "kaboom" in job["error"]

    def test_process_skips_future_jobs(self, sched):
        future = datetime.now(timezone.utc) + timedelta(hours=1)
        sched.add_job(func="generate_daily_report", params={}, run_at=future)
        processed = sched.process_pending_jobs()
        assert processed == 0

    def test_repeat_job_creates_new(self, sched):
        mock_fn = MagicMock(return_value={"success": True})
        with patch.dict(task_mod.TASK_REGISTRY, {"repeat_me": mock_fn}):
            job_id = sched.add_job(
                func="repeat_me",
                params={},
                run_at=datetime.now(timezone.utc) - timedelta(seconds=10),
                repeat=True,
                interval_seconds=60,
            )
            sched.process_pending_jobs()
            # Original completed
            assert sched.get_job(job_id)["status"] == "completed"
            # A new pending job was created
            pending = [j for j in sched._jobs.values() if j["status"] == "pending" and j["func_name"] == "repeat_me"]
            assert len(pending) == 1
            assert pending[0]["repeat"] is True

    def test_add_job_with_callable_func(self, sched):
        def my_func():
            pass
        job_id = sched.add_job(func=my_func, params={})
        job = sched.get_job(job_id)
        assert job["func_name"] == "my_func"


# ────────────────────────────────────────────────────────────
# 2. Task function tests (unit)
# ────────────────────────────────────────────────────────────

class TestTaskFunctions:
    def test_send_scheduled_outreach_no_db(self):
        result = task_mod.send_scheduled_outreach(lead_id=1, campaign_id=1, channel="email", message="hi")
        assert result["success"] is True

    def test_process_followup_reminders_no_db(self):
        result = task_mod.process_followup_reminders()
        assert result["success"] is True

    def test_execute_automation_rules_no_db(self):
        result = task_mod.execute_automation_rules(trigger_type="lead_created", context={})
        assert result["success"] is True

    def test_warmup_daily_send(self):
        result = task_mod.warmup_daily_send(domain_age_days=7)
        assert result["success"] is True
        assert result["daily_limit"] > 0

    def test_generate_daily_report_no_db(self):
        result = task_mod.generate_daily_report()
        assert result["success"] is True
        assert "report" in result

    def test_process_lead_scoring_no_db(self):
        result = task_mod.process_lead_scoring()
        assert result["success"] is True

    def test_task_registry_populated(self):
        expected = {
            "send_scheduled_outreach",
            "process_followup_reminders",
            "execute_automation_rules",
            "warmup_daily_send",
            "generate_daily_report",
            "process_lead_scoring",
        }
        assert expected.issubset(set(task_mod.TASK_REGISTRY.keys()))


# ────────────────────────────────────────────────────────────
# 3. API endpoint tests
# ────────────────────────────────────────────────────────────

class TestSchedulerAPI:
    """Test the /api/scheduler/* endpoints via the test client."""

    def test_health(self, client):
        resp = client.get("/api/scheduler/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "ok"
        assert data["scheduler"] == "healthy"

    def test_list_jobs_empty(self, client):
        resp = client.get("/api/scheduler/jobs")
        assert resp.status_code == 200
        data = resp.json()
        assert data["jobs"] == []
        assert data["count"] == 0

    def test_create_job(self, client):
        resp = client.post("/api/scheduler/jobs", json={
            "func_name": "generate_daily_report",
            "trigger_type": "manual",
            "params": {},
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["job_id"]
        assert data["func_name"] == "generate_daily_report"
        assert data["status"] == "pending"

    def test_get_job(self, client):
        create = client.post("/api/scheduler/jobs", json={"func_name": "generate_daily_report", "params": {}})
        job_id = create.json()["job_id"]
        resp = client.get(f"/api/scheduler/jobs/{job_id}")
        assert resp.status_code == 200
        assert resp.json()["id"] == job_id

    def test_get_job_not_found(self, client):
        resp = client.get("/api/scheduler/jobs/nonexistent-id")
        assert resp.status_code == 404

    def test_cancel_job(self, client):
        create = client.post("/api/scheduler/jobs", json={"func_name": "generate_daily_report", "params": {}})
        job_id = create.json()["job_id"]
        resp = client.delete(f"/api/scheduler/jobs/{job_id}")
        assert resp.status_code == 200
        assert resp.json()["cancelled"] is True

    def test_cancel_job_not_found(self, client):
        resp = client.delete("/api/scheduler/jobs/nonexistent-id")
        assert resp.status_code == 404

    def test_process_jobs(self, client):
        resp = client.post("/api/scheduler/process")
        assert resp.status_code == 200
        assert "processed" in resp.json()

    def test_stats(self, client):
        resp = client.get("/api/scheduler/stats")
        assert resp.status_code == 200
        data = resp.json()
        assert "total" in data
        assert "pending" in data

    def test_schedule_outreach(self, client):
        resp = client.post("/api/scheduler/schedule-outreach", json={
            "lead_id": 1,
            "campaign_id": 1,
            "channel": "email",
            "message": "Hello!",
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["scheduled"] is True
        assert data["job_id"]

    def test_schedule_followups(self, client):
        resp = client.post("/api/scheduler/schedule-followups")
        assert resp.status_code == 200
        assert resp.json()["scheduled"] is True

    def test_run_daily_report(self, client):
        resp = client.post("/api/scheduler/run-daily-report")
        assert resp.status_code == 200
        assert resp.json()["scheduled"] is True

    def test_create_job_with_run_at(self, client):
        future = (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat()
        resp = client.post("/api/scheduler/jobs", json={
            "func_name": "generate_daily_report",
            "params": {},
            "run_at": future,
        })
        assert resp.status_code == 200
        assert resp.json()["run_at"] is not None

    def test_create_and_process_job(self, client):
        client.post("/api/scheduler/jobs", json={"func_name": "generate_daily_report", "params": {}})
        resp = client.post("/api/scheduler/process")
        assert resp.status_code == 200
        assert resp.json()["processed"] == 1

    def test_list_jobs_after_create(self, client):
        client.post("/api/scheduler/jobs", json={"func_name": "generate_daily_report", "params": {}})
        resp = client.get("/api/scheduler/jobs")
        assert resp.json()["count"] == 1
