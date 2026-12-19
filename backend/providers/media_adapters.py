"""
CineMatrix Studio — Tier-2 Media Adapters (NOV-01, NOV-05).
Provides optional cloud neural audio (ElevenLabs TTS) and AI Image-to-Video
(Google Veo / Runway / Kling) adapters with automatic, zero-failure fallback
to the local-first 24 FPS H.264 Ken Burns engine and OpenAI / Web Speech TTS.
"""
from __future__ import annotations

import base64
import logging
import os
from typing import Any, Dict, Optional

import httpx

logger = logging.getLogger("storyboard.media_adapters")

ELEVENLABS_VOICE_MAP: Dict[str, str] = {
    "alloy": "21m00Tcm4TlvDq8ikWAM",    # Rachel (balanced narrator)
    "echo": "TxGEqnHWrfWFTfGW9XjX",     # Josh (crisp male lead)
    "fable": "EXAVITQu4vr4xnSDxMaL",    # Bella (expressive dramatic)
    "onyx": "VR6AewLTigWG4xSOukaG",     # Arnold (deep authoritative baritone)
    "nova": "MF3mGyEYCl7XYWbV9V6O",     # Elli (dynamic female lead)
    "shimmer": "AZnzlk1XvdvUeBnXmlld",  # Domi (bright energetic female)
}


class ElevenLabsTTSAdapter:
    """Optional ElevenLabs neural voice synthesis adapter (activated via ELEVENLABS_API_KEY)."""

    BASE_URL = "https://api.elevenlabs.io/v1/text-to-speech"

    @classmethod
    def is_configured(cls) -> bool:
        return bool((os.environ.get("ELEVENLABS_API_KEY") or "").strip())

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

        el_voice = ELEVENLABS_VOICE_MAP.get(voice_id, voice_id if len(voice_id) > 12 else ELEVENLABS_VOICE_MAP["alloy"])
        url = f"{cls.BASE_URL}/{el_voice}"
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
