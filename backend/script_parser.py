import re
from typing import Any, Dict, List, Optional
from parsers.fountain_parser import parse_fountain  # type: ignore
from parsers.fdx_parser import parse_fdx  # type: ignore


class ScriptParser:
    @staticmethod
    def parse(content: str, format_hint: str = "auto") -> List[Dict[str, Any]]:
        """Parse any text-based script content into scene/section blocks.

        Format cascade (auto mode):
          1. FDX (Final Draft XML)
          2. Fountain
          3. Screenplay INT./EXT. headings
          4. Structured headings (ACT/SCENE/CHAPTER/etc.)
          5. Generic prose chunking
        """
        content = content.strip()
        if not content:
            return []

        if format_hint == "fdx":
            return parse_fdx(content)
        if format_hint == "fountain":
            return parse_fountain(content)

        if "<FinalDraft" in content[:512] or "FinalDraft" in content[:512]:
            try:
                scenes = parse_fdx(content)
                if scenes:
                    return scenes
            except Exception:
                pass

        if ScriptParser._looks_like_fountain(content):
            scenes = parse_fountain(content)
            if scenes:
                return scenes

        scenes = ScriptParser._parse_screenplay(content)
        if scenes:
            return scenes

        scenes = ScriptParser._parse_structured(content)
        if scenes:
            return scenes

        return ScriptParser._parse_prose(content)

    @staticmethod
    def _looks_like_fountain(content: str) -> bool:
        """Quick heuristic to detect Fountain-formatted text."""
        sample = content[:2048]
        lines = sample.split('\n')[:40]
        score = 0
        for line in lines:
            s = line.strip()
            if re.match(r'^\.\s+[A-Z]', s):
                score += 3
            if re.match(r'^(Title|Author|Draft date|Credit|Source):', s):
                score += 3
            if s.startswith('>') and s.endswith('<'):
                score += 2
            if re.match(r'^={3,}$', s):
                score += 1 if len(s) <= 6 else 0
        return score >= 3

    @staticmethod
    def _parse_screenplay(content: str) -> List[Dict[str, Any]]:
        """Parses standard screenplay format with INT./EXT. headings while preserving line breaks."""
        scene_pattern = re.compile(r'((?:EXT\.|INT\.|INT\./EXT\.|EXT\./INT\.)\s+.*)', re.IGNORECASE)

        scenes: List[Dict[str, Any]] = []
        lines: List[str] = content.split('\n')
        current_scene: Optional[Dict[str, Any]] = None

        for raw_line in lines:
            line = raw_line.strip()
            if not line:
                if current_scene is not None and current_scene["content"] and current_scene["content"][-1] != "":
                    current_scene["content"].append("")
                continue

            match = scene_pattern.match(line)
            if match:
                if current_scene is not None:
                    scenes.append(current_scene)
                current_scene = {
                    "heading": match.group(1),
                    "content": [],
                    "characters": set(),
                }
            elif current_scene is not None:
                current_scene["content"].append(line)
                if (
                    line.isupper()
                    and 1 < len(line) < 40
                    and not line.startswith(('INT.', 'EXT.', 'FADE', 'CUT TO'))
                ):
                    clean_char = re.sub(r'\s*\(.*?\)', '', line).strip()
                    if clean_char:
                        current_scene["characters"].add(clean_char)

        if current_scene is not None:
            scenes.append(current_scene)

        for scene in scenes:
            body = scene["content"]
            while body and body[0] == "":
                body.pop(0)
            while body and body[-1] == "":
                body.pop()
            scene["characters"] = list(scene["characters"])
            scene["text"] = "\n".join(body)

        return scenes

    @staticmethod
    def _parse_structured(content: str) -> List[Dict[str, Any]]:
        """Parses documents with chapter, act, scene, or section headings."""
        heading_pattern = re.compile(
            r'^(?:'
            r'(?:CHAPTER|Chapter|PART|Part)\s+[\dIVXLCDMivxlcdm]+[\.:\s]?.*'
            r'|(?:ACT|Act)\s+[\dIVXLCDMivxlcdm]+[\.:\s]?.*'
            r'|(?:SCENE|Scene)\s+[\dIVXLCDMivxlcdm]+[\.:\s]?.*'
            r'|(?:SECTION|Section)\s+[\d]+[\.:\s]?.*'
            r'|(?:PANEL|Panel)\s+[\d]+[\.:\s]?.*'
            r'|(?:PAGE|Page)\s+[\d]+[\.:\s]?.*'
            r')$',
            re.IGNORECASE | re.MULTILINE,
        )

        matches: List[re.Match[str]] = list(heading_pattern.finditer(content))
        if not matches:
            return []

        scenes: List[Dict[str, Any]] = []
        for i, match in enumerate(matches):
            start: int = match.end()
            end: int = matches[i + 1].start() if i + 1 < len(matches) else len(content)
            section_text: str = content[start:end].strip()

            lines: List[str] = [l.strip() for l in section_text.split('\n')]
            non_empty = [l for l in lines if l]
            characters: List[str] = []
            for line in non_empty:
                if line.isupper() and 1 < len(line) < 40:
                    characters.append(line)

            scenes.append({
                "heading": match.group(0).strip(),
                "content": non_empty,
                "text": "\n".join(lines).strip(),
                "characters": characters,
            })

        return scenes

    @staticmethod
    def _parse_prose(content: str) -> List[Dict[str, Any]]:
        """Fallback parser: splits any text into logical scene-sized chunks."""
        paragraphs: List[str] = re.split(r'\n\s*\n', content)
        paragraphs = [p.strip() for p in paragraphs if p.strip()]

        if not paragraphs:
            return []

        MAX_CHUNK_SIZE: int = 1500
        scenes: List[Dict[str, Any]] = []
        current_chunk: List[str] = []
        current_size: int = 0
        scene_number: int = 0

        for para in paragraphs:
            para_len: int = len(para)
            if current_size + para_len > MAX_CHUNK_SIZE and current_chunk:
                scene_number += 1
                chunk_text: str = "\n\n".join(current_chunk)
                first_line: str = current_chunk[0][:80].strip()
                scenes.append({
                    "heading": f"Section {scene_number}: {first_line}...",
                    "content": list(current_chunk),
                    "text": chunk_text,
                    "characters": [],
                })
                current_chunk = [para]
                current_size = para_len
            else:
                current_chunk.append(para)
                current_size += para_len

        if current_chunk:
            scene_number += 1
            chunk_text = "\n\n".join(current_chunk)
            first_line = current_chunk[0][:80].strip()
            scenes.append({
                "heading": f"Section {scene_number}: {first_line}...",
                "content": list(current_chunk),
                "text": chunk_text,
                "characters": [],
            })

        return scenes
