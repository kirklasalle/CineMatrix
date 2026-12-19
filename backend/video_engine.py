"""
CineMatrix Studio — Video & Animatic Generation Engine (Phase 4).
Generates 16:9 cinematic motion animatics from static storyboard frames and compiles
master video reels with strict path containment, SSRF/static-dir guards,
aspect-ratio-preserving scaling, and leak-free temporary file cleanup.
"""
import base64
import logging
import math
import os
import shutil
import subprocess
import tempfile
from io import BytesIO
from pathlib import Path
from typing import Any, Dict, List, Optional

import cv2
import httpx
import numpy as np
from PIL import Image, ImageDraw, ImageOps

try:
    from security_utils import (  # type: ignore
        clamp_duration,
        validate_external_image_url,
        validate_static_file_path,
    )
except ImportError:
    from backend.security_utils import (  # type: ignore
        clamp_duration,
        validate_external_image_url,
        validate_static_file_path,
    )

logger = logging.getLogger(__name__)

MOTION_PRESETS = {
    "dolly_in": {
        "name": "Dolly In (Push)",
        "description": "Slow, dramatic camera push towards subject",
        "zoom_start": 1.0,
        "zoom_end": 1.18,
        "pan_x": 0.0,
        "pan_y": 0.0,
    },
    "dolly_out": {
        "name": "Dolly Out (Pull)",
        "description": "Expansive pull-back revealing the scene environment",
        "zoom_start": 1.18,
        "zoom_end": 1.0,
        "pan_x": 0.0,
        "pan_y": 0.0,
    },
    "pan_left": {
        "name": "Cinematic Pan Left",
        "description": "Smooth lateral camera movement from right to left",
        "zoom_start": 1.12,
        "zoom_end": 1.12,
        "pan_x": 0.08,
        "pan_y": 0.0,
    },
    "pan_right": {
        "name": "Cinematic Pan Right",
        "description": "Smooth lateral camera movement from left to right",
        "zoom_start": 1.12,
        "zoom_end": 1.12,
        "pan_x": -0.08,
        "pan_y": 0.0,
    },
    "handheld": {
        "name": "Handheld Camera Tension",
        "description": "Organic camera breathing with subtle micro-movement",
        "zoom_start": 1.06,
        "zoom_end": 1.08,
        "pan_x": 0.02,
        "pan_y": 0.02,
    },
    "slow_motion": {
        "name": "Slow-Motion Ambient Drift",
        "description": "Dreamlike floating camera with subtle parallax",
        "zoom_start": 1.02,
        "zoom_end": 1.08,
        "pan_x": 0.02,
        "pan_y": -0.02,
    },
}

STATIC_DIR = Path(os.environ.get("CINEMATRIX_STATIC_DIR") or (Path(__file__).parent / "static"))
VIDEO_DIR = STATIC_DIR / "videos"
VIDEO_DIR.mkdir(parents=True, exist_ok=True)


def resolve_video_output_path(output_filename: str, target_dir: Optional[Path] = None) -> Path:
    """Resolve an output video filename strictly inside target_dir (default VIDEO_DIR)."""
    if not output_filename or not isinstance(output_filename, str):
        raise ValueError("output_filename must be a non-empty string.")
    if os.path.isabs(output_filename) or "/" in output_filename or "\\" in output_filename or ".." in output_filename:
        raise ValueError(f"Invalid output video filename: {output_filename!r}")
    base = (target_dir or VIDEO_DIR).resolve()
    base.mkdir(parents=True, exist_ok=True)
    candidate = (base / output_filename).resolve()
    if not candidate.is_relative_to(base):
        raise ValueError(f"Video output path escapes target directory: {output_filename!r}")
    return candidate


class VideoEngine:
    """Master video and animatics synthesis engine."""

    @staticmethod
    def _find_ffmpeg() -> Optional[str]:
        """Locate ffmpeg via imageio-ffmpeg (bundled) or system PATH."""
        try:
            import imageio_ffmpeg  # type: ignore
            exe = imageio_ffmpeg.get_ffmpeg_exe()
            if exe and os.path.exists(exe):
                return exe
        except Exception:
            pass
        return shutil.which("ffmpeg")

    @staticmethod
    def _finalize_h264_mp4(
        raw_mp4_path: str,
        final_mp4_path: str,
        audio_wav_bytes: Optional[bytes] = None,
    ) -> str:
        """
        Transcode raw OpenCV MP4 to browser-universal H.264 (yuv420p + faststart)
        and optionally mux a 44.1 kHz stereo WAV track into AAC audio.
        Falls back gracefully to the raw MP4 if ffmpeg is unavailable.
        """
        ffmpeg_exe = VideoEngine._find_ffmpeg()
        if not ffmpeg_exe:
            if raw_mp4_path != final_mp4_path:
                shutil.copyfile(raw_mp4_path, final_mp4_path)
            return final_mp4_path

        with tempfile.TemporaryDirectory(prefix="cinematrix-mux-") as mux_dir:
            tmp_out = os.path.join(mux_dir, "out.mp4")
            cmd: List[str] = [ffmpeg_exe, "-y", "-i", raw_mp4_path]

            if audio_wav_bytes:
                wav_path = os.path.join(mux_dir, "score.wav")
                with open(wav_path, "wb") as wf:
                    wf.write(audio_wav_bytes)
                cmd.extend([
                    "-i", wav_path,
                    "-c:v", "libx264",
                    "-preset", "veryfast",
                    "-crf", "22",
                    "-pix_fmt", "yuv420p",
                    "-c:a", "aac",
                    "-b:a", "192k",
                    "-shortest",
                    "-movflags", "+faststart",
                    tmp_out,
                ])
            else:
                cmd.extend([
                    "-c:v", "libx264",
                    "-preset", "veryfast",
                    "-crf", "22",
                    "-pix_fmt", "yuv420p",
                    "-an",
                    "-movflags", "+faststart",
                    tmp_out,
                ])

            try:
                res = subprocess.run(
                    cmd,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.PIPE,
                    timeout=120,
                    check=False,
                )
                if res.returncode == 0 and os.path.exists(tmp_out) and os.path.getsize(tmp_out) > 0:
                    shutil.move(tmp_out, final_mp4_path)
                    return final_mp4_path
                logger.warning(
                    "ANIMATIC: ffmpeg transcode returned %s; keeping raw OpenCV MP4 (%s)",
                    res.returncode,
                    (res.stderr or b"").decode("utf-8", errors="ignore")[:240],
                )
            except Exception as exc:
                logger.warning("ANIMATIC: ffmpeg transcode skipped (%s); keeping raw OpenCV MP4", exc)

        if raw_mp4_path != final_mp4_path and os.path.exists(raw_mp4_path):
            shutil.copyfile(raw_mp4_path, final_mp4_path)
        return final_mp4_path

    @staticmethod
    def _fetch_image(image_source: Optional[str]) -> Image.Image:
        """Universal image loader with SSRF and static-directory containment."""
        if not image_source:
            return VideoEngine._generate_placeholder_image("Scene Visual Frame")

        try:
            clean = image_source.strip()
            # 1. Base64 Data URI
            if clean.startswith("data:image"):
                base64_data = clean.split(",", 1)[1]
                image_bytes = base64.b64decode(base64_data)
                return Image.open(BytesIO(image_bytes)).convert("RGB")

            # 2. Remote HTTP/HTTPS URL (SSRF-validated, no blind redirects)
            if clean.startswith(("http://", "https://")):
                safe_url = validate_external_image_url(clean)
                with httpx.Client(timeout=10.0, follow_redirects=False) as client:
                    resp = client.get(safe_url)
                    if resp.status_code == 200 and resp.content:
                        return Image.open(BytesIO(resp.content)).convert("RGB")
                    logger.warning("Remote image fetch failed with status %s", resp.status_code)

            # 3. Local File Path (strictly confined to STATIC_DIR)
            static_file = validate_static_file_path(clean, STATIC_DIR)
            if static_file is not None:
                return Image.open(static_file).convert("RGB")

        except Exception as e:
            logger.warning("Failed to load image from source: %s", e)

        return VideoEngine._generate_placeholder_image("Cinematic Frame")

    @staticmethod
    def _generate_placeholder_image(text: str, width: int = 1280, height: int = 720) -> Image.Image:
        """Create a sleek dark cinematic placeholder frame."""
        img = Image.new("RGB", (width, height), color=(15, 23, 42))
        draw = ImageDraw.Draw(img)
        draw.rectangle([10, 10, width - 10, height - 10], outline=(99, 102, 241), width=3)
        draw.text((width // 2 - 120, height // 2 - 10), text, fill=(226, 232, 240))
        return img

    @staticmethod
    def generate_frame_animatic(
        image_source: Optional[str],
        motion_preset: str = "dolly_in",
        duration: float = 3.5,
        fps: int = 24,
        width: int = 1280,
        height: int = 720,
        output_filename: Optional[str] = None,
        output_dir: Optional[Path] = None,
    ) -> str:
        """
        Synthesizes a 16:9 MP4 motion animatic from a static image using
        sub-pixel affine camera motion modeling.
        """
        if motion_preset not in MOTION_PRESETS:
            raise ValueError(
                f"Invalid motion_preset {motion_preset!r}. Must be one of: {', '.join(sorted(MOTION_PRESETS))}"
            )

        safe_duration = clamp_duration(duration, min_s=0.5, max_s=15.0, default=3.5)
        safe_fps = max(6, min(60, int(fps)))
        preset = MOTION_PRESETS[motion_preset]
        pil_img = VideoEngine._fetch_image(image_source)

        # Aspect-ratio-preserving cover crop with pan/zoom safety margin
        margin_scale = 1.3
        target_w = int(width * margin_scale)
        target_h = int(height * margin_scale)
        pil_img = ImageOps.fit(pil_img, (target_w, target_h), method=Image.Resampling.LANCZOS)
        base_np = np.array(pil_img)
        base_cv = cv2.cvtColor(base_np, cv2.COLOR_RGB2BGR)

        total_frames = max(1, int(safe_duration * safe_fps))

        if not output_filename:
            output_filename = f"animatic_{motion_preset}_{os.urandom(4).hex()}.mp4"

        output_path = str(resolve_video_output_path(output_filename, target_dir=output_dir))
        raw_path = output_path + ".raw.mp4"
        fourcc = cv2.VideoWriter_fourcc(*"avc1")
        writer = cv2.VideoWriter(raw_path, fourcc, safe_fps, (width, height))

        if not writer.isOpened():
            fourcc = cv2.VideoWriter_fourcc(*"mp4v")
            writer = cv2.VideoWriter(raw_path, fourcc, safe_fps, (width, height))

        if not writer.isOpened():
            raise RuntimeError(f"OpenCV VideoWriter failed to open output path: {raw_path}")

        center_x = target_w / 2.0
        center_y = target_h / 2.0

        try:
            for i in range(total_frames):
                t = i / float(total_frames - 1) if total_frames > 1 else 0.0
                ease_t = 0.5 - 0.5 * math.cos(t * math.pi)

                zoom = preset["zoom_start"] + (preset["zoom_end"] - preset["zoom_start"]) * ease_t
                pan_x_offset = preset["pan_x"] * width * (ease_t - 0.5)
                pan_y_offset = preset["pan_y"] * height * (ease_t - 0.5)

                if motion_preset == "handheld":
                    shake_x = math.sin(i * 0.35) * 4.0 + math.cos(i * 0.7) * 2.0
                    shake_y = math.cos(i * 0.4) * 3.0 + math.sin(i * 0.8) * 1.5
                    pan_x_offset += shake_x
                    pan_y_offset += shake_y

                cur_center_x = center_x + pan_x_offset
                cur_center_y = center_y + pan_y_offset

                M = cv2.getRotationMatrix2D((cur_center_x, cur_center_y), 0, zoom)
                M[0, 2] += (width / 2.0) - cur_center_x
                M[1, 2] += (height / 2.0) - cur_center_y

                frame_bgr = cv2.warpAffine(
                    base_cv, M, (width, height), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT
                )
                writer.write(frame_bgr)
        finally:
            writer.release()

        try:
            VideoEngine._finalize_h264_mp4(raw_path, output_path, audio_wav_bytes=None)
        finally:
            if os.path.exists(raw_path):
                try:
                    os.remove(raw_path)
                except OSError:
                    pass

        logger.info("ANIMATIC: Generated %s video (%s frames) -> %s", motion_preset, total_frames, output_path)
        return output_path

    @staticmethod
    def compile_master_reel(
        project_name: str,
        frames: List[Dict[str, Any]],
        fps: int = 24,
        width: int = 1280,
        height: int = 720,
        score_preset: Optional[str] = "cinematic_epic",
        audio_wav_bytes: Optional[bytes] = None,
    ) -> bytes:
        """
        Stitches all scene animatics into a browser-universal H.264 master presentation
        video reel with title cards and optional synchronized cinematic score audio.
        Uses a self-cleaning TemporaryDirectory so zero intermediate clips leak into static/.
        """
        safe_fps = max(6, min(60, int(fps)))

        with tempfile.TemporaryDirectory(prefix="cinematrix-reel-") as tmpdir:
            tmp_path = Path(tmpdir)
            raw_temp = str(tmp_path / "master_reel_raw.mp4")
            final_temp = str(tmp_path / "master_reel.mp4")
            fourcc = cv2.VideoWriter_fourcc(*"avc1")
            writer = cv2.VideoWriter(raw_temp, fourcc, safe_fps, (width, height))
            if not writer.isOpened():
                fourcc = cv2.VideoWriter_fourcc(*"mp4v")
                writer = cv2.VideoWriter(raw_temp, fourcc, safe_fps, (width, height))
            if not writer.isOpened():
                raise RuntimeError("OpenCV VideoWriter failed to open temporary master reel file.")

            total_written_frames = 0
            try:
                # 1. Project Title Card (2.0 seconds)
                title_bg = np.zeros((height, width, 3), dtype=np.uint8)
                title_bg[:] = (15, 23, 42)
                display_title = (project_name or "STORYBOARD PROJECT").upper()[:48]
                cv2.putText(
                    title_bg,
                    display_title,
                    (max(20, width // 2 - int(len(display_title) * 14)), height // 2 - 20),
                    cv2.FONT_HERSHEY_DUPLEX,
                    1.2,
                    (255, 255, 255),
                    2,
                    cv2.LINE_AA,
                )
                cv2.putText(
                    title_bg,
                    "CINEMATIC STORYBOARD ANIMATIC REEL",
                    (max(20, width // 2 - 240), height // 2 + 40),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    (168, 85, 247),
                    1,
                    cv2.LINE_AA,
                )

                title_frames_count = max(12, safe_fps * 2)
                fade_span = max(1.0, title_frames_count / 4.0)
                for i in range(title_frames_count):
                    if i < fade_span:
                        alpha = min(1.0, i / fade_span)
                    elif i > title_frames_count - fade_span:
                        alpha = max(0.0, (title_frames_count - i) / fade_span)
                    else:
                        alpha = 1.0
                    faded = (title_bg * alpha).astype(np.uint8)
                    writer.write(faded)
                    total_written_frames += 1

                # 2. Render & stitch each scene clip inside tmp_path
                for idx, frame_data in enumerate(frames):
                    image_src = frame_data.get("image_path")
                    motion = frame_data.get("motion_preset") or "dolly_in"
                    if motion not in MOTION_PRESETS:
                        motion = "dolly_in"
                    heading = frame_data.get("heading") or f"SCENE {frame_data.get('scene_number', idx + 1)}"
                    shot_type = frame_data.get("shot_type") or "WIDE SHOT"

                    animatic_path = VideoEngine.generate_frame_animatic(
                        image_source=image_src,
                        motion_preset=motion,
                        duration=3.0,
                        fps=safe_fps,
                        width=width,
                        height=height,
                        output_filename=f"scene_{idx:03d}_{motion}.mp4",
                        output_dir=tmp_path,
                    )

                    cap = cv2.VideoCapture(animatic_path)
                    try:
                        while cap.isOpened():
                            ret, f = cap.read()
                            if not ret:
                                break
                            overlay = f.copy()
                            cv2.rectangle(overlay, (40, height - 90), (width - 40, height - 30), (0, 0, 0), -1)
                            cv2.addWeighted(overlay, 0.65, f, 0.35, 0, f)

                            slate_text = f"SCENE {frame_data.get('scene_number', idx + 1)}  |  {heading}  |  {shot_type}"
                            cv2.putText(
                                f, slate_text[:96], (60, height - 55),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 1, cv2.LINE_AA,
                            )
                            writer.write(f)
                            total_written_frames += 1
                    finally:
                        cap.release()
            finally:
                writer.release()

            # 3. Synthesize matching procedural cinematic score if requested and no custom WAV supplied
            mux_wav = audio_wav_bytes
            if mux_wav is None and score_preset:
                try:
                    try:
                        from audio_scoring_engine import AudioScoringEngine  # type: ignore
                    except ImportError:
                        from backend.audio_scoring_engine import AudioScoringEngine  # type: ignore
                    reel_duration = max(2.0, min(60.0, total_written_frames / float(safe_fps)))
                    mux_wav = AudioScoringEngine.generate_score_track(score_preset, duration_seconds=reel_duration)
                except Exception as exc:
                    logger.warning("ANIMATIC: Score synthesis skipped for master reel: %s", exc)

            VideoEngine._finalize_h264_mp4(raw_temp, final_temp, audio_wav_bytes=mux_wav)

            with open(final_temp, "rb") as handle:
                return handle.read()
