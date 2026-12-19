"""
CineMatrix Studio — Tier-2 Media Adapters (NOV-01, NOV-05, CRIT-09).
Provides optional cloud neural audio (ElevenLabs TTS with runtime voice discovery)
and a capability registry for optional AI Image-to-Video engines (Veo / Runway / Kling)
with automatic fallback to the local-first 24 FPS H.264 Ken Burns engine.
"""
from __future__ import annotations

import base64
import json
import logging
import os
import time
from typing import Any, Dict, List, Optional

import httpx

logger = logging.getLogger("storyboard.media_adapters")

SLOT_ORDER = ("alloy", "echo", "fable", "onyx", "nova", "shimmer")
_VOICE_CACHE_TTL_S = 600.0  # 10 minutes
_voice_cache: Dict[str, Any] = {"fetched_at": 0.0, "voices": []}


class ElevenLabsTTSAdapter:
    """Optional ElevenLabs neural voice synthesis adapter (activated via ELEVENLABS_API_KEY)."""

    BASE_URL = "https://api.elevenlabs.io/v1"

    @classmethod
    def is_configured(cls) -> bool:
        return bool((os.environ.get("ELEVENLABS_API_KEY") or "").strip())

    @classmethod
    def clear_cache(cls) -> None:
        _voice_cache["fetched_at"] = 0.0
        _voice_cache["voices"] = []

    @classmethod
    async def list_voices(cls, *, force_refresh: bool = False) -> List[Dict[str, str]]:
        """Discover voices dynamically from GET /v1/voices with a 10-minute cache (CRIT-09)."""
        api_key = (os.environ.get("ELEVENLABS_API_KEY") or "").strip()
        if not api_key:
            return []

        now = time.monotonic()
        if not force_refresh and _voice_cache["voices"] and (now - _voice_cache["fetched_at"]) < _VOICE_CACHE_TTL_S:
            return list(_voice_cache["voices"])

        try:
            async with httpx.AsyncClient(timeout=12.0) as client:
                resp = await client.get(
                    f"{cls.BASE_URL}/voices",
                    headers={"xi-api-key": api_key, "Accept": "application/json"},
                )
                if resp.status_code == 200:
                    payload = resp.json()
                    raw = payload.get("voices") if isinstance(payload, dict) else []
                    voices = [
                        {"voice_id": str(v.get("voice_id", "")), "name": str(v.get("name", ""))}
                        for v in (raw or [])
                        if isinstance(v, dict) and v.get("voice_id")
                    ]
                    _voice_cache["voices"] = voices
                    _voice_cache["fetched_at"] = now
                    return list(voices)
                logger.warning("ELEVENLABS: GET /v1/voices HTTP %s", resp.status_code)
        except Exception as exc:
            logger.warning("ELEVENLABS: Voice discovery failed: %s", exc)
        return []

    @classmethod
    async def resolve_voice_id(cls, slot_or_id: str) -> Optional[str]:
        """
        Resolve a CineMatrix voice slot (`alloy`..`shimmer`) to a live ElevenLabs voice ID.
        Honors `CINEMATRIX_ELEVENLABS_VOICES` JSON env override first, then fetched voices.
        """
        override_raw = (os.environ.get("CINEMATRIX_ELEVENLABS_VOICES") or "").strip()
        if override_raw:
            try:
                overrides = json.loads(override_raw)
                if isinstance(overrides, dict) and slot_or_id in overrides:
                    return str(overrides[slot_or_id])
            except json.JSONDecodeError:
                logger.warning("ELEVENLABS: Invalid JSON in CINEMATRIX_ELEVENLABS_VOICES")

        voices = await cls.list_voices()
        if not voices:
            return None

        valid_ids = {v["voice_id"] for v in voices}
        if slot_or_id in valid_ids:
            return slot_or_id

        # Round-robin assignment across discovered account voices by slot index
        slot_idx = SLOT_ORDER.index(slot_or_id) if slot_or_id in SLOT_ORDER else 0
        return voices[slot_idx % len(voices)]["voice_id"]

    @classmethod
    async def synthesize_mp3_base64(
        cls,
        text: str,
        voice_id: str = "alloy",
        model_id: str = "eleven_multilingual_v2",
    ) -> Optional[str]:
        api_key = (os.environ.get("ELEVENLABS_API_KEY") or "").strip()
        if not api_key or not text.strip():
            return None

        el_voice = await cls.resolve_voice_id(voice_id)
        if not el_voice:
            logger.warning("ELEVENLABS: No live voice available for slot %r", voice_id)
            return None

        url = f"{cls.BASE_URL}/text-to-speech/{el_voice}"
        headers = {
            "xi-api-key": api_key,
            "Accept": "audio/mpeg",
            "Content-Type": "application/json",
        }
        payload = {
            "text": text[:2500],
            "model_id": model_id,
            "voice_settings": {"stability": 0.45, "similarity_boost": 0.78},
        }
        try:
            async with httpx.AsyncClient(timeout=25.0) as client:
                resp = await client.post(url, headers=headers, json=payload)
                if resp.status_code == 200 and resp.content:
                    return base64.b64encode(resp.content).decode("utf-8")
                logger.warning("ELEVENLABS: HTTP %s (%s)", resp.status_code, resp.text[:160])
        except Exception as exc:
            logger.warning("ELEVENLABS: Synthesis failed, falling back: %s", exc)
        return None


class Tier2VideoAdapter:
    """
    Registry and capability inspector for optional Tier-2 AI Image-to-Video engines
    (Veo, Runway Gen-3, Kling). Defaults cleanly to the instant local H.264 Ken Burns tier.
    Generation implementations are tracked as future R&D (`status: registry_only`).
    """

    @staticmethod
    def list_capabilities() -> Dict[str, Any]:
        veo_ready = bool((os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY") or "").strip())
        runway_ready = bool((os.environ.get("RUNWAY_API_KEY") or "").strip())
        kling_ready = bool((os.environ.get("KLING_API_KEY") or "").strip())
        return {
            "active_default": "local_h264_ken_burns",
            "tiers": [
                {
                    "id": "local_h264_ken_burns",
                    "name": "Local 24 FPS H.264 Ken Burns + Score Mux",
                    "tier": "tier_1_local",
                    "ready": True,
                    "status": "active",
                    "offline": True,
                },
                {
                    "id": "google_veo",
                    "name": "Google Veo Image-to-Video",
                    "tier": "tier_2_cloud",
                    "ready": False,
                    "status": "registry_only",
                    "key_present": veo_ready,
                    "env_var": "GEMINI_API_KEY",
                },
                {
                    "id": "runway_gen3",
                    "name": "Runway Gen-3 Alpha Turbo",
                    "tier": "tier_2_cloud",
                    "ready": False,
                    "status": "registry_only",
                    "key_present": runway_ready,
                    "env_var": "RUNWAY_API_KEY",
                },
                {
                    "id": "kling_video",
                    "name": "Kling AI Motion Video",
                    "tier": "tier_2_cloud",
                    "ready": False,
                    "status": "registry_only",
                    "key_present": kling_ready,
                    "env_var": "KLING_API_KEY",
                },
            ],
            "audio_adapters": {
                "local_numpy_dsp": {"ready": True, "offline": True},
                "elevenlabs_tts": {"ready": ElevenLabsTTSAdapter.is_configured(), "env_var": "ELEVENLABS_API_KEY"},
            },
        }
