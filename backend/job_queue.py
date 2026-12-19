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
from typing import Any, Dict, List, Optional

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
            (min(
                job.total_items or 0,
                (job.completed_items or 0) + (job.failed_items or 0),
            ) / max(1, job.total_items or 1)) * 100.0,
            1,
        ) if (job.total_items or 0) > 0 else 0.0,
        "current_label": job.current_label or "",
        "result": result,
        "error_message": job.error_message or "",
        "created_at": job.created_at.isoformat() if job.created_at else None,
        "updated_at": job.updated_at.isoformat() if job.updated_at else None,
    }


def create_job(
    project_id: str,
    job_type: str,
    total_items: int,
    input_data: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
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
            input_json=json.dumps(input_data or {}),
            completed_item_ids_json="[]",
            failed_item_ids_json="[]",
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
    completed_item_ids: Optional[List[str]] = None,
    failed_item_ids: Optional[List[str]] = None,
) -> Optional[Dict[str, Any]]:
    db = SessionLocal()
    try:
        job = db.query(ProductionJob).filter(ProductionJob.id == job_id).first()
        if not job:
            return None
        if not _apply_job_update(
            job,
            status=status,
            completed_items=completed_items,
            failed_items=failed_items,
            current_label=current_label,
            result=result,
            error_message=error_message,
            completed_item_ids=completed_item_ids,
            failed_item_ids=failed_item_ids,
        ):
            return serialize_job(job)
        db.commit()
        db.refresh(job)
        return serialize_job(job)
    finally:
        db.close()


def _apply_job_update(
    job: ProductionJob,
    *,
    status: Optional[str] = None,
    completed_items: Optional[int] = None,
    failed_items: Optional[int] = None,
    current_label: Optional[str] = None,
    result: Optional[Dict[str, Any]] = None,
    error_message: Optional[str] = None,
    completed_item_ids: Optional[List[str]] = None,
    failed_item_ids: Optional[List[str]] = None,
) -> bool:
    if job.status in ("completed", "failed", "cancelled") and status != job.status:
        return False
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
    if completed_item_ids is not None:
        job.completed_item_ids_json = json.dumps(sorted(set(completed_item_ids)))
    if failed_item_ids is not None:
        job.failed_item_ids_json = json.dumps(sorted(set(failed_item_ids)))
    if error_message is not None:
        job.error_message = error_message
    job.updated_at = utc_now()
    return True


def update_job_in_session(
    db: Any,
    job_id: str,
    **updates: Any,
) -> Optional[Dict[str, Any]]:
    job = db.query(ProductionJob).filter(ProductionJob.id == job_id).first()
    if not job:
        return None
    if not _apply_job_update(job, **updates):
        return serialize_job(job)
    db.flush()
    return serialize_job(job)


def get_job(job_id: str) -> Optional[Dict[str, Any]]:
    db = SessionLocal()
    try:
        job = db.query(ProductionJob).filter(ProductionJob.id == job_id).first()
        return serialize_job(job) if job else None
    finally:
        db.close()


def get_job_state(job_id: str) -> Optional[Dict[str, Any]]:
    db = SessionLocal()
    try:
        job = db.query(ProductionJob).filter(ProductionJob.id == job_id).first()
        if not job:
            return None
        try:
            input_data = json.loads(job.input_json or "{}")
            completed_item_ids = json.loads(job.completed_item_ids_json or "[]")
            failed_item_ids = json.loads(job.failed_item_ids_json or "[]")
        except json.JSONDecodeError:
            logger.exception("JOB %s has invalid persisted resume data", job_id)
            raise
        if not isinstance(input_data, dict) or not isinstance(completed_item_ids, list) or not isinstance(failed_item_ids, list):
            raise ValueError(f"Job {job_id} has invalid persisted resume data")
        return {
            **serialize_job(job),
            "input_data": input_data,
            "completed_item_ids": completed_item_ids,
            "failed_item_ids": failed_item_ids,
        }
    finally:
        db.close()


def prepare_restart_jobs() -> List[Dict[str, Any]]:
    db = SessionLocal()
    try:
        jobs = (
            db.query(ProductionJob)
            .filter(ProductionJob.status.in_(("queued", "running")))
            .order_by(ProductionJob.created_at.asc())
            .all()
        )
        resumable = []
        for job in jobs:
            if has_active_task(job.id):
                continue
            try:
                input_data = json.loads(job.input_json or "{}")
            except json.JSONDecodeError:
                logger.exception("JOB %s cannot resume because its input data is invalid", job.id)
                input_data = None
            if not isinstance(input_data, dict) or not isinstance(input_data.get("frame_ids"), list):
                job.status = "failed"
                job.current_label = "Cannot resume legacy job"
                job.error_message = "Persisted job inputs are unavailable; start a new production job."
                job.updated_at = utc_now()
                continue
            job.status = "queued"
            job.failed_items = 0
            job.failed_item_ids_json = "[]"
            job.current_label = "Resuming after restart"
            job.error_message = ""
            job.updated_at = utc_now()
            _CANCEL_FLAGS[job.id] = False
            resumable.append({
                "id": job.id,
                "project_id": job.project_id,
                "job_type": job.job_type,
                "input_data": input_data,
            })
        db.commit()
        return resumable
    finally:
        db.close()


def is_cancelled(job_id: str) -> bool:
    return bool(_CANCEL_FLAGS.get(job_id, False))


def cancel_job(job_id: str) -> Optional[Dict[str, Any]]:
    db = SessionLocal()
    try:
        updated_count = (
            db.query(ProductionJob)
            .filter(
                ProductionJob.id == job_id,
                ProductionJob.status.in_(("queued", "running")),
            )
            .update(
                {
                    ProductionJob.status: "cancelled",
                    ProductionJob.current_label: "Cancelled by creator",
                    ProductionJob.updated_at: utc_now(),
                },
                synchronize_session=False,
            )
        )
        db.commit()
        if updated_count:
            _CANCEL_FLAGS[job_id] = True
        job = db.query(ProductionJob).filter(ProductionJob.id == job_id).first()
        return serialize_job(job) if job else None
    finally:
        db.close()


def register_task(job_id: str, task: asyncio.Task) -> None:
    _ACTIVE_TASKS[job_id] = task

    def _cleanup(_t: asyncio.Task) -> None:
        _ACTIVE_TASKS.pop(job_id, None)
        _CANCEL_FLAGS.pop(job_id, None)

    task.add_done_callback(_cleanup)


def has_active_task(job_id: str) -> bool:
    task = _ACTIVE_TASKS.get(job_id)
    return bool(task and not task.done())
