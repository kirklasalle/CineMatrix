"""Production-job orchestration and restart recovery."""
from __future__ import annotations

import asyncio
import json
import logging
from typing import Any, Callable, Dict, List, Optional, Set, Tuple

from fastapi import HTTPException

try:
    import job_queue  # type: ignore
    from database.models import Character, Project, SessionLocal, StoryboardFrame  # type: ignore
    from security_utils import (  # type: ignore
        MAX_BATCH_FRAMES,
        clamp_duration,
        sanitize_filename_slug,
    )
    from storyboard_engine import StoryboardEngine  # type: ignore
    from video_engine import MOTION_PRESETS, VideoEngine, resolve_video_output_path  # type: ignore
except ImportError:
    from backend import job_queue  # type: ignore
    from backend.database.models import Character, Project, SessionLocal, StoryboardFrame  # type: ignore
    from backend.security_utils import (  # type: ignore
        MAX_BATCH_FRAMES,
        clamp_duration,
        sanitize_filename_slug,
    )
    from backend.storyboard_engine import StoryboardEngine  # type: ignore
    from backend.video_engine import MOTION_PRESETS, VideoEngine, resolve_video_output_path  # type: ignore

logger = logging.getLogger("storyboard.jobs")

EngineFactory = Callable[[Any], Tuple[StoryboardEngine, str]]


class ProductionJobService:
    def __init__(
        self,
        engine_factory: EngineFactory,
        batch_semaphore: asyncio.Semaphore,
        max_frames: int = MAX_BATCH_FRAMES,
    ):
        self._engine_factory = engine_factory
        self._batch_semaphore = batch_semaphore
        self._max_frames = max_frames

    async def start_job(
        self,
        project_id: str,
        job_type: str,
        *,
        force: bool = False,
        score_preset: str = "cinematic_epic",
    ) -> Dict[str, Any]:
        db = SessionLocal()
        try:
            project = db.query(Project).filter(Project.id == project_id).first()
            if not project:
                raise HTTPException(status_code=404, detail="Project not found")
            frames = (
                db.query(StoryboardFrame)
                .filter(StoryboardFrame.project_id == project_id)
                .order_by(StoryboardFrame.scene_number.asc())
                .limit(self._max_frames)
                .all()
            )
            if not frames:
                raise HTTPException(status_code=404, detail="No storyboard frames found for this project.")
            storyboard_style = None
            if job_type == "batch_images":
                _, storyboard_style = self._engine_factory(db)
            input_data = {
                "frame_ids": [frame.id for frame in frames],
                "force": force,
                "score_preset": score_preset,
                "storyboard_style": storyboard_style,
            }
        finally:
            db.close()

        job = job_queue.create_job(project_id, job_type, len(input_data["frame_ids"]), input_data)
        self._schedule(job["id"])
        return job

    async def resume_interrupted_jobs(self) -> int:
        jobs = job_queue.prepare_restart_jobs()
        for job in jobs:
            if job["job_type"] not in ("batch_images", "batch_animatics"):
                job_queue.update_job(
                    job["id"],
                    status="failed",
                    current_label="Unsupported job type",
                    error_message=f"Cannot resume unsupported job type: {job['job_type']}",
                )
                continue
            self._schedule(job["id"])
        return len(jobs)

    def _schedule(self, job_id: str) -> None:
        if job_queue.has_active_task(job_id):
            return
        task = asyncio.create_task(self._run_job(job_id))
        job_queue.register_task(job_id, task)

    async def _run_job(self, job_id: str) -> None:
        async with self._batch_semaphore:
            db = SessionLocal()
            try:
                job = job_queue.get_job_state(job_id)
                if not job:
                    logger.error("JOB %s disappeared before execution", job_id)
                    return
                if job["status"] == "cancelled":
                    return
                job_queue.update_job(job_id, status="running", current_label="Starting...")
                await self._execute_job(db, job)
            except asyncio.CancelledError:
                job_queue.update_job(job_id, status="cancelled", current_label="Cancelled")
            except Exception as exc:
                logger.exception("JOB %s failed", job_id)
                job_queue.update_job(
                    job_id,
                    status="failed",
                    error_message=str(exc)[:1000],
                    current_label="Failed",
                )
            finally:
                db.close()

    async def _execute_job(self, db: Any, job: Dict[str, Any]) -> None:
        job_id = job["id"]
        project_id = job["project_id"]
        job_type = job["job_type"]
        inputs = job["input_data"]
        frame_ids = inputs.get("frame_ids")
        if not isinstance(frame_ids, list) or not frame_ids:
            raise ValueError("Persisted production job has no frame IDs")
        frame_ids = [str(frame_id) for frame_id in frame_ids]

        project = db.query(Project).filter(Project.id == project_id).first()
        if not project:
            raise ValueError("Project no longer exists")
        frames_by_id = {
            frame.id: frame
            for frame in db.query(StoryboardFrame)
            .filter(StoryboardFrame.project_id == project_id, StoryboardFrame.id.in_(frame_ids))
            .all()
        }
        missing_ids = [frame_id for frame_id in frame_ids if frame_id not in frames_by_id]
        if missing_ids:
            raise ValueError(f"{len(missing_ids)} saved storyboard frame(s) no longer exist")
        frames = [frames_by_id[frame_id] for frame_id in frame_ids]
        completed_ids: Set[str] = set(job["completed_item_ids"]).intersection(frame_ids)
        failed_ids: Set[str] = set()
        completed_count = len(completed_ids)
        force = bool(inputs.get("force", False))
        score_preset = inputs.get("score_preset", "cinematic_epic")

        if job_type == "batch_images":
            engine, current_style = self._engine_factory(db)
            style = inputs.get("storyboard_style") or current_style
            profiles = self._character_profiles(db, project_id)
            reference_conditioned_frames = 0
            reference_fallbacks = []
            for frame in frames:
                if frame.id in completed_ids:
                    continue
                if job_queue.is_cancelled(job_id):
                    return
                job_queue.update_job(
                    job_id,
                    completed_items=completed_count,
                    failed_items=len(failed_ids),
                    completed_item_ids=list(completed_ids),
                    failed_item_ids=list(failed_ids),
                    current_label=f"Rendering Scene {frame.scene_number}",
                )
                try:
                    if not frame.image_path or force:
                        result = await engine.generate_visual(
                            frame_description=frame.description or "Cinematic scene",
                            genre="drama",
                            storyboard_style=style,
                            character_profiles=self._profiles_for_frame(frame, profiles),
                        )
                        frame.image_path = result.get("image_url")
                        if result.get("reference_images_used", 0):
                            reference_conditioned_frames += 1
                        if result.get("reference_image_fallback_reason"):
                            reference_fallbacks.append({
                                "scene_number": frame.scene_number,
                                "reason": result["reference_image_fallback_reason"],
                            })
                            logger.warning(
                                "JOB %s scene %s used text-only character consistency: %s",
                                job_id,
                                frame.scene_number,
                                result["reference_image_fallback_reason"],
                            )
                    completed_ids.add(frame.id)
                    failed_ids.discard(frame.id)
                except Exception:
                    logger.exception("JOB %s image generation failed for frame %s", job_id, frame.id)
                    failed_ids.add(frame.id)
                completed_count = len(completed_ids)
                job_queue.update_job_in_session(
                    db,
                    job_id,
                    completed_items=completed_count,
                    failed_items=len(failed_ids),
                    completed_item_ids=list(completed_ids),
                    failed_item_ids=list(failed_ids),
                )
                db.commit()
        elif job_type == "batch_animatics":
            for frame in frames:
                if frame.id in completed_ids:
                    continue
                if job_queue.is_cancelled(job_id):
                    return
                job_queue.update_job(
                    job_id,
                    completed_items=completed_count,
                    failed_items=len(failed_ids),
                    completed_item_ids=list(completed_ids),
                    failed_item_ids=list(failed_ids),
                    current_label=f"Animating Scene {frame.scene_number}",
                )
                motion = frame.motion_preset if frame.motion_preset in MOTION_PRESETS else "dolly_in"
                duration = clamp_duration(frame.video_duration or 3.5, min_s=0.5, max_s=15.0, default=3.5)
                filename = f"animatic_{sanitize_filename_slug(frame.id, f'frame-{frame.scene_number}')}_{motion}.mp4"
                try:
                    frame.video_status = "generating"
                    db.commit()
                    await asyncio.to_thread(
                        VideoEngine.generate_frame_animatic,
                        image_source=frame.image_path,
                        motion_preset=motion,
                        duration=duration,
                        output_filename=filename,
                    )
                    frame.video_path = f"/static/videos/{filename}"
                    frame.video_status = "ready"
                    completed_ids.add(frame.id)
                    failed_ids.discard(frame.id)
                except Exception:
                    logger.exception("JOB %s animatic generation failed for frame %s", job_id, frame.id)
                    frame.video_status = "failed"
                    failed_ids.add(frame.id)
                completed_count = len(completed_ids)
                job_queue.update_job_in_session(
                    db,
                    job_id,
                    completed_items=completed_count,
                    failed_items=len(failed_ids),
                    completed_item_ids=list(completed_ids),
                    failed_item_ids=list(failed_ids),
                )
                db.commit()

            if job_queue.is_cancelled(job_id):
                return
            job_queue.update_job(job_id, current_label="Compiling H.264 Master Reel")
            frame_dicts = [
                {
                    "id": frame.id,
                    "scene_number": frame.scene_number,
                    "heading": frame.heading,
                    "shot_type": frame.shot_type,
                    "description": frame.description,
                    "image_path": frame.image_path,
                    "motion_preset": frame.motion_preset if frame.motion_preset in MOTION_PRESETS else "dolly_in",
                }
                for frame in frames
            ]
            reel_bytes = await asyncio.to_thread(
                VideoEngine.compile_master_reel,
                project_name=project.name or "Storyboard Project",
                frames=frame_dicts,
                score_preset=score_preset,
            )
            reel_file = f"master_reel_{sanitize_filename_slug(project_id, 'project')}.mp4"
            reel_path = resolve_video_output_path(reel_file)
            await asyncio.to_thread(reel_path.write_bytes, reel_bytes)
            result = {
                "master_reel_url": f"/static/videos/{reel_file}",
                "animated_count": completed_count,
                "failed_items": len(failed_ids),
            }
        else:
            raise ValueError(f"Unsupported production job type: {job_type}")

        if job_queue.is_cancelled(job_id):
            return
        if job_type == "batch_images":
            result = {
                "rendered_count": completed_count,
                "total_frames": len(frames),
                "reference_conditioned_frames": reference_conditioned_frames,
                "reference_image_fallbacks": reference_fallbacks,
            }
        job_queue.update_job(
            job_id,
            status="completed",
            completed_items=completed_count,
            failed_items=len(failed_ids),
            completed_item_ids=list(completed_ids),
            failed_item_ids=list(failed_ids),
            current_label="Production job complete",
            result=result,
        )

    @staticmethod
    def _character_profiles(db: Any, project_id: str) -> List[Dict[str, Any]]:
        return [
            {
                "name": character.name,
                "visual_prompt": character.visual_prompt
                or f"{character.name}, {character.description or ''}, signature wardrobe: {character.wardrobe or ''}",
                "reference_image": character.turnaround_image or character.reference_image,
                "is_lead": bool(character.is_lead),
            }
            for character in db.query(Character).filter(Character.project_id == project_id).all()
        ]

    @staticmethod
    def _profiles_for_frame(frame: StoryboardFrame, profiles: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        try:
            names = json.loads(frame.scene_characters or "[]")
        except (TypeError, json.JSONDecodeError):
            logger.warning("Frame %s has invalid scene-character metadata", frame.id)
            names = []
        if not isinstance(names, list):
            logger.warning("Frame %s scene-character metadata is not a list", frame.id)
            names = []
        if names:
            matched = [profile for profile in profiles if profile["name"] in names]
            if matched:
                return matched[:3]
        leads = [profile for profile in profiles if profile["is_lead"]]
        return (leads or profiles)[:3]
