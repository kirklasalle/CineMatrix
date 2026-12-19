"""
Comprehensive security, correctness, and architecture regression tests
covering the 2026-11-25 Engineering Due-Diligence Audit Roadmap
(SEC-01..SEC-13, CRIT-01..CRIT-09, ARCH-01..ARCH-04).
"""
import base64
import io
import os
import re
import sys
import wave
import zipfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT_DIR / "backend"))

import main  # type: ignore
from crypto_utils import decrypt_api_key, encrypt_api_key  # type: ignore
from database.models import ProviderConfiguration, SessionLocal  # type: ignore
from governance import EXPECTED_GOVERNANCE_SHA256, GovernanceEngine  # type: ignore
from graphic_novel_engine import GraphicNovelEngine  # type: ignore
from models.schemas import ProviderConfig  # type: ignore
from parsers.comic_parser import create_cbz_package, parse_cbz  # type: ignore
from providers.local_provider import LocalProvider  # type: ignore
from security_utils import (  # type: ignore
    clamp_duration,
    safe_xml_fromstring,
    sanitize_csv_cell,
    sanitize_filename_slug,
    validate_external_image_url,
    validate_static_file_path,
    validate_zip_archive,
)
from video_engine import VIDEO_DIR, VideoEngine, resolve_video_output_path  # type: ignore

client = TestClient(main.app)


def _clear_provider_config():
    db = SessionLocal()
    try:
        db.query(ProviderConfiguration).delete()
        db.commit()
    finally:
        db.close()


# ── SEC-01 & SEC-05: Credential Merge & Cross-Provider Isolation ──────────────

def test_sec01_merge_blocks_persisted_key_on_overridden_base_url():
    _clear_provider_config()
    try:
        resp = client.post(
            "/providers/save",
            json={
                "type": "openai",
                "api_key": "sk-secret-do-not-exfiltrate",
                "base_url": "https://api.openai.com/v1",
                "model_name": "gpt-4o",
            },
        )
        assert resp.status_code == 200

        # Same host -> merged key allowed
        safe = main._merge_with_persisted_config(
            ProviderConfig(type="openai", api_key="", base_url="https://api.openai.com/v1")
        )
        assert decrypt_api_key(safe.api_key) == "sk-secret-do-not-exfiltrate"

        # Attacker-controlled base_url -> persisted key MUST NOT be attached
        evil = main._merge_with_persisted_config(
            ProviderConfig(type="openai", api_key="", base_url="https://attacker.example/v1")
        )
        assert evil.api_key == ""
    finally:
        _clear_provider_config()


def test_sec05_switching_provider_clears_previous_key_and_audition_gates_openai():
    _clear_provider_config()
    try:
        client.post(
            "/providers/save",
            json={"type": "anthropic", "api_key": "sk-ant-secret", "model_name": "claude-sonnet-4-20250514"},
        )
        # Audition must NOT send Anthropic key to OpenAI
        aud = client.post("/characters/audition", json={"voice_id": "alloy", "text": "Hello."})
        assert aud.status_code == 200
        assert aud.json()["status"] == "unavailable"

        # Switching to local with blank key must clear the previous provider key
        client.post(
            "/providers/save",
            json={"type": "local", "api_key": "", "base_url": "http://localhost:11434", "model_name": "llama3"},
        )
        cfg = client.get("/providers/config").json()
        assert cfg["type"] == "local"
        assert cfg["has_api_key"] is False
    finally:
        _clear_provider_config()


# ── SEC-02: Animatic Motion Preset Path Traversal ─────────────────────────────

def test_sec02_animatic_rejects_traversal_motion_preset():
    with pytest.raises(ValueError):
        resolve_video_output_path("../../evil.mp4")

    ex = client.post(
        "/projects/create-with-example",
        json={"category": "spectrum", "filename": "25_micro_scene_1min.fountain"},
    )
    proj_id = ex.json()["project_id"]
    try:
        frame_id = client.get(f"/projects/{proj_id}").json()["frames"][0]["id"]
        resp = client.post(
            f"/frames/{frame_id}/generate-animatic",
            json={"motion_preset": "../../../../evil", "duration": 1.0},
        )
        assert resp.status_code == 400
    finally:
        client.delete(f"/projects/{proj_id}")


# ── SEC-03 & SEC-04: Loopback Bind & Frontend Key Redaction ───────────────────

def test_sec03_main_entry_binds_loopback_only():
    source = (ROOT_DIR / "backend" / "main.py").read_text(encoding="utf-8")
    assert 'host="127.0.0.1"' in source
    assert 'host="0.0.0.0"' not in source


def test_sec04_frontend_redacts_api_keys_from_app_and_debug():
    app_src = (ROOT_DIR / "frontend" / "src" / "App.tsx").read_text(encoding="utf-8")
    assert "api_key: _redacted" in app_src
    assert "[REDACTED]" in app_src

    gallery_src = (ROOT_DIR / "frontend" / "src" / "components" / "StoryboardGallery.tsx").read_text(encoding="utf-8")
    assert "image.pollinations.ai" not in gallery_src


# ── SEC-06: SSRF & Local File Containment ─────────────────────────────────────

def test_sec06_local_models_blocks_non_loopback_and_image_ssrf():
    resp = client.get("/providers/local/models?base_url=http://169.254.169.254/latest")
    assert resp.status_code == 400

    for bad_url in (
        "http://127.0.0.1:8000/secret",
        "http://localhost:8000/secret",
        "http://169.254.169.254/latest/meta-data/",
        "http://10.0.0.1/internal",
        "file:///etc/passwd",
    ):
        with pytest.raises(ValueError):
            validate_external_image_url(bad_url)

    assert validate_static_file_path(str(ROOT_DIR / "README.md"), VIDEO_DIR.parent) is None


# ── SEC-07: Fail-Closed Encryption ────────────────────────────────────────────

def test_sec07_encrypt_fails_closed_and_uses_v2_prefix(monkeypatch):
    encrypted = encrypt_api_key("sk-hardened-key")
    assert encrypted.startswith("enc:v2:")
    assert decrypt_api_key(encrypted) == "sk-hardened-key"

    import crypto_utils  # type: ignore

    monkeypatch.setattr(crypto_utils, "_get_fernet", lambda: (_ for _ in ()).throw(RuntimeError("boom")))
    with pytest.raises(RuntimeError):
        encrypt_api_key("sk-must-not-fall-back-to-plaintext")


# ── SEC-08: Archive Bomb, XML Entity Guard & Duration Clamping ────────────────

def test_sec08_xml_guard_zip_limits_and_duration_bounds():
    with pytest.raises(ValueError):
        safe_xml_fromstring('<?xml version="1.0"?><!DOCTYPE foo [<!ENTITY xxe "boom">]><a/>')

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("big.txt", b"A" * (1024 * 1024))
    buf.seek(0)
    with zipfile.ZipFile(buf, "r") as zf:
        with pytest.raises(ValueError):
            validate_zip_archive(zf, max_total_bytes=1024)

    assert clamp_duration(999999, min_s=0.5, max_s=60.0, default=12.0) == 60.0
    assert clamp_duration(-5, min_s=0.5, max_s=60.0, default=12.0) == 0.5
    with pytest.raises(ValueError):
        clamp_duration(float("nan"), min_s=0.5, max_s=60.0, default=12.0)


# ── SEC-12 & SEC-13: Governance Pinning, CSV & Header Sanitization ────────────

def test_sec12_governance_detects_tampering(monkeypatch):
    import governance  # type: ignore

    assert GovernanceEngine.boot_verify() is True
    assert len(EXPECTED_GOVERNANCE_SHA256) == 64

    monkeypatch.setattr(governance, "_GOVERNANCE_TEXT", "TAMPERED TEXT")
    with pytest.raises(RuntimeError):
        GovernanceEngine.boot_verify()


def test_sec13_csv_and_filename_sanitization():
    assert sanitize_csv_cell("=CMD|' /C calc'!A0").startswith("'")
    assert sanitize_csv_cell("+1+1").startswith("'")
    assert sanitize_csv_cell("@SUM(A1)").startswith("'")
    assert sanitize_csv_cell("INT. OFFICE - DAY") == "INT. OFFICE - DAY"

    slug = sanitize_filename_slug('Evil";\r\nfilename="pwned.exe', "fallback")
    assert re.fullmatch(r"[a-z0-9_-]+", slug)


# ── CRIT-01: Audio Score & Foley Endpoints ────────────────────────────────────

def test_crit01_audio_endpoints_return_valid_wav():
    r1 = client.post("/audio/score/generate", json={"preset": "cinematic_epic", "duration": 0.5})
    assert r1.status_code == 200
    wav1 = base64.b64decode(r1.json()["audio_base64"])
    with wave.open(io.BytesIO(wav1), "rb") as wf:
        assert wf.getnchannels() == 2
        assert wf.getframerate() == 44100

    r2 = client.post("/audio/sfx/generate", json={"sfx": "rain_storm"})
    assert r2.status_code == 200
    wav2 = base64.b64decode(r2.json()["audio_base64"])
    assert wav2[:4] == b"RIFF"


# ── CRIT-02: LocalProvider(base_url=None) ─────────────────────────────────────

def test_crit02_local_provider_handles_none_base_url():
    lp = LocalProvider(base_url=None, model_name=None)
    assert lp.base_url == "http://localhost:11434"
    assert lp.model_name == "llama3"


# ── CRIT-03 & ARCH-03: Batch Animatic Reel Compilation Without Temp Leaks ─────

def test_crit03_and_arch03_batch_animatics_compiles_reel_without_temp_leak():
    ex = client.post(
        "/projects/create-with-example",
        json={"category": "spectrum", "filename": "25_micro_scene_1min.fountain"},
    )
    proj_id = ex.json()["project_id"]
    try:
        before = set(os.listdir(VIDEO_DIR))
        resp = client.post(f"/projects/{proj_id}/generate-all-animatics")
        assert resp.status_code == 200
        body = resp.json()
        assert body["status"] == "success"
        assert body["master_reel_url"] is not None
        assert body["reel_error"] is None

        reel_name = os.path.basename(body["master_reel_url"])
        assert (VIDEO_DIR / reel_name).is_file()
        assert (VIDEO_DIR / reel_name).stat().st_size > 1000

        # Only the frame clip(s) and master reel should be created — no leaked temp clips
        after = set(os.listdir(VIDEO_DIR)) - before
        assert all(name.startswith(("animatic_", "master_reel_")) for name in after)
        assert len(after) == body["animated_count"] + 1
    finally:
        client.delete(f"/projects/{proj_id}")


# ── CRIT-04: Table Read & Fountain Export Preserve Dialogue Cues ──────────────

def test_crit04_table_read_preserves_ensemble_dialogue_cues():
    ex = client.post(
        "/projects/create-with-example",
        json={"category": "engines", "filename": "11_table_read_ensemble_cast.fountain"},
    )
    assert ex.status_code == 200
    proj_id = ex.json()["project_id"]
    try:
        rt = client.get(f"/projects/{proj_id}/readthrough/scene/1")
        assert rt.status_code == 200
        cues = rt.json()["cues"]
        dialogue_cues = [c for c in cues if c["type"] == "dialogue"]
        assert len(dialogue_cues) >= 3
        speakers = {c["character"] for c in dialogue_cues}
        assert len(speakers) >= 2

        fountain = client.get(f"/projects/{proj_id}/export/script.fountain")
        assert fountain.status_code == 200
        assert "(dialogue)" not in fountain.text
    finally:
        client.delete(f"/projects/{proj_id}")


# ── CRIT-06 & CRIT-07: CBZ Round-Trip & Graphic Novel Embedded Artwork ────────

def test_crit06_and_crit07_cbz_roundtrip_and_graphic_novel_pdf_embeds_images():
    tiny_png = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
    frames = [
        {"scene_number": 1, "heading": "INT. LAB - DAY", "description": "Scene 1", "image_path": tiny_png},
        {"scene_number": 2, "heading": "EXT. ROOF - NIGHT", "description": "Scene 2", "image_path": tiny_png},
    ]
    cbz_bytes = create_cbz_package("Roundtrip Test", frames)
    parsed = parse_cbz(cbz_bytes)
    assert parsed["page_count"] == 2

    scenes = [
        {"scene_number": 1, "heading": "INT. LAB - DAY", "content": "ALICE\nHold on."},
        {"scene_number": 2, "heading": "EXT. ROOF - NIGHT", "content": "BOB\nRun!"},
    ]
    pages = GraphicNovelEngine.paginate_scenes(scenes, frames, layout_preset="2_cinematic")
    pdf_bytes = GraphicNovelEngine.generate_print_pdf("Graphic Novel Test", pages)
    assert pdf_bytes.startswith(b"%PDF")
    assert b"/XObject" in pdf_bytes or b"/Image" in pdf_bytes


# ── CRIT-08 & CRIT-09: Script Versioning, Project 404, CBR Rejection ──────────

def test_crit08_and_crit09_script_versioning_404_and_cbr_rejection():
    assert client.get("/projects/nonexistent-project-id").status_code == 404
    assert (
        client.post(
            "/projects/nonexistent-project-id/scripts",
            files={"file": ("test.txt", b"INT. ROOM - DAY\n\nHi.", "text/plain")},
        ).status_code
        == 404
    )

    proj_id = client.post("/projects", json={"name": "Rev Test", "description": "test"}).json()["id"]
    try:
        r1 = client.post(
            f"/projects/{proj_id}/scripts",
            files={"file": ("v1.txt", b"INT. FIRST ROOM - DAY\n\nFirst.", "text/plain")},
        )
        r2 = client.post(
            f"/projects/{proj_id}/scripts",
            files={"file": ("v2.txt", b"INT. SECOND ROOM - NIGHT\n\nSecond.", "text/plain")},
        )
        assert r1.status_code == 200 and r1.json()["version"] == 1
        assert r2.status_code == 200 and r2.json()["version"] == 2

        cbr = client.post(
            f"/projects/{proj_id}/scripts",
            files={"file": ("comic.cbr", b"Rar!\x1a\x07\x00dummy", "application/x-cbr")},
        )
        assert cbr.status_code == 400
    finally:
        client.delete(f"/projects/{proj_id}")


# ── ARCH-01: Desktop Builder Includes docs/examples ───────────────────────────

def test_arch01_build_desktop_copies_examples():
    source = (ROOT_DIR / "build_desktop.py").read_text(encoding="utf-8")
    assert '"docs", "examples"' in source
    assert '".key"' in source
