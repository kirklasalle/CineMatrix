"""
CineMatrix Studio — Master Cinematic Export Service (Oscar / Level 3).
Generates high-resolution PDF Storyboard Presentation Decks and ZIP image archives
with SSRF protection, static-directory containment, and CSV formula sanitization.
"""
import base64
import csv
import datetime
import io
import logging
import os
import re
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional

import httpx
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import landscape, letter
from reportlab.lib.utils import ImageReader, simpleSplit
from reportlab.pdfgen import canvas

try:
    from security_utils import (  # type: ignore
        sanitize_csv_cell,
        validate_external_image_url,
        validate_static_file_path,
    )
except ImportError:
    from backend.security_utils import (  # type: ignore
        sanitize_csv_cell,
        validate_external_image_url,
        validate_static_file_path,
    )

logger = logging.getLogger("storyboard.export")


def _static_dir() -> Path:
    return Path(os.environ.get("CINEMATRIX_STATIC_DIR") or (Path(__file__).resolve().parent / "static"))


class ExportService:
    @staticmethod
    def _fetch_image_reader(image_path_or_url: Optional[str], timeout: float = 8.0) -> Optional[ImageReader]:
        """
        Converts a validated static path, base64 data URI, or SSRF-safe HTTP URL
        into a ReportLab ImageReader. Returns None if the image cannot be loaded.
        """
        if not image_path_or_url or not isinstance(image_path_or_url, str):
            return None

        clean_path = image_path_or_url.strip()
        if not clean_path:
            return None

        # 1. Base64 Data URI
        if clean_path.startswith("data:image/"):
            try:
                base64_data = clean_path.split(",", 1)[1] if "," in clean_path else clean_path
                image_bytes = base64.b64decode(base64_data)
                return ImageReader(io.BytesIO(image_bytes))
            except Exception as e:
                logger.warning("EXPORT: Failed to decode base64 image: %s", e)
                return None

        # 2. Remote HTTP/HTTPS URL (SSRF-validated, no blind redirects)
        if clean_path.startswith(("http://", "https://")):
            try:
                safe_url = validate_external_image_url(clean_path)
                with httpx.Client(timeout=timeout, follow_redirects=False) as client:
                    resp = client.get(safe_url)
                    if resp.status_code == 200 and resp.content:
                        return ImageReader(io.BytesIO(resp.content))
                    logger.warning("EXPORT: Remote image fetch failed (HTTP %s): %s", resp.status_code, clean_path[:60])
            except Exception as e:
                logger.warning("EXPORT: Rejected/failed remote image (%s): %s", clean_path[:60], e)
                return None

        # 3. Local file path — strictly confined to STATIC_DIR
        static_file = validate_static_file_path(clean_path, _static_dir())
        if static_file is not None:
            try:
                return ImageReader(str(static_file))
            except Exception as e:
                logger.warning("EXPORT: Failed to read local image (%s): %s", static_file, e)
                return None

        return None

    @classmethod
    def generate_pdf_bytes(
        cls,
        project_name: str,
        frames: List[Dict[str, Any]],
        script_format: str = "Screenplay",
        storyboard_style: str = "Oscar Prestige",
    ) -> bytes:
        """
        Generates an Oscar-grade, landscape PDF Storyboard Deck.
        """
        pdf_buffer = io.BytesIO()
        c = canvas.Canvas(pdf_buffer, pagesize=landscape(letter))
        page_width, page_height = landscape(letter)

        bg_dark = HexColor("#090D16")
        card_bg = HexColor("#111827")
        accent_indigo = HexColor("#6366F1")
        accent_amber = HexColor("#F59E0B")
        accent_rose = HexColor("#F43F5E")
        text_primary = HexColor("#F8FAFC")
        text_secondary = HexColor("#94A3B8")
        text_muted = HexColor("#64748B")
        border_subtle = HexColor("#1E293B")

        # ─── COVER PAGE ────────────────────────────────────────────────────────
        c.setFillColor(bg_dark)
        c.rect(0, 0, page_width, page_height, fill=1, stroke=0)
        c.setFillColor(accent_indigo)
        c.rect(0, page_height - 8, page_width, 8, fill=1, stroke=0)

        c.setFillColor(text_primary)
        c.setFont("Helvetica-Bold", 32)
        c.drawString(60, page_height - 120, project_name or "Untitled Project")

        c.setFillColor(accent_indigo)
        c.setFont("Helvetica-Bold", 14)
        c.drawString(60, page_height - 150, "CINEMATIC STORYBOARD & PRODUCTION SHOT DECK")

        c.setFillColor(text_secondary)
        c.setFont("Helvetica", 11)
        c.drawString(60, page_height - 175, f"Format: {script_format.upper()}  ·  Art Direction: {storyboard_style}")

        c.setFillColor(card_bg)
        c.roundRect(60, page_height - 380, page_width - 120, 170, 10, fill=1, stroke=1)
        c.setStrokeColor(border_subtle)

        c.setFillColor(text_primary)
        c.setFont("Helvetica-Bold", 12)
        c.drawString(85, page_height - 240, "PROJECT SUMMARY")

        c.setFillColor(text_secondary)
        c.setFont("Helvetica", 10)
        c.drawString(85, page_height - 270, f"Total Visual Frames: {len(frames)}")
        c.drawString(85, page_height - 290, f"Generated On: {datetime.date.today().strftime('%B %d, %Y')}")
        c.drawString(85, page_height - 310, "Resolution Spec: 16:9 Cinematic Aspect Ratio")
        c.drawString(85, page_height - 330, "AI Engine: CineMatrix Studio Narrative Orchestrator")

        c.setFillColor(text_muted)
        c.setFont("Helvetica-Oblique", 10)
        quote_text = '“Every element is used because the story demands it — not as a syntax exercise.”'
        c.drawCentredString(page_width / 2.0, 95, quote_text)

        c.setFont("Helvetica-Bold", 8)
        c.setFillColor(HexColor("#475569"))
        c.drawCentredString(page_width / 2.0, 75, "CINEMATRIX STUDIO  ·  GOVERNED BY KIRK LASALLE'S 10 LAWS")

        c.showPage()

        # ─── FRAME PAGES ───────────────────────────────────────────────────────
        total_pages = len(frames) + 1

        for idx, frame in enumerate(frames):
            page_num = idx + 2

            c.setFillColor(bg_dark)
            c.rect(0, 0, page_width, page_height, fill=1, stroke=0)

            c.setFillColor(card_bg)
            c.rect(0, page_height - 50, page_width, 50, fill=1, stroke=0)
            c.setStrokeColor(border_subtle)
            c.setLineWidth(1)
            c.line(0, page_height - 50, page_width, page_height - 50)

            c.setFillColor(accent_indigo)
            c.setFont("Helvetica-Bold", 14)
            scene_num = frame.get("scene_number", idx + 1)
            heading = frame.get("heading", f"Scene {scene_num}")
            c.drawString(30, page_height - 32, f"SCENE {scene_num}: {heading.upper()}")

            intensity_type = frame.get("intensity_type", "Scene")
            intensity_score = frame.get("intensity_score", 5.0)
            if intensity_score is None:
                intensity_score = 5.0

            intensity_color = accent_rose if "Action" in intensity_type else (accent_amber if "Emotional" in intensity_type else text_muted)
            c.setFillColor(intensity_color)
            c.setFont("Helvetica-Bold", 10)
            c.drawRightString(page_width - 30, page_height - 32, f"{intensity_type.upper()}  ({round(float(intensity_score) * 10)}%)")

            img_x = 30
            img_y = page_height - 320
            img_w = 420
            img_h = 236

            c.setFillColor(HexColor("#0F172A"))
            c.setStrokeColor(border_subtle)
            c.roundRect(img_x, img_y, img_w, img_h, 8, fill=1, stroke=1)

            img_reader = cls._fetch_image_reader(frame.get("image_path"))
            if img_reader:
                try:
                    c.drawImage(img_reader, img_x, img_y, width=img_w, height=img_h, preserveAspectRatio=True, anchor='c')
                except Exception as e:
                    logger.warning("EXPORT: drawImage error: %s", e)
                    c.setFillColor(text_muted)
                    c.setFont("Helvetica-Bold", 12)
                    c.drawCentredString(img_x + img_w / 2.0, img_y + img_h / 2.0, "[Visual Render Error]")
            else:
                c.setFillColor(text_muted)
                c.setFont("Helvetica-Bold", 12)
                c.drawCentredString(img_x + img_w / 2.0, img_y + img_h / 2.0 + 10, "[Frame Visual Render]")
                c.setFont("Helvetica", 9)
                c.drawCentredString(img_x + img_w / 2.0, img_y + img_h / 2.0 - 10, "Visual generation pending or cached locally")

            desc_y = 50
            desc_h = img_y - desc_y - 15
            c.setFillColor(card_bg)
            c.roundRect(img_x, desc_y, img_w, desc_h, 8, fill=1, stroke=1)

            c.setFillColor(accent_indigo)
            c.setFont("Helvetica-Bold", 9)
            c.drawString(img_x + 15, desc_y + desc_h - 20, "VISUAL FRAME DESCRIPTION")

            c.setFillColor(text_primary)
            c.setFont("Helvetica", 9)
            description = frame.get("description", "")
            lines = simpleSplit(description, "Helvetica", 9, img_w - 30)
            text_obj = c.beginText(img_x + 15, desc_y + desc_h - 36)
            text_obj.setFont("Helvetica", 9)
            text_obj.setLeading(12)
            for line in lines[:8]:
                text_obj.textLine(line)
            c.drawText(text_obj)

            right_x = img_x + img_w + 20
            right_w = page_width - right_x - 30
            right_y = 50
            right_h = page_height - 50 - right_y - 20

            c.setFillColor(card_bg)
            c.roundRect(right_x, right_y, right_w, right_h, 8, fill=1, stroke=1)

            c.setFillColor(accent_indigo)
            c.setFont("Helvetica-Bold", 11)
            c.drawString(right_x + 18, right_y + right_h - 25, "CINEMATOGRAPHY SPECIFICATIONS")

            specs = [
                ("SHOT TYPE", frame.get("shot_type") or "Medium Shot"),
                ("CAMERA MOVEMENT", frame.get("camera_movement") or "Static"),
                ("LENS PACKAGE", frame.get("lens") or "50mm Prime"),
                ("LIGHTING SETUP", frame.get("lighting") or "Natural / Three-Point"),
            ]

            spec_curr_y = right_y + right_h - 55
            for label, val in specs:
                c.setFillColor(text_muted)
                c.setFont("Helvetica-Bold", 8)
                c.drawString(right_x + 18, spec_curr_y, label)

                c.setFillColor(text_primary)
                c.setFont("Helvetica", 10)
                c.drawString(right_x + 18, spec_curr_y - 14, str(val))
                spec_curr_y -= 38

            moment = frame.get("moment_summary")
            if moment:
                c.setStrokeColor(border_subtle)
                c.line(right_x + 18, spec_curr_y + 10, right_x + right_w - 18, spec_curr_y + 10)

                c.setFillColor(accent_amber)
                c.setFont("Helvetica-Bold", 9)
                c.drawString(right_x + 18, spec_curr_y - 5, "DIRECTOR'S MOMENT FOCUS")

                c.setFillColor(text_secondary)
                c.setFont("Helvetica-Oblique", 9)
                moment_lines = simpleSplit(f'“{moment}”', "Helvetica-Oblique", 9, right_w - 36)
                m_obj = c.beginText(right_x + 18, spec_curr_y - 22)
                m_obj.setFont("Helvetica-Oblique", 9)
                m_obj.setLeading(12)
                for m_line in moment_lines[:4]:
                    m_obj.textLine(m_line)
                c.drawText(m_obj)

            c.setFillColor(text_muted)
            c.setFont("Helvetica", 8)
            c.drawString(30, 22, f"CineMatrix Studio  ·  Project: {project_name}")
            c.drawRightString(page_width - 30, 22, f"Page {page_num} of {total_pages}")

            c.showPage()

        c.save()
        pdf_buffer.seek(0)
        return pdf_buffer.getvalue()

    @classmethod
    def generate_zip_bytes(
        cls,
        project_name: str,
        frames: List[Dict[str, Any]],
    ) -> bytes:
        """
        Packs validated storyboard frame images and a formula-safe shot-list CSV
        into a downloadable ZIP archive.
        """
        zip_buffer = io.BytesIO()
        with zipfile.ZipFile(zip_buffer, "w", compression=zipfile.ZIP_DEFLATED) as zipf:
            csv_output = io.StringIO()
            writer = csv.writer(csv_output)
            writer.writerow([
                "Scene #", "Heading", "Shot Type", "Camera Movement", "Lens",
                "Lighting", "Intensity Score", "Intensity Type", "Moment Summary", "Description",
            ])
            for f in frames:
                writer.writerow([
                    sanitize_csv_cell(f.get("scene_number", "")),
                    sanitize_csv_cell(f.get("heading", "")),
                    sanitize_csv_cell(f.get("shot_type", "")),
                    sanitize_csv_cell(f.get("camera_movement", "")),
                    sanitize_csv_cell(f.get("lens", "")),
                    sanitize_csv_cell(f.get("lighting", "")),
                    sanitize_csv_cell(f.get("intensity_score", "")),
                    sanitize_csv_cell(f.get("intensity_type", "")),
                    sanitize_csv_cell(f.get("moment_summary", "")),
                    sanitize_csv_cell(f.get("description", "")),
                ])
            zipf.writestr("shot_list.csv", csv_output.getvalue().encode("utf-8"))

            for idx, frame in enumerate(frames):
                img_path = frame.get("image_path")
                if not img_path or not isinstance(img_path, str):
                    continue

                scene_num = frame.get("scene_number", idx + 1)
                intensity_slug = re.sub(r"[^a-zA-Z0-9]", "_", frame.get("intensity_type", "scene")).lower()
                clean_filename = f"scene_{scene_num:02d}_{intensity_slug}.png"
                clean_ref = img_path.strip()

                if clean_ref.startswith("data:image/"):
                    try:
                        base64_data = clean_ref.split(",", 1)[1] if "," in clean_ref else clean_ref
                        image_bytes = base64.b64decode(base64_data)
                        zipf.writestr(f"frames/{clean_filename}", image_bytes)
                    except Exception as e:
                        logger.warning("ZIP: Could not decode base64 frame %s: %s", scene_num, e)
                elif clean_ref.startswith(("http://", "https://")):
                    try:
                        safe_url = validate_external_image_url(clean_ref)
                        with httpx.Client(timeout=8.0, follow_redirects=False) as client:
                            resp = client.get(safe_url)
                            if resp.status_code == 200 and resp.content:
                                zipf.writestr(f"frames/{clean_filename}", resp.content)
                    except Exception as e:
                        logger.warning("ZIP: Rejected/failed remote frame %s: %s", scene_num, e)
                else:
                    static_file = validate_static_file_path(clean_ref, _static_dir())
                    if static_file is not None:
                        try:
                            zipf.write(str(static_file), arcname=f"frames/{clean_filename}")
                        except Exception as e:
                            logger.warning("ZIP: Could not pack local frame %s: %s", scene_num, e)

        zip_buffer.seek(0)
        return zip_buffer.getvalue()

    @staticmethod
    def generate_cbz_bytes(
        project_name: str,
        frames: List[Dict[str, Any]],
        writer: str = "Kirk LaSalle",
    ) -> bytes:
        """
        Packages storyboard frames into a standard .cbz comic archive with ComicInfo.xml metadata.
        """
        try:
            from parsers.comic_parser import create_cbz_package  # type: ignore
        except ImportError:
            from backend.parsers.comic_parser import create_cbz_package  # type: ignore
        return create_cbz_package(
            title=project_name,
            frames=frames,
            metadata={"writer": writer, "series": project_name},
        )
