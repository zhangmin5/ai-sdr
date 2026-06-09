"""Scheduler API router – job management and task triggers."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.services.scheduler import JobScheduler

router = APIRouter()


def _sched() -> JobScheduler:
    """Always fetch the current singleton instance."""
    return JobScheduler()


# ── Request / Response schemas ─────────────────────────────

class CreateJobRequest(BaseModel):
    func_name: str
    trigger_type: str = "manual"
    params: dict = Field(default_factory=dict)
    run_at: Optional[str] = None  # ISO-8601
    repeat: bool = False
    interval_seconds: Optional[int] = None


class ScheduleOutreachRequest(BaseModel):
    lead_id: int
    campaign_id: int
    channel: str = "email"
    message: str = ""
    run_at: Optional[str] = None


class JobResponse(BaseModel):
    job_id: str
    func_name: str
    status: str
    run_at: Optional[str] = None
    created_at: Optional[str] = None


def _parse_dt(value: Optional[str]) -> Optional[datetime]:
    if value is None:
        return None
    try:
        return datetime.fromisoformat(value)
    except (TypeError, ValueError):
        return None


# ── Endpoints ──────────────────────────────────────────────

@router.get("/health")
def scheduler_health():
    """Health check for the scheduler subsystem."""
    stats = _sched().get_stats()
    return {"status": "ok", "scheduler": "healthy", "stats": stats}


@router.get("/jobs")
def list_jobs():
    """List all pending/running jobs."""
    sched = _sched()
    jobs = sched.list_jobs()
    return {"jobs": jobs, "count": len(jobs)}


@router.post("/jobs", response_model=JobResponse)
def create_job(req: CreateJobRequest):
    """Create a new scheduled job."""
    sched = _sched()
    run_at = _parse_dt(req.run_at)
    job_id = sched.add_job(
        func=req.func_name,
        trigger_type=req.trigger_type,
        params=req.params,
        run_at=run_at,
        repeat=req.repeat,
        interval_seconds=req.interval_seconds,
    )
    job = sched.get_job(job_id)
    return JobResponse(
        job_id=job["id"],
        func_name=job["func_name"],
        status=job["status"],
        run_at=job["run_at"].isoformat() if job.get("run_at") else None,
        created_at=job["created_at"].isoformat() if job.get("created_at") else None,
    )


@router.get("/jobs/{job_id}")
def get_job(job_id: str):
    """Get the status of a specific job."""
    job = _sched().get_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


@router.delete("/jobs/{job_id}")
def cancel_job(job_id: str):
    """Cancel a pending or running job."""
    ok = _sched().cancel_job(job_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Job not found or not cancellable")
    return {"cancelled": True, "job_id": job_id}


@router.post("/process")
def process_jobs():
    """Manually trigger processing of pending jobs (useful for testing)."""
    processed = _sched().process_pending_jobs()
    return {"processed": processed}


@router.get("/stats")
def scheduler_stats():
    """Return scheduler statistics."""
    return _sched().get_stats()


@router.post("/schedule-outreach")
def schedule_outreach(req: ScheduleOutreachRequest, db: Session = Depends(get_db)):
    """Schedule an outreach send for a lead."""
    run_at = _parse_dt(req.run_at)
    params = {
        "lead_id": req.lead_id,
        "campaign_id": req.campaign_id,
        "channel": req.channel,
        "message": req.message,
    }
    job_id = _sched().add_job(
        func="send_scheduled_outreach",
        trigger_type="scheduled_outreach",
        params=params,
        run_at=run_at,
    )
    return {"scheduled": True, "job_id": job_id, "lead_id": req.lead_id, "campaign_id": req.campaign_id}


@router.post("/schedule-followups")
def schedule_followups(db: Session = Depends(get_db)):
    """Process all pending followup reminders."""
    result = _sched().add_job(
        func="process_followup_reminders",
        trigger_type="followup_check",
        params={},
    )
    return {"scheduled": True, "job_id": result}


@router.post("/run-daily-report")
def run_daily_report(db: Session = Depends(get_db)):
    """Generate and store the daily report."""
    job_id = _sched().add_job(
        func="generate_daily_report",
        trigger_type="daily_report",
        params={},
    )
    return {"scheduled": True, "job_id": job_id}
