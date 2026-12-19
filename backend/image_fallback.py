"""
Image fallback policy.

When a provider cannot produce an image, CineMatrix substitutes a fallback.
By default the fallback is a locally rendered PNG placeholder (a data URI), so
no scene text leaves the machine. The Pollinations.ai cloud fallback embeds the
prompt in the image URL and is therefore used only when the user explicitly
opts in via the provider configuration (``allow_cloud_image_fallback``).
"""
import base64
import random
import textwrap
import urllib.parse
from io import BytesIO
from typing import Any, Dict, Optional

from PIL import Image, ImageDraw, ImageFont

PLACEHOLDER_MODEL = "Local Placeholder"
PLACEHOLDER_PROVIDER = "CineMatrix (local placeholder)"
CLOUD_MODEL = "Pollinations.ai"
CLOUD_PROVIDER = "Pollinations.ai (opt-in cloud fallback)"

_WIDTH, _HEIGHT = 1024, 576


def cloud_fallback_enabled(config: Any) -> bool:
    """Return True only when the persisted/submitted config explicitly opts in."""
    return bool(getattr(config, "allow_cloud_image_fallback", False)) if config is not None else False


def pollinations_url(prompt: str, seed: Optional[int] = None) -> str:
    """Build a Pollinations.ai image URL. The prompt text is embedded in the URL."""
    clean_prompt = prompt.strip().replace("\n", " ").replace("  ", " ")
    encoded = urllib.parse.quote(clean_prompt[:500])
    s = seed if seed is not None else random.randint(1000, 999999)
    return f"https://image.pollinations.ai/prompt/{encoded}?width=1024&height=576&nologo=true&seed={s}&model=flux"


def local_placeholder_data_uri(label: str = "", detail: str = "Image not generated") -> str:
    """Render a 16:9 storyboard placeholder PNG locally and return it as a data URI."""
    img = Image.new("RGB", (_WIDTH, _HEIGHT), (18, 20, 28))
    draw = ImageDraw.Draw(img)
    draw.rectangle([24, 24, _WIDTH - 24, _HEIGHT - 24], outline=(90, 96, 120), width=3)
    draw.line([24, 24, _WIDTH - 24, _HEIGHT - 24], fill=(40, 44, 58), width=2)
    draw.line([_WIDTH - 24, 24, 24, _HEIGHT - 24], fill=(40, 44, 58), width=2)

    try:
        font = ImageFont.load_default(size=28)
        small = ImageFont.load_default(size=20)
    except TypeError:  # Pillow < 10.1
        font = small = ImageFont.load_default()

    lines = textwrap.wrap((label or "Storyboard frame").strip(), width=48)[:3]
    y = _HEIGHT // 2 - 20 * len(lines) - 20
    for line in lines:
        draw.text((_WIDTH // 2, y), line, fill=(220, 224, 236), font=font, anchor="mm")
        y += 40
    draw.text((_WIDTH // 2, y + 10), detail, fill=(140, 146, 170), font=small, anchor="mm")

    buf = BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


def fallback_visual(
    prompt: str,
    *,
    allow_cloud: bool,
    label: str = "",
    seed: Optional[int] = None,
) -> Dict[str, Any]:
    """Return a fallback image result honouring the cloud opt-in policy."""
    if allow_cloud:
        return {
            "image_url": pollinations_url(prompt, seed=seed),
            "model_used": CLOUD_MODEL,
            "provider": CLOUD_PROVIDER,
        }
    return {
        "image_url": local_placeholder_data_uri(label),
        "model_used": PLACEHOLDER_MODEL,
        "provider": PLACEHOLDER_PROVIDER,
    }


def is_usable_image_reference(value: Any) -> bool:
    """True when a provider result looks like an image the UI/exporters can load."""
    if not isinstance(value, str):
        return False
    v = value.strip()
    return v.startswith(("http://", "https://", "data:image/", "/static/"))
