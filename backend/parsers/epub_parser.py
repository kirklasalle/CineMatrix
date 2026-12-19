"""
ePub Digital Publication Parser (Phase 6).
Extracts book metadata, chapters, narrative text, and dialogue from .epub files
with decompression-budget and XML entity-expansion guards.
"""
import io
import logging
import re
import zipfile
from typing import Any, Dict

try:
    from security_utils import (  # type: ignore
        MAX_ZIP_TOTAL_BYTES,
        safe_read_zip_member,
        safe_xml_fromstring,
        validate_zip_archive,
    )
except ImportError:
    from backend.security_utils import (  # type: ignore
        MAX_ZIP_TOTAL_BYTES,
        safe_read_zip_member,
        safe_xml_fromstring,
        validate_zip_archive,
    )

logger = logging.getLogger(__name__)


def parse_epub(file_bytes: bytes) -> Dict[str, Any]:
    """
    Parses an .epub archive and extracts chapters as scene units.
    """
    metadata = {
        "title": "Digital Publication",
        "author": "",
        "language": "en",
        "chapter_count": 0,
    }
    scenes = []

    try:
        with zipfile.ZipFile(io.BytesIO(file_bytes), "r") as zf:
            validate_zip_archive(zf)
            remaining_budget = MAX_ZIP_TOTAL_BYTES
            namelist = zf.namelist()

            # 1. Locate root opf file from META-INF/container.xml
            opf_path = ""
            if "META-INF/container.xml" in namelist:
                try:
                    container_xml, remaining_budget = safe_read_zip_member(
                        zf, "META-INF/container.xml", remaining_budget=remaining_budget
                    )
                    c_root = safe_xml_fromstring(container_xml)
                    for elem in c_root.iter():
                        if elem.tag.endswith("rootfile") and "full-path" in elem.attrib:
                            opf_path = elem.attrib["full-path"]
                            break
                except Exception as e:
                    logger.warning("Could not parse container.xml: %s", e)

            if not opf_path:
                opf_candidates = [n for n in namelist if n.endswith(".opf")]
                if opf_candidates:
                    opf_path = opf_candidates[0]

            # 2. Extract metadata from OPF
            if opf_path and opf_path in namelist:
                try:
                    opf_xml, remaining_budget = safe_read_zip_member(
                        zf, opf_path, remaining_budget=remaining_budget
                    )
                    opf_root = safe_xml_fromstring(opf_xml)
                    for elem in opf_root.iter():
                        if elem.tag.endswith("title") and elem.text:
                            metadata["title"] = elem.text.strip()
                        elif elem.tag.endswith("creator") and elem.text:
                            metadata["author"] = elem.text.strip()
                except Exception as e:
                    logger.warning("Could not parse OPF: %s", e)

            # 3. Extract text content from (x)html files
            html_files = [
                n for n in namelist
                if (n.endswith(".xhtml") or n.endswith(".html") or n.endswith(".htm"))
                and not n.lower().endswith("toc.xhtml")
                and not n.lower().endswith("cover.xhtml")
            ]
            html_files.sort()

            for h_file in html_files:
                raw_bytes, remaining_budget = safe_read_zip_member(
                    zf, h_file, remaining_budget=remaining_budget
                )
                raw_html = raw_bytes.decode("utf-8", errors="ignore")

                clean_text = re.sub(r'<style.*?</style>', '', raw_html, flags=re.DOTALL | re.IGNORECASE)
                clean_text = re.sub(r'<script.*?</script>', '', clean_text, flags=re.DOTALL | re.IGNORECASE)
                clean_text = re.sub(r'<[^>]+>', ' ', clean_text)
                clean_text = re.sub(r'\s+', ' ', clean_text).strip()

                if len(clean_text) < 30:
                    continue

                chapter_num = len(scenes) + 1
                heading = f"CHAPTER {chapter_num}"

                first_line = clean_text[:80]
                if "Chapter" in first_line or "CHAPTER" in first_line or "PROLOGUE" in first_line.upper():
                    heading = first_line.split(".")[0].strip()

                scenes.append({
                    "scene_number": chapter_num,
                    "heading": heading,
                    "content": clean_text,
                    "characters": [],
                })

            metadata["chapter_count"] = len(scenes)

    except Exception as e:
        logger.error("Failed to parse ePub archive: %s", e)
        raise ValueError(f"Invalid ePub publication: {e}")

    return {
        "metadata": metadata,
        "scenes": scenes,
        "chapter_count": len(scenes),
    }
