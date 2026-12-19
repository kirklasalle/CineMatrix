"""
CineMatrix Studio — Video & Animatic Generation Engine (Phase 4).
Generates 16:9 browser-universal H.264 motion animatics and single-pass scored
master video reels (looped audio + explicit -t duration, no -shortest truncation)
with strict path containment, SSRF/static-dir guards, and loud ffmpeg error reporting.
"""
import base64
import logging
import math
import os
import shutil
import subprocess
import tempfile
import threading
from io import BytesIO
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional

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


def _ffmpeg_timeout(duration_seconds: float) -> int:
    return max(120, int(duration_seconds * 4.0) + 60)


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
        duration_seconds: float,
        audio_wav_bytes: Optional[bytes] = None,
    ) -> str:
        """
        Transcode raw OpenCV MP4 to browser-universal H.264 (yuv420p + faststart)
        and optionally mux a looped WAV track constrained by explicit -t.
        Raises RuntimeError on ffmpeg failure (no silent mp4v fallback, ARCH-04).
        """
        ffmpeg_exe = VideoEngine._find_ffmpeg()
        if not ffmpeg_exe:
            logger.warning("ANIMATIC: ffmpeg unavailable; keeping OpenCV MP4 output.")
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
                    "-stream_loop", "-1",
                    "-i", wav_path,
                    "-map", "0:v",
                    "-map", "1:a",
                    "-c:v", "libx264",
                    "-preset", "veryfast",
                    "-crf", "22",
                    "-pix_fmt", "yuv420p",
                    "-c:a", "aac",
                    "-b:a", "192k",
                    "-t", f"{duration_seconds:.3f}",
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

            res = subprocess.run(
                cmd,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                timeout=_ffmpeg_timeout(duration_seconds),
                check=False,
            )
            if res.returncode != 0 or not os.path.exists(tmp_out) or os.path.getsize(tmp_out) == 0:
                tail = (res.stderr or b"").decode("utf-8", errors="ignore")[-400:]
                raise RuntimeError(f"ffmpeg H.264 encode failed (rc={res.returncode}): {tail}")
            shutil.move(tmp_out, final_mp4_path)
            return final_mp4_path

    @staticmethod
    def _fetch_image(image_source: Optional[str]) -> Image.Image:
        """Universal image loader with SSRF and static-directory containment."""
        if not image_source:
            return VideoEngine._generate_placeholder_image("Scene Visual Frame")

        try:
            clean = image_source.strip()
            if clean.startswith("data:image"):
                base64_data = clean.split(",", 1)[1]
                image_bytes = base64.b64decode(base64_data)
                return Image.open(BytesIO(image_bytes)).convert("RGB")

            if clean.startswith(("http://", "https://")):
                safe_url = validate_external_image_url(clean)
                with httpx.Client(timeout=10.0, follow_redirects=False) as client:
                    resp = client.get(safe_url)
                    if resp.status_code == 200 and resp.content:
                        return Image.open(BytesIO(resp.content)).convert("RGB")
                    logger.warning("Remote image fetch failed with status %s", resp.status_code)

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
    def _iter_animatic_frames(
        image_source: Optional[str],
        motion_preset: str = "dolly_in",
        duration: float = 3.5,
        fps: int = 24,
        width: int = 1280,
        height: int = 720,
    ) -> Iterator[np.ndarray]:
        """Yield 16:9 BGR frames using sub-pixel affine Ken Burns motion modeling."""
        if motion_preset not in MOTION_PRESETS:
            raise ValueError(
                f"Invalid motion_preset {motion_preset!r}. Must be one of: {', '.join(sorted(MOTION_PRESETS))}"
            )

        safe_duration = clamp_duration(duration, min_s=0.5, max_s=15.0, default=3.5)
        safe_fps = max(6, min(60, int(fps)))
        preset = MOTION_PRESETS[motion_preset]
        pil_img = VideoEngine._fetch_image(image_source)

        margin_scale = 1.3
        target_w = int(width * margin_scale)
        target_h = int(height * margin_scale)
        pil_img = ImageOps.fit(pil_img, (target_w, target_h), method=Image.Resampling.LANCZOS)
        base_cv = cv2.cvtColor(np.array(pil_img), cv2.COLOR_RGB2BGR)

        total_frames = max(1, int(safe_duration * safe_fps))
        center_x = target_w / 2.0
        center_y = target_h / 2.0

        for i in range(total_frames):
            t = i / float(total_frames - 1) if total_frames > 1 else 0.0
            ease_t = 0.5 - 0.5 * math.cos(t * math.pi)

            zoom = preset["zoom_start"] + (preset["zoom_end"] - preset["zoom_start"]) * ease_t
            pan_x_offset = preset["pan_x"] * width * (ease_t - 0.5)
            pan_y_offset = preset["pan_y"] * height * (ease_t - 0.5)

            if motion_preset == "handheld":
                pan_x_offset += math.sin(i * 0.35) * 4.0 + math.cos(i * 0.7) * 2.0
                pan_y_offset += math.cos(i * 0.4) * 3.0 + math.sin(i * 0.8) * 1.5

            cur_center_x = center_x + pan_x_offset
            cur_center_y = center_y + pan_y_offset

            M = cv2.getRotationMatrix2D((cur_center_x, cur_center_y), 0, zoom)
            M[0, 2] += (width / 2.0) - cur_center_x
            M[1, 2] += (height / 2.0) - cur_center_y

            yield cv2.warpAffine(
                base_cv, M, (width, height), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT
            )

    @staticmethod
    def _iter_reel_frames(
        project_name: str,
        frames: List[Dict[str, Any]],
        safe_fps: int,
        width: int,
        height: int,
        scene_duration: float = 3.0,
    ) -> Iterator[np.ndarray]:
        """Yield title-card frames followed by slate-overlaid scene animatic frames."""
        # 1. Project Title Card (2.0 seconds)
        title_bg = np.zeros((height, width, 3), dtype=np.uint8)
        title_bg[:] = (15, 23, 42)
        display_title = (project_name or "STORYBOARD PROJECT").upper()[:48]
        font_scale = max(0.5, min(1.2, width / 1066.0))
        sub_scale = max(0.32, min(0.6, width / 2133.0))
        cv2.putText(
            title_bg,
            display_title,
            (max(12, width // 2 - int(len(display_title) * 11 * font_scale)), height // 2 - 12),
            cv2.FONT_HERSHEY_DUPLEX,
            font_scale,
            (255, 255, 255),
            2 if width >= 640 else 1,
            cv2.LINE_AA,
        )
        cv2.putText(
            title_bg,
            "CINEMATIC STORYBOARD ANIMATIC REEL",
            (max(12, width // 2 - int(220 * sub_scale * 1.6)), height // 2 + int(32 * font_scale)),
            cv2.FONT_HERSHEY_SIMPLEX,
            sub_scale,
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
            yield (title_bg * alpha).astype(np.uint8)

        # 2. Scene clips with lower-third slate overlay
        bar_h = max(24, int(height * 0.085))
        bar_margin = max(12, int(width * 0.03))
        slate_scale = max(0.32, min(0.6, width / 2133.0))
        for idx, frame_data in enumerate(frames):
            image_src = frame_data.get("image_path")
            motion = frame_data.get("motion_preset") or "dolly_in"
            if motion not in MOTION_PRESETS:
                motion = "dolly_in"
            heading = frame_data.get("heading") or f"SCENE {frame_data.get('scene_number', idx + 1)}"
            shot_type = frame_data.get("shot_type") or "WIDE SHOT"
            slate_text = f"SCENE {frame_data.get('scene_number', idx + 1)}  |  {heading}  |  {shot_type}"[:96]

            for f in VideoEngine._iter_animatic_frames(
                image_source=image_src,
                motion_preset=motion,
                duration=scene_duration,
                fps=safe_fps,
                width=width,
                height=height,
            ):
                overlay = f.copy()
                y1 = height - bar_h - max(10, int(height * 0.03))
                y2 = height - max(10, int(height * 0.03))
                cv2.rectangle(overlay, (bar_margin, y1), (width - bar_margin, y2), (0, 0, 0), -1)
                cv2.addWeighted(overlay, 0.65, f, 0.35, 0, f)
                cv2.putText(
                    f, slate_text, (bar_margin + 10, y2 - max(6, bar_h // 3)),
                    cv2.FONT_HERSHEY_SIMPLEX, slate_scale, (255, 255, 255), 1, cv2.LINE_AA,
                )
                yield f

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
        Synthesizes a 16:9 H.264 MP4 motion animatic from a static image.
        """
        if motion_preset not in MOTION_PRESETS:
            raise ValueError(
                f"Invalid motion_preset {motion_preset!r}. Must be one of: {', '.join(sorted(MOTION_PRESETS))}"
            )
        safe_duration = clamp_duration(duration, min_s=0.5, max_s=15.0, default=3.5)
        safe_fps = max(6, min(60, int(fps)))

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

        written = 0
        try:
            for frame_bgr in VideoEngine._iter_animatic_frames(
                image_source=image_source,
                motion_preset=motion_preset,
                duration=safe_duration,
                fps=safe_fps,
                width=width,
                height=height,
            ):
                writer.write(frame_bgr)
                written += 1
        finally:
            writer.release()

        try:
            VideoEngine._finalize_h264_mp4(raw_path, output_path, duration_seconds=max(0.5, written / float(safe_fps)))
        finally:
            if os.path.exists(raw_path):
                try:
                    os.remove(raw_path)
                except OSError:
                    pass

        logger.info("ANIMATIC: Generated %s video (%s frames) -> %s", motion_preset, written, output_path)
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
        Compiles all scene animatics into a single-pass H.264 master reel with title
        card and looped cinematic score audio constrained by explicit -t (CRIT-02, ARCH-04).
        No intermediate per-scene MP4s and no -shortest truncation.
        """
        safe_fps = max(6, min(60, int(fps)))
        scene_duration = 3.0
        title_frames_count = max(12, safe_fps * 2)
        scene_frames_each = max(1, int(scene_duration * safe_fps))
        expected_total_frames = title_frames_count + len(frames) * scene_frames_each
        expected_duration = expected_total_frames / float(safe_fps)

        # Synthesize score segment (up to 60s) and loop seamlessly with -stream_loop -1
        mux_wav = audio_wav_bytes
        if mux_wav is None and score_preset:
            try:
                try:
                    from audio_scoring_engine import AudioScoringEngine  # type: ignore
                except ImportError:
                    from backend.audio_scoring_engine import AudioScoringEngine  # type: ignore
                seg_dur = max(2.0, min(60.0, expected_duration))
                mux_wav = AudioScoringEngine.generate_score_track(score_preset, duration_seconds=seg_dur)
            except Exception as exc:
                logger.warning("ANIMATIC: Score synthesis skipped for master reel: %s", exc)

        ffmpeg_exe = VideoEngine._find_ffmpeg()
        if ffmpeg_exe:
            with tempfile.TemporaryDirectory(prefix="cinematrix-reel-") as tmpdir:
                final_temp = os.path.join(tmpdir, "master_reel.mp4")
                cmd: List[str] = [
                    ffmpeg_exe, "-y",
                    "-f", "rawvideo",
                    "-pix_fmt", "bgr24",
                    "-s", f"{width}x{height}",
                    "-r", str(safe_fps),
                    "-i", "-",
                ]
                if mux_wav:
                    wav_path = os.path.join(tmpdir, "score.wav")
                    with open(wav_path, "wb") as wf:
                        wf.write(mux_wav)
                    cmd.extend([
                        "-stream_loop", "-1",
                        "-i", wav_path,
                        "-map", "0:v",
                        "-map", "1:a",
                        "-c:v", "libx264",
                        "-preset", "veryfast",
                        "-crf", "22",
                        "-pix_fmt", "yuv420p",
                        "-c:a", "aac",
                        "-b:a", "192k",
                        "-t", f"{expected_duration:.3f}",
                        "-movflags", "+faststart",
                        final_temp,
                    ])
                else:
                    cmd.extend([
                        "-c:v", "libx264",
                        "-preset", "veryfast",
                        "-crf", "22",
                        "-pix_fmt", "yuv420p",
                        "-an",
                        "-movflags", "+faststart",
                        final_temp,
                    ])

                proc = subprocess.Popen(
                    cmd,
                    stdin=subprocess.PIPE,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.PIPE,
                )
                stderr_chunks: List[bytes] = []

                def _drain_stderr() -> None:
                    assert proc.stderr is not None
                    stderr_chunks.append(proc.stderr.read())

                reader_thread = threading.Thread(target=_drain_stderr, daemon=True)
                reader_thread.start()

                write_error: Optional[BaseException] = None
                try:
                    assert proc.stdin is not None
                    for frame_bgr in VideoEngine._iter_reel_frames(
                        project_name, frames, safe_fps, width, height, scene_duration=scene_duration
                    ):
                        proc.stdin.write(frame_bgr.tobytes())
                except BaseException as exc:
                    write_error = exc
                finally:
                    if proc.stdin and not proc.stdin.closed:
                        try:
                            proc.stdin.close()
                        except OSError:
                            pass

                try:
                    rc = proc.wait(timeout=_ffmpeg_timeout(expected_duration))
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
                    raise RuntimeError(f"ffmpeg timed out compiling master reel ({expected_duration:.1f}s)")
                finally:
                    reader_thread.join(timeout=5)

                stderr_text = b"".join(stderr_chunks).decode("utf-8", errors="ignore")
                if write_error is not None or rc != 0 or not os.path.exists(final_temp) or os.path.getsize(final_temp) == 0:
                    raise RuntimeError(
                        f"ffmpeg master reel compile failed (rc={rc}, write_error={write_error}): {stderr_text[-400:]}"
                    )

                with open(final_temp, "rb") as handle:
                    return handle.read()

        # Fallback only when ffmpeg binary is completely absent
        logger.warning("ANIMATIC: ffmpeg unavailable; falling back to silent OpenCV MP4.")
        with tempfile.TemporaryDirectory(prefix="cinematrix-reel-") as tmpdir:
            output_temp = os.path.join(tmpdir, "master_reel.mp4")
            fourcc = cv2.VideoWriter_fourcc(*"mp4v")
            writer = cv2.VideoWriter(output_temp, fourcc, safe_fps, (width, height))
            if not writer.isOpened():
                raise RuntimeError("OpenCV VideoWriter failed to open temporary master reel file.")
            try:
                for frame_bgr in VideoEngine._iter_reel_frames(
                    project_name, frames, safe_fps, width, height, scene_duration=scene_duration
                ):
                    writer.write(frame_bgr)
            finally:
                writer.release()
            with open(output_temp, "rb") as handle:
                return handle.read()
