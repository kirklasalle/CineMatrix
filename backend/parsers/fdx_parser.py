"""
Final Draft FDX parser.

Final Draft's .fdx format is XML. Each paragraph has a Type attribute:
  "Scene Heading", "Action", "Character", "Dialogue",
  "Parenthetical", "Transition", "Shot", "General"

Preserves character cue lines, parentheticals, and newline boundaries so
Table Read and Fountain round-trip export retain full dialogue structure.
"""
import xml.etree.ElementTree as ET
from typing import Any, Dict, List

try:
    from security_utils import safe_xml_fromstring  # type: ignore
except ImportError:
    from backend.security_utils import safe_xml_fromstring  # type: ignore


def parse_fdx(content: str) -> List[Dict[str, Any]]:
    """
    Parse Final Draft XML content into a list of scene dicts.
    Returns the same shape as ScriptParser.parse():
      [{"heading": str, "text": str, "characters": List[str], "content": List[str]}]
    """
    try:
        root = safe_xml_fromstring(content)
    except ET.ParseError as e:
        raise ValueError(f"Invalid FDX XML: {e}")

    content_node = root.find("Content")
    if content_node is None:
        content_node = root.find(".//{*}Content")
    if content_node is None:
        raise ValueError("No <Content> element found in FDX file.")

    scenes: List[Dict[str, Any]] = []
    current_scene: Dict[str, Any] | None = None

    for para in content_node:
        tag = para.tag.split("}")[-1] if "}" in para.tag else para.tag
        if tag != "Paragraph":
            continue

        para_type = para.get("Type", "")
        text_parts = []
        for child in para:
            child_tag = child.tag.split("}")[-1] if "}" in child.tag else child.tag
            if child_tag == "Text" and child.text:
                text_parts.append(child.text)
        if para.text and para.text.strip():
            text_parts.insert(0, para.text.strip())

        full_text = " ".join(text_parts).strip()
        if not full_text:
            continue

        if para_type == "Scene Heading":
            if current_scene is not None:
                _finalize_scene(current_scene)
                scenes.append(current_scene)
            current_scene = {
                "heading": full_text,
                "content": [],
                "characters": set(),
            }
        elif para_type == "Character":
            if current_scene is not None:
                current_scene["characters"].add(full_text)
                if current_scene["content"] and current_scene["content"][-1] != "":
                    current_scene["content"].append("")
                current_scene["content"].append(full_text.upper())
        elif para_type in ("Dialogue", "Parenthetical"):
            if current_scene is not None:
                current_scene["content"].append(full_text)
            else:
                current_scene = {
                    "heading": "PREAMBLE",
                    "content": [full_text],
                    "characters": set(),
                }
        elif para_type in ("Action", "Transition", "Shot", "General"):
            if current_scene is not None:
                if current_scene["content"] and current_scene["content"][-1] != "":
                    current_scene["content"].append("")
                current_scene["content"].append(full_text)
                current_scene["content"].append("")
            else:
                current_scene = {
                    "heading": "PREAMBLE",
                    "content": [full_text],
                    "characters": set(),
                }

    if current_scene is not None:
        _finalize_scene(current_scene)
        scenes.append(current_scene)

    return scenes


def _finalize_scene(scene: Dict[str, Any]) -> None:
    lines = scene["content"]
    while lines and lines[0] == "":
        lines.pop(0)
    while lines and lines[-1] == "":
        lines.pop()
    scene["characters"] = list(scene["characters"])
    scene["text"] = "\n".join(lines)
