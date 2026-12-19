"""
CineMatrix Studio — Resumable & Cancelable Production Job Queue (ARCH-01).
Tracks long-running batch image renders and 24 FPS Master Animatic Reel builds
in SQLite (`production_jobs`), with cooperative cancellation and live SSE events.
"""
from __future__ import annotations

import asyncio
import json
import logging
import uuid
from typing import Any, Dict, Optional

try:
    from database.models import ProductionJob, SessionLocal  # type: ignore
    from time_utils import utc_now  # type: ignore
except ImportError:
    from backend.database.models import ProductionJob, SessionLocal  # type: ignore
    from backend.time_utils import utc_now  # type: ignore

logger = logging.getLogger("storyboard.jobs")

_ACTIVE_TASKS: Dict[str, asyncio.Task] = {}
_CANCEL_FLAGS: Dict[str, bool] = {}


def serialize_job(job: ProductionJob) -> Dict[str, Any]:
    try:
        result = json.loads(job.result_json or "{}")
    except Exception:
        result = {}
    return {
        "id": job.id,
        "project_id": job.project_id,
        "job_type": job.job_type,
        "status": job.status,
        "total_items": job.total_items or 0,
        "completed_items": job.completed_items or 0,
        "failed_items": job.failed_items or 0,
        "progress_pct": round(
            ((job.completed_items or 0) / max(1, job.total_items or 1)) * 100.0, 1
        ) if (job.total_items or 0) > 0 else 0.0,
        "current_label": job.current_label or "",
        "result": result,
        "error_message": job.error_message or "",
        "created_at": job.created_at.isoformat() if job.created_at else None,
        "updated_at": job.updated_at.isoformat() if job.updated_at else None,
    }


def create_job(project_id: str, job_type: str, total_items: int) -> Dict[str, Any]:
    db = SessionLocal()
    try:
        job = ProductionJob(
            id=str(uuid.uuid4()),
            project_id=project_id,
            job_type=job_type,
            status="queued",
            total_items=total_items,
            completed_items=0,
            failed_items=0,
            current_label="Queued",
            result_json="{}",
            error_message="",
            created_at=utc_now(),
            updated_at=utc_now(),
        )
        db.add(job)
        db.commit()
        db.refresh(job)
        _CANCEL_FLAGS[job.id] = False
        return serialize_job(job)
    finally:
        db.close()


def update_job(
    job_id: str,
    *,
    status: Optional[str] = None,
    completed_items: Optional[int] = None,
    failed_items: Optional[int] = None,
    current_label: Optional[str] = None,
    result: Optional[Dict[str, Any]] = None,
    error_message: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    db = SessionLocal()
    try:
        job = db.query(ProductionJob).filter(ProductionJob.id == job_id).first()
        if not job:
            return None
        if status is not None:
            job.status = status
        if completed_items is not None:
            job.completed_items = completed_items
        if failed_items is not None:
            job.failed_items = failed_items
        if current_label is not None:
            job.current_label = current_label
        if result is not None:
            job.result_json = json.dumps(result)
        if error_message is not None:
            job.error_message = error_message
        job.updated_at = utc_now()
        db.commit()
        db.refresh(job)
        return serialize_job(job)
    finally:
        db.close()


def get_job(job_id: str) -> Optional[Dict[str, Any]]:
    db = SessionLocal()
    try:
        job = db.query(ProductionJob).filter(ProductionJob.id == job_id).first()
        return serialize_job(job) if job else None
    finally:
        db.close()


def is_cancelled(job_id: str) -> bool:
    return bool(_CANCEL_FLAGS.get(job_id, False))


def cancel_job(job_id: str) -> Optional[Dict[str, Any]]:
    _CANCEL_FLAGS[job_id] = True
    task = _ACTIVE_TASKS.get(job_id)
    if task and not task.done():
        task.cancel()
    return update_job(job_id, status="cancelled", current_label="Cancelled by creator")


def register_task(job_id: str, task: asyncio.Task) -> None:
    _ACTIVE_TASKS[job_id] = task

    def _cleanup(_t: asyncio.Task) -> None:
        _ACTIVE_TASKS.pop(job_id, None)

    task.add_done_callback(_cleanup)
