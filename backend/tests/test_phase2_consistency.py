import asyncio
import base64
from collections import Counter
from types import SimpleNamespace

from providers.openai_provider import OpenAIProvider
from security_utils import stable_seed
from storyboard_engine import StoryboardEngine
from story_doctor import StoryDoctor


_IMAGE = "data:image/png;base64," + base64.b64encode(b"generated-image").decode("ascii")
_REFERENCE = "data:image/png;base64," + base64.b64encode(b"character-reference").decode("ascii")


class _TextOnlyProvider:
    def get_name(self):
        return "Text only"

    def supports_image_references(self):
        return False

    async def generate_image(self, prompt, aspect_ratio="16:9"):
        return _IMAGE


class _ReferenceProvider(_TextOnlyProvider):
    def __init__(self):
        self.reference_call = None

    def supports_image_references(self):
        return True

    async def generate_image_with_references(self, prompt, reference_images, aspect_ratio="16:9"):
        self.reference_call = (prompt, reference_images, aspect_ratio)
        return {"image_url": _IMAGE, "model_used": "test", "provider": "test"}


def test_act_distribution_and_narrative_arc_share_boundaries():
    scenes = [
        {"scene_number": index, "heading": f"SCENE {index}", "content": ""}
        for index in range(1, 6)
    ]

    analysis = StoryDoctor.analyze_beat_sheet(scenes)
    arc = StoryDoctor.calculate_narrative_arc(scenes)
    arc_distribution = Counter(item["act_key"] for item in arc)

    assert analysis["act_distribution"] == {
        "act_1": 2,
        "act_2a": 1,
        "act_2b": 1,
        "act_3": 1,
    }
    assert dict(arc_distribution) == analysis["act_distribution"]
    assert [item["phase"] for item in arc] == [
        "Act I: Setup & Catalyst",
        "Act I: Setup & Catalyst",
        "Act IIA: Rising Action",
        "Act IIB: Complications & Crisis",
        "Act III: Climax & Resolution",
    ]


def test_turnaround_seed_is_process_independent():
    import hashlib

    expected = int.from_bytes(hashlib.sha256(b"character-42").digest()[:8], "big") % 997
    assert stable_seed("character-42") == expected


def test_storyboard_engine_conditions_supported_provider_with_character_reference():
    provider = _ReferenceProvider()
    engine = StoryboardEngine(provider)

    result = asyncio.run(
        engine.generate_visual(
            "A character enters a room",
            character_profiles=[{"name": "Mara", "visual_prompt": "red coat", "reference_image": _REFERENCE}],
        )
    )

    assert provider.reference_call is not None
    assert provider.reference_call[1] == [(b"character-reference", "image/png")]
    assert result["reference_images_used"] == 1
    assert result["reference_image_fallback_reason"] is None


def test_storyboard_engine_reports_text_only_reference_fallback():
    engine = StoryboardEngine(_TextOnlyProvider())

    result = asyncio.run(
        engine.generate_visual(
            "A character enters a room",
            character_profiles=[{"name": "Mara", "visual_prompt": "red coat", "reference_image": _REFERENCE}],
        )
    )

    assert result["reference_images_used"] == 0
    assert result["reference_image_fallback_reason"] == (
        "configured provider does not support image-conditioned generation"
    )


def test_storyboard_engine_reports_conditioning_failure_before_text_retry():
    class _FailingReferenceProvider(_ReferenceProvider):
        async def generate_image_with_references(self, prompt, reference_images, aspect_ratio="16:9"):
            raise RuntimeError("conditioning unavailable")

    engine = StoryboardEngine(_FailingReferenceProvider())

    result = asyncio.run(
        engine.generate_visual(
            "A character enters a room",
            character_profiles=[{"name": "Mara", "visual_prompt": "red coat", "reference_image": _REFERENCE}],
        )
    )

    assert result["reference_images_used"] == 0
    assert result["reference_image_fallback_reason"] == (
        "image-conditioned generation failed; retried with text prompt"
    )


def test_openai_reference_generation_uses_image_edit_endpoint():
    class _Images:
        def __init__(self):
            self.kwargs = None

        async def edit(self, **kwargs):
            self.kwargs = kwargs
            return SimpleNamespace(data=[SimpleNamespace(url=None, b64_json=base64.b64encode(b"result").decode())])

    images = _Images()
    provider = OpenAIProvider.__new__(OpenAIProvider)
    provider.client = SimpleNamespace(images=images)

    result = asyncio.run(
        provider.generate_image_with_references(
            "Keep character appearance consistent",
            [(b"ref-bytes", "image/png")],
        )
    )

    assert images.kwargs["model"] == "gpt-image-1"
    assert images.kwargs["image"] == [("character-reference-1.png", b"ref-bytes", "image/png")]
    assert images.kwargs["input_fidelity"] == "high"
    assert result["reference_images_used"] == 1
    assert result["image_url"].startswith("data:image/png;base64,")
