"""
Comic Archive Parser & Generator (Phase 6).
Handles .cbz (ZIP) comic book archives with decompression-budget and XML guards,
extracts ComicInfo.xml metadata, and packages storyboard frames as real PNG pages.
"""
import base64
import io
import logging
import os
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any, Dict, List, Optional

import httpx

try:
    from image_fallback import local_placeholder_data_uri  # type: ignore
    from security_utils import (  # type: ignore
        MAX_ZIP_TOTAL_BYTES,
        safe_read_zip_member,
        safe_xml_fromstring,
        validate_external_image_url,
        validate_static_file_path,
        validate_zip_archive,
    )
except ImportError:
    from backend.image_fallback import local_placeholder_data_uri  # type: ignore
    from backend.security_utils import (  # type: ignore
        MAX_ZIP_TOTAL_BYTES,
        safe_read_zip_member,
        safe_xml_fromstring,
        validate_external_image_url,
        validate_static_file_path,
        validate_zip_archive,
    )

logger = logging.getLogger(__name__)

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp"}


def _static_dir() -> Path:
    return Path(os.environ.get("CINEMATRIX_STATIC_DIR") or (Path(__file__).resolve().parent.parent / "static"))


def _resolve_frame_png_bytes(frame: Dict[str, Any], page_num: int) -> bytes:
    """Resolve a frame's image into PNG/image bytes, falling back to a local rendered placeholder."""
    image_ref = (frame.get("image_path") or "").strip()

    if image_ref.startswith("data:image/"):
        try:
            payload = image_ref.split(",", 1)[1]
            return base64.b64decode(payload)
        except Exception as exc:
            logger.warning("CBZ: Failed to decode base64 frame %s: %s", page_num, exc)

    elif image_ref.startswith(("http://", "https://")):
        try:
            safe_url = validate_external_image_url(image_ref)
            with httpx.Client(timeout=8.0, follow_redirects=False) as client:
                resp = client.get(safe_url)
                if resp.status_code == 200 and resp.content:
                    return resp.content
        except Exception as exc:
            logger.warning("CBZ: Skipping remote frame %s: %s", page_num, exc)

    elif image_ref:
        static_file = validate_static_file_path(image_ref, _static_dir())
        if static_file is not None:
            try:
                return static_file.read_bytes()
            except Exception as exc:
                logger.warning("CBZ: Could not read local static frame %s: %s", page_num, exc)

    # Render a valid local PNG placeholder so exported CBZ archives always have real pages
    heading = frame.get("heading") or f"Page {page_num}"
    summary = (frame.get("description") or frame.get("moment_summary") or "Storyboard panel")[:80]
    placeholder_uri = local_placeholder_data_uri(label=heading, detail=summary)
    return base64.b64decode(placeholder_uri.split(",", 1)[1])


def parse_cbz(file_bytes: bytes) -> Dict[str, Any]:
    """
    Parses a .cbz (ZIP) archive with bounded decompression and XML entity guards.
    Extracts ComicInfo.xml metadata and image page entries.
    """
    metadata = {
        "title": "Comic Book / Graphic Novel",
        "series": "",
        "issue": "1",
        "writer": "",
        "penciller": "",
        "summary": "",
        "page_count": 0,
    }
    scenes = []

    try:
        with zipfile.ZipFile(io.BytesIO(file_bytes), "r") as zf:
            validate_zip_archive(zf)
            remaining_budget = MAX_ZIP_TOTAL_BYTES
            namelist = zf.namelist()

            # 1. Parse ComicInfo.xml if present
            comic_info_files = [n for n in namelist if n.lower().endswith("comicinfo.xml")]
            if comic_info_files:
                try:
                    xml_content, remaining_budget = safe_read_zip_member(
                        zf, comic_info_files[0], remaining_budget=remaining_budget
                    )
                    root = safe_xml_fromstring(xml_content)
                    if root.find("Title") is not None and root.find("Title").text:
                        metadata["title"] = root.find("Title").text
                    if root.find("Series") is not None and root.find("Series").text:
                        metadata["series"] = root.find("Series").text
                    if root.find("Number") is not None and root.find("Number").text:
                        metadata["issue"] = root.find("Number").text
                    if root.find("Writer") is not None and root.find("Writer").text:
                        metadata["writer"] = root.find("Writer").text
                    if root.find("Penciller") is not None and root.find("Penciller").text:
                        metadata["penciller"] = root.find("Penciller").text
                    if root.find("Summary") is not None and root.find("Summary").text:
                        metadata["summary"] = root.find("Summary").text
                except Exception as e:
                    logger.warning("Could not parse ComicInfo.xml: %s", e)

            # 2. Extract image page files sorted alphabetically
            image_files = [
                n for n in namelist
                if os.path.splitext(n.lower())[1] in IMAGE_EXTENSIONS and not n.startswith("__MACOSX")
            ]
            image_files.sort()
            metadata["page_count"] = len(image_files)

            for idx, img_name in enumerate(image_files):
                page_num = idx + 1
                heading = f"PAGE {page_num}"
                if metadata["series"]:
                    heading += f" ({metadata['series']} #{metadata['issue']})"

                desc = f"Comic illustration page {page_num} of {len(image_files)} from '{metadata['title']}'."
                if metadata["summary"] and idx == 0:
                    desc += f" Story Summary: {metadata['summary']}"

                scenes.append({
                    "scene_number": page_num,
                    "heading": heading,
                    "content": desc,
                    "characters": [],
                    "image_filename": img_name,
                })

    except Exception as e:
        logger.error("Failed to parse CBZ archive: %s", e)
        raise ValueError(f"Invalid CBZ comic archive: {e}")

    return {
        "metadata": metadata,
        "scenes": scenes,
        "page_count": len(scenes),
    }


def create_cbz_package(
    title: str,
    frames: List[Dict[str, Any]],
    metadata: Optional[Dict[str, str]] = None,
) -> bytes:
    """
    Creates a compliant .cbz comic book package with embedded ComicInfo.xml and
    PNG page images (round-trippable by comic readers and parse_cbz).
    """
    meta = metadata or {}
    series_title = meta.get("series") or title
    writer = meta.get("writer") or "Kirk LaSalle"
    summary = meta.get("summary") or f"Storyboard & Graphic Novel adaptation of {title}."

    root = ET.Element("ComicInfo")
    ET.SubElement(root, "Title").text = title
    ET.SubElement(root, "Series").text = series_title
    ET.SubElement(root, "Number").text = meta.get("issue", "1")
    ET.SubElement(root, "Writer").text = writer
    ET.SubElement(root, "Penciller").text = "CineMatrix Studio"
    ET.SubElement(root, "Summary").text = summary
    ET.SubElement(root, "PageCount").text = str(len(frames))

    xml_bytes = ET.tostring(root, encoding="utf-8", xml_declaration=True)

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("ComicInfo.xml", xml_bytes)

        for idx, frame in enumerate(frames):
            page_num = idx + 1
            img_bytes = _resolve_frame_png_bytes(frame, page_num)
            zf.writestr(f"page_{page_num:03d}.png", img_bytes)

            caption_text = (
                f"PAGE {page_num} - {frame.get('heading', '')}\n\n"
                f"{frame.get('description', '')}\n\n"
                f"Moment: {frame.get('moment_summary', '')}"
            )
            zf.writestr(f"notes/page_{page_num:03d}.txt", caption_text.encode("utf-8"))

    return buf.getvalue()
