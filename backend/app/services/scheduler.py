"""Background job scheduler – in-memory singleton."""

from __future__ import annotations

import uuid
import logging
from datetime import datetime, timezone
from typing import Any, Callable, Optional

logger = logging.getLogger(__name__)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class JobScheduler:
    """Singleton in-memory background job scheduler."""

    _instance: Optional["JobScheduler"] = None

    def __new__(cls) -> "JobScheduler":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self) -> None:
        if self._initialized:
            return
        self._jobs: dict[str, dict[str, Any]] = {}
        self._initialized = True

    # ── helpers ──────────────────────────────────────────────

    @classmethod
    def reset(cls) -> None:
        """Reset the singleton (used in tests)."""
        cls._instance = None

    def _new_job(
        self,
        func_name: str,
        trigger_type: str,
        params: dict,
        run_at: Optional[datetime] = None,
        repeat: bool = False,
        interval_seconds: Optional[int] = None,
    ) -> dict[str, Any]:
        job_id = str(uuid.uuid4())
        return {
            "id": job_id,
            "func_name": func_name,
            "trigger_type": trigger_type,
            "params": params,
            "status": "pending",
            "run_at": run_at or _utcnow(),
            "repeat": repeat,
            "interval_seconds": interval_seconds,
            "completed_at": None,
            "error": None,
            "result": None,
            "created_at": _utcnow(),
        }

    # ── public API ──────────────────────────────────────────

    def add_job(
        self,
        func: Callable | str,
        trigger_type: str = "manual",
        params: Optional[dict] = None,
        run_at: Optional[datetime] = None,
        repeat: bool = False,
        interval_seconds: Optional[int] = None,
    ) -> str:
        """Create a new job and return its id."""
        func_name = func if isinstance(func, str) else getattr(func, "__name__", str(func))
        job = self._new_job(func_name, trigger_type, params or {}, run_at, repeat, interval_seconds)
        self._jobs[job["id"]] = job
        logger.info("Job added: %s (%s)", job["id"], func_name)
        return job["id"]

    def get_job(self, job_id: str) -> Optional[dict[str, Any]]:
        return self._jobs.get(job_id)

    def list_jobs(self) -> list[dict[str, Any]]:
        return [j for j in self._jobs.values() if j["status"] in ("pending", "running")]

    def cancel_job(self, job_id: str) -> bool:
        job = self._jobs.get(job_id)
        if job and job["status"] in ("pending", "running"):
            job["status"] = "cancelled"
            logger.info("Job cancelled: %s", job_id)
            return True
        return False

    def process_pending_jobs(self) -> int:
        """Iterate pending jobs, execute those past their ``run_at`` time.

        The actual function execution is handled by looking up the function
        name in the task registry (``app.services.tasks.TASK_REGISTRY``).
        """
        from app.services.tasks import TASK_REGISTRY

        now = _utcnow()
        processed = 0
        for job in list(self._jobs.values()):
            if job["status"] != "pending":
                continue
            if job["run_at"] and job["run_at"] > now:
                continue
            func = TASK_REGISTRY.get(job["func_name"])
            if func is None:
                job["status"] = "failed"
                job["error"] = f"Unknown function: {job['func_name']}"
                job["completed_at"] = _utcnow()
                processed += 1
                continue

            job["status"] = "running"
            try:
                result = func(**job.get("params", {}))
                job["status"] = "completed"
                job["result"] = result
            except Exception as exc:
                job["status"] = "failed"
                job["error"] = str(exc)
                logger.exception("Job %s failed", job["id"])
            finally:
                job["completed_at"] = _utcnow()
                processed += 1

            # Handle repeating jobs
            if job["repeat"] and job["interval_seconds"] and job["status"] == "completed":
                new_run_at = now + __import__("datetime").timedelta(seconds=job["interval_seconds"])
                self.add_job(
                    func=job["func_name"],
                    trigger_type=job["trigger_type"],
                    params=job["params"],
                    run_at=new_run_at,
                    repeat=True,
                    interval_seconds=job["interval_seconds"],
                )
        return processed

    def get_stats(self) -> dict[str, int]:
        stats: dict[str, int] = {"total": len(self._jobs), "pending": 0, "running": 0, "completed": 0, "failed": 0}
        for job in self._jobs.values():
            status = job.get("status", "pending")
            if status in stats:
                stats[status] += 1
        return stats


# Module-level convenience singleton
scheduler = JobScheduler()
