import asyncio
import base64
import sqlite3
import uuid

from fastapi.testclient import TestClient
from sqlalchemy import create_engine

import job_queue
import database.models as models
from database.models import SessionLocal, StoryboardFrame
import main
from main import app
from production_job_service import ProductionJobService

client = TestClient(app)
_IMAGE = "data:image/png;base64," + base64.b64encode(b"generated-image").decode("ascii")


def test_restart_resumes_only_incomplete_frames_and_persists_progress():
    project_response = client.post(
        "/projects",
        json={"name": "Resume Test", "description": "production-job recovery"},
    )
    assert project_response.status_code == 200
    project_id = project_response.json()["id"]
    first_id = str(uuid.uuid4())
    second_id = str(uuid.uuid4())
    db = SessionLocal()
    try:
        db.add_all([
            StoryboardFrame(
                id=first_id,
                project_id=project_id,
                scene_number=1,
                heading="INT. ROOM - DAY",
                description="Completed scene",
                image_path="data:image/png;base64,Y29tcGxldGU=",
                scene_characters="[]",
            ),
            StoryboardFrame(
                id=second_id,
                project_id=project_id,
                scene_number=2,
                heading="EXT. STREET - NIGHT",
                description="Pending scene",
                image_path=None,
                scene_characters="[]",
            ),
        ])
        db.commit()
    finally:
        db.close()

    job = job_queue.create_job(
        project_id,
        "batch_images",
        2,
        {"frame_ids": [first_id, second_id], "force": True, "score_preset": "cinematic_epic"},
    )
    job_id = job["id"]
    job_queue.update_job(
        job_id,
        status="running",
        completed_items=1,
        failed_items=1,
        completed_item_ids=[first_id],
        failed_item_ids=[second_id],
        current_label="Interrupted",
    )

    generated_frames = []

    class _Engine:
        async def generate_visual(self, **kwargs):
            generated_frames.append(kwargs["frame_description"])
            return {"image_url": _IMAGE, "reference_image_fallback_reason": None}

    service = ProductionJobService(
        engine_factory=lambda _db: (_Engine(), "oscar_prestige"),
        batch_semaphore=asyncio.Semaphore(1),
    )

    async def _resume_and_wait():
        resumed_count = await service.resume_interrupted_jobs()
        task = job_queue._ACTIVE_TASKS[job_id]
        await task
        return resumed_count

    assert asyncio.run(_resume_and_wait()) == 1
    assert generated_frames == ["Pending scene"]

    resumed = job_queue.get_job_state(job_id)
    assert resumed["status"] == "completed"
    assert resumed["completed_item_ids"] == sorted([first_id, second_id])
    assert resumed["failed_item_ids"] == []
    assert resumed["progress_pct"] == 100.0
    assert resumed["input_data"]["frame_ids"] == [first_id, second_id]

    db = SessionLocal()
    try:
        pending_frame = db.query(StoryboardFrame).filter(StoryboardFrame.id == second_id).first()
        assert pending_frame.image_path == _IMAGE
    finally:
        db.close()
        client.delete(f"/projects/{project_id}")


def test_frame_result_and_job_checkpoint_share_a_transaction():
    project_response = client.post(
        "/projects",
        json={"name": "Atomic Checkpoint Test", "description": "transactional frame checkpoint"},
    )
    project_id = project_response.json()["id"]
    try:
        frame_id = str(uuid.uuid4())
        db = SessionLocal()
        try:
            db.add(
                StoryboardFrame(
                    id=frame_id,
                    project_id=project_id,
                    scene_number=1,
                    heading="INT. STUDIO - DAY",
                    description="Atomic result",
                    scene_characters="[]",
                )
            )
            db.commit()
        finally:
            db.close()
        job = job_queue.create_job(
            project_id,
            "batch_images",
            1,
            {"frame_ids": [frame_id], "force": False, "score_preset": "cinematic_epic"},
        )

        db = SessionLocal()
        try:
            frame = db.query(StoryboardFrame).filter(StoryboardFrame.id == frame_id).first()
            frame.image_path = _IMAGE
            job_queue.update_job_in_session(
                db,
                job["id"],
                completed_items=1,
                completed_item_ids=[frame_id],
            )
            db.rollback()
        finally:
            db.close()

        state = job_queue.get_job_state(job["id"])
        assert state["completed_item_ids"] == []
        db = SessionLocal()
        try:
            frame = db.query(StoryboardFrame).filter(StoryboardFrame.id == frame_id).first()
            assert frame.image_path is None
        finally:
            db.close()
    finally:
        client.delete(f"/projects/{project_id}")


def test_existing_job_table_gets_resume_columns(tmp_path, monkeypatch):
    database_path = tmp_path / "legacy.sqlite"
    with sqlite3.connect(database_path) as connection:
        connection.execute(
            "CREATE TABLE production_jobs ("
            "id VARCHAR PRIMARY KEY, project_id VARCHAR NOT NULL, job_type VARCHAR NOT NULL, "
            "status VARCHAR, total_items INTEGER, completed_items INTEGER, failed_items INTEGER, "
            "current_label VARCHAR, result_json TEXT, error_message TEXT, created_at DATETIME, updated_at DATETIME)"
        )

    legacy_engine = create_engine(f"sqlite:///{database_path}")
    monkeypatch.setattr(models, "engine", legacy_engine)
    try:
        models.init_db()
        with legacy_engine.connect() as connection:
            columns = {
                row[1]
                for row in connection.exec_driver_sql("PRAGMA table_info(production_jobs)").fetchall()
            }
        assert {
            "input_json",
            "completed_item_ids_json",
            "failed_item_ids_json",
        } <= columns
    finally:
        legacy_engine.dispose()


def test_app_lifespan_requeues_persisted_jobs(monkeypatch):
    project_response = client.post(
        "/projects",
        json={"name": "Startup Resume Test", "description": "lifespan recovery"},
    )
    project_id = project_response.json()["id"]
    job = job_queue.create_job(
        project_id,
        "batch_images",
        1,
        {"frame_ids": ["persisted-frame"], "force": False, "score_preset": "cinematic_epic"},
    )
    job_id = job["id"]
    job_queue.update_job(job_id, status="running")
    observed_states = []

    async def _finish_recovered_job(recovered_job_id):
        observed_states.append(job_queue.get_job_state(recovered_job_id)["status"])
        job_queue.update_job(recovered_job_id, status="completed", current_label="Test recovery complete")

    monkeypatch.setattr(main.production_job_service, "_run_job", _finish_recovered_job)
    with TestClient(app) as lifespan_client:
        assert lifespan_client.get(f"/jobs/{job_id}").status_code == 200

    assert observed_states == ["queued"]
    assert job_queue.get_job(job_id)["status"] == "completed"
    client.delete(f"/projects/{project_id}")


def test_legacy_running_job_without_saved_inputs_is_failed_clearly():
    project_response = client.post(
        "/projects",
        json={"name": "Legacy Job Test", "description": "missing resume payload"},
    )
    project_id = project_response.json()["id"]
    job = job_queue.create_job(project_id, "batch_images", 1)
    job_queue.update_job(job["id"], status="running")

    assert job_queue.prepare_restart_jobs() == []
    recovered = job_queue.get_job(job["id"])
    assert recovered["status"] == "failed"
    assert "inputs are unavailable" in recovered["error_message"]
    client.delete(f"/projects/{project_id}")


def test_job_cancellation_sets_persistent_terminal_state_and_cooperative_flag():
    project_response = client.post(
        "/projects",
        json={"name": "Cancellation Test", "description": "cooperative cancellation"},
    )
    project_id = project_response.json()["id"]
    job = job_queue.create_job(
        project_id,
        "batch_images",
        1,
        {"frame_ids": ["frame"], "force": False, "score_preset": "cinematic_epic"},
    )
    job_id = job["id"]

    async def _cancel_active_job():
        task = asyncio.create_task(asyncio.sleep(0.01))
        job_queue.register_task(job_id, task)
        cancelled = job_queue.cancel_job(job_id)
        assert cancelled["status"] == "cancelled"
        assert job_queue.is_cancelled(job_id)
        await task

    asyncio.run(_cancel_active_job())
    assert job_queue.get_job(job_id)["status"] == "cancelled"
    job_queue.update_job(job_id, status="completed")
    assert job_queue.get_job(job_id)["status"] == "cancelled"
    client.delete(f"/projects/{project_id}")
