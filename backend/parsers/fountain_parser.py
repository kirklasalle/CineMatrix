"""
Fountain screenplay format parser.

Fountain is a plain-text markup language for screenwriting (https://fountain.io/syntax).
Preserves speaker cues, parentheticals, action blocks, and blank-line boundaries
so downstream Table Read and Fountain round-trip export retain full dialogue structure.
"""
import re
from typing import Any, Dict, List, Optional

_SCENE_HEADING_RE = re.compile(
    r'^(?:INT\.|EXT\.|INT\./EXT\.|EXT\./INT\.|I/E\.)\s+',
    re.IGNORECASE,
)
_FORCED_HEADING_RE = re.compile(r'^\.\s*\S')
_TRANSITION_RE = re.compile(r'^[A-Z\s]+TO:\s*$|^FADE\s+(IN:|OUT\.|TO BLACK\.?)\s*$', re.IGNORECASE)
_CHARACTER_RE = re.compile(r'^[A-Z][A-Z0-9\s\.\-\']+\s*(?:[\(\[][^)\]]*[\)\]]\s*)*$')
_BONEYARD_RE = re.compile(r'/\*.*?\*/', re.DOTALL)
_NOTE_RE = re.compile(r'\[\[.*?\]\]', re.DOTALL)
_SECTION_RE = re.compile(r'^#{1,3}\s+')
_SYNOPSIS_RE = re.compile(r'^=\s+')


def parse_fountain(content: str) -> List[Dict[str, Any]]:
    """
    Parse Fountain-formatted text into a list of scene dicts.
    Preserves newline-delimited screenplay structure (including character cues
    and dialogue blocks) in ``scene["text"]`` for Table Read & export parity.
    """
    content = _BONEYARD_RE.sub('', content)
    content = _NOTE_RE.sub('', content)
    content = _strip_title_page(content)

    lines = content.split('\n')
    scenes: List[Dict[str, Any]] = []
    current_scene: Optional[Dict[str, Any]] = None
    prev_was_blank = True

    for raw_line in lines:
        line = raw_line.rstrip()

        if not line.strip():
            prev_was_blank = True
            if current_scene is not None and current_scene["content"] and current_scene["content"][-1] != "":
                current_scene["content"].append("")
            continue

        if _SECTION_RE.match(line) or _SYNOPSIS_RE.match(line):
            prev_was_blank = False
            continue

        # Scene heading detection
        if prev_was_blank and (_SCENE_HEADING_RE.match(line) or _FORCED_HEADING_RE.match(line)):
            heading = line.lstrip('. ').strip()
            if current_scene is not None:
                _finalize_scene(current_scene)
                scenes.append(current_scene)
            current_scene = {"heading": heading, "content": [], "characters": set()}
            prev_was_blank = False
            continue

        # Transition — skip, does not belong in a scene's body
        if prev_was_blank and _TRANSITION_RE.match(line.strip()):
            prev_was_blank = False
            continue

        # Character cue (must follow a blank line) — retain cue line for dialogue extraction
        stripped = line.strip()
        if prev_was_blank and _CHARACTER_RE.match(stripped) and current_scene is not None:
            char_name = re.sub(r'\s*[\(\[][^)\]]*[\)\]]', '', stripped).strip()
            if char_name:
                current_scene["characters"].add(char_name)
                if current_scene["content"] and current_scene["content"][-1] != "":
                    current_scene["content"].append("")
                current_scene["content"].append(stripped)
            prev_was_blank = False
            continue

        # Action, dialogue, or parenthetical line
        if current_scene is not None:
            current_scene["content"].append(stripped)
        else:
            current_scene = {
                "heading": "OPENING",
                "content": [stripped],
                "characters": set(),
            }

        prev_was_blank = False

    if current_scene is not None:
        _finalize_scene(current_scene)
        scenes.append(current_scene)

    return scenes


def _strip_title_page(content: str) -> str:
    """Remove Fountain title page key:value block if present."""
    lines = content.split('\n')
    for i, line in enumerate(lines):
        if not line.strip():
            return '\n'.join(lines[i:])
        if ':' not in line:
            return content
    return content


def _finalize_scene(scene: Dict[str, Any]) -> None:
    # Trim leading/trailing blank separator lines
    lines = scene["content"]
    while lines and lines[0] == "":
        lines.pop(0)
    while lines and lines[-1] == "":
        lines.pop()
    scene["characters"] = list(scene["characters"])
    scene["text"] = "\n".join(lines)
