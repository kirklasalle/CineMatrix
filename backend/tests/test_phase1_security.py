"""
Phase 1 Security Hardening & Runtime Adapter Tests (2026-12-19):
  - SEC-01: TrustedHostMiddleware rejects untrusted Host headers
  - SEC-02: Global session-token middleware protects all non-GET routes
  - SEC-04: Story Doctor chat message length cap (413)
  - SEC-05: /knowledge/learn enforces source='User Submitted' and caps confidence
  - CRIT-09: ElevenLabs runtime voice discovery (mocked, network-safe)
"""
import asyncio
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from main import app
from providers.media_adapters import ElevenLabsTTSAdapter

client = TestClient(app)


def test_sec01_trusted_host_rejects_evil_host():
    resp = client.get("/health", headers={"Host": "evil.example"})
    assert resp.status_code == 400


def test_sec02_global_token_middleware_protects_all_mutating_routes():
    # Without token -> 403
    bad_post = client.post(
        "/projects",
        json={"name": "CSRF Test", "description": ""},
        headers={"Origin": "http://evil.example"},
    )
    assert bad_post.status_code == 403

    # With valid token -> succeeds
    token = client.get("/system/session-token").json()["token"]
    ok_post = client.post(
        "/projects",
        json={"name": "CSRF OK", "description": ""},
        headers={"Origin": "http://127.0.0.1:5173", "X-CineMatrix-Token": token},
    )
    assert ok_post.status_code == 200
    pid = ok_post.json()["id"]

    # DELETE without token -> 403
    bad_del = client.delete(f"/projects/{pid}", headers={"Origin": "http://evil.example"})
    assert bad_del.status_code == 403

    # DELETE with valid token -> succeeds
    ok_del = client.delete(
        f"/projects/{pid}",
        headers={"Origin": "http://127.0.0.1:5173", "X-CineMatrix-Token": token},
    )
    assert ok_del.status_code == 200


def test_sec05_knowledge_learn_enforces_provenance_and_confidence_cap():
    resp = client.post(
        "/knowledge/learn",
        json={
            "title": "Test Lesson",
            "content": "Hold the wide frame two seconds longer.",
            "source": "Spoofed Official Source",
            "confidence": 1.0,
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["source"] == "User Submitted"
    assert data["confidence"] <= 0.7


def test_sec05_knowledge_learn_rejects_malformed_or_nonfinite_confidence():
    for confidence in ("not-a-number", "NaN", "Infinity"):
        resp = client.post(
            "/knowledge/learn",
            json={"title": "Invalid confidence", "content": "Lesson", "confidence": confidence},
        )
        assert resp.status_code == 400


def test_sec04_story_doctor_chat_rejects_oversize_message():
    resp = client.post(
        "/projects/any-id/analysis/story-doctor/chat",
        json={"message": "x" * 4001},
    )
    assert resp.status_code == 413


def test_crit09_elevenlabs_runtime_voice_discovery_mocked(monkeypatch):
    monkeypatch.setenv("ELEVENLABS_API_KEY", "test-fake-key-not-real")
    ElevenLabsTTSAdapter.clear_cache()

    class _FakeResp:
        status_code = 200
        def json(self):
            return {
                "voices": [
                    {"voice_id": "live-voice-aaa", "name": "Studio Lead A"},
                    {"voice_id": "live-voice-bbb", "name": "Studio Narrator B"},
                ]
            }

    mock_get = AsyncMock(return_value=_FakeResp())
    with patch("providers.media_adapters.httpx.AsyncClient.get", mock_get):
        voices = asyncio.run(ElevenLabsTTSAdapter.list_voices(force_refresh=True))
        assert len(voices) == 2
        assert voices[0]["voice_id"] == "live-voice-aaa"

        resolved = asyncio.run(ElevenLabsTTSAdapter.resolve_voice_id("alloy"))
        assert resolved == "live-voice-aaa"

        resolved_onyx = asyncio.run(ElevenLabsTTSAdapter.resolve_voice_id("onyx"))
        assert resolved_onyx == "live-voice-bbb"

        ep = client.get("/media/elevenlabs/voices")
        assert ep.status_code == 200
        body = ep.json()
        assert body["configured"] is True
        assert "test-fake-key-not-real" not in ep.text
    ElevenLabsTTSAdapter.clear_cache()
