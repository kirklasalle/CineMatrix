"""
CineMatrix Studio — Graphic Novel Creation Studio (Phase 9).
Provides multi-panel layout templates, speech balloon & caption placement,
and CMYK-styled print PDF generation with embedded panel artwork.
"""
import io
import logging
from typing import Any, Dict, List, Optional

from reportlab.lib.colors import CMYKColor
from reportlab.lib.pagesizes import letter, portrait
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen import canvas

try:
    from export_service import ExportService  # type: ignore
except ImportError:
    from backend.export_service import ExportService  # type: ignore

logger = logging.getLogger(__name__)

PANEL_LAYOUT_PRESETS = {
    "1_splash": {
        "name": "Full Splash Page",
        "panels_per_page": 1,
        "description": "High-impact single full-bleed hero splash illustration.",
    },
    "2_cinematic": {
        "name": "2-Panel Widescreen Split",
        "panels_per_page": 2,
        "description": "Two equal widescreen cinematic panels for dramatic confrontation.",
    },
    "3_strip": {
        "name": "3-Panel Classic Strip",
        "panels_per_page": 3,
        "description": "Three sequential stacked horizontal panels.",
    },
    "4_quadrant": {
        "name": "4-Panel Action Grid",
        "panels_per_page": 4,
        "description": "Balanced 2x2 grid for rapid beat-to-beat action pacing.",
    },
    "6_grid": {
        "name": "6-Panel Manga / BD Grid",
        "panels_per_page": 6,
        "description": "2x3 grid popular in manga and European graphic albums.",
    },
    "9_classic": {
        "name": "9-Panel Watchmen Grid",
        "panels_per_page": 9,
        "description": "Strict 3x3 uniform grid for dense literary pacing and formal rhythm.",
    },
    "webtoon_scroll": {
        "name": "Vertical Webtoon Continuous",
        "panels_per_page": 4,
        "description": "Optimized continuous vertical scroll spacing for mobile reading.",
    },
}


class GraphicNovelEngine:
    """Graphic novel page compiler, panel sequencer, and speech balloon placer."""

    @staticmethod
    def paginate_scenes(
        scenes: List[Dict[str, Any]],
        frames: Optional[List[Dict[str, Any]]] = None,
        layout_preset: str = "4_quadrant",
    ) -> List[Dict[str, Any]]:
        """Organizes screenplay scenes into sequential graphic novel pages."""
        preset = PANEL_LAYOUT_PRESETS.get(layout_preset, PANEL_LAYOUT_PRESETS["4_quadrant"])
        panels_per_page = preset["panels_per_page"]

        frame_map = {}
        if frames:
            for f in frames:
                frame_map[f.get("scene_number", 1)] = f

        pages = []
        current_page_panels = []
        page_counter = 1

        for idx, s in enumerate(scenes):
            scene_num = s.get("scene_number", idx + 1)
            frame = frame_map.get(scene_num, {})

            dialogue_lines = []
            content = s.get("content", "")
            for line in content.split("\n"):
                t = line.strip()
                if t and not t.startswith(("INT.", "EXT.")) and len(t) < 120:
                    dialogue_lines.append(t)

            panel_data = {
                "panel_index": (len(current_page_panels) % panels_per_page) + 1,
                "scene_number": scene_num,
                "heading": s.get("heading", f"PANEL {scene_num}"),
                "description": frame.get("description") or s.get("content", ""),
                "moment_summary": frame.get("moment_summary", "Dramatic Action"),
                "image_path": frame.get("image_path", ""),
                "dialogue_balloons": dialogue_lines[:2],
                "caption": f"{s.get('heading', '')}." if not dialogue_lines else "",
            }
            current_page_panels.append(panel_data)

            if len(current_page_panels) >= panels_per_page or idx == len(scenes) - 1:
                pages.append({
                    "page_number": page_counter,
                    "layout": layout_preset,
                    "layout_name": preset["name"],
                    "panels": current_page_panels,
                })
                current_page_panels = []
                page_counter += 1

        return pages

    @staticmethod
    def generate_print_pdf(
        project_name: str,
        pages: List[Dict[str, Any]],
        writer: str = "Kirk LaSalle",
    ) -> bytes:
        """
        Generates a vector print-ready Graphic Novel PDF using CMYK print colors
        and embedded storyboard artwork for every panel with a valid image_path.
        """
        buffer = io.BytesIO()
        c = canvas.Canvas(buffer, pagesize=portrait(letter))
        w, h = portrait(letter)

        cmyk_rich_black = CMYKColor(0.4, 0.3, 0.3, 0.95)
        cmyk_crimson = CMYKColor(0.0, 0.87, 0.68, 0.12)
        cmyk_white = CMYKColor(0.0, 0.0, 0.0, 0.0)
        cmyk_slate = CMYKColor(0.25, 0.15, 0.05, 0.45)
        cmyk_panel_bg = CMYKColor(0.02, 0.01, 0.0, 0.02)
        cmyk_ink = CMYKColor(0.0, 0.0, 0.0, 1.0)

        # ── Cover Page ──
        c.setFillColor(cmyk_rich_black)
        c.rect(0, 0, w, h, stroke=0, fill=1)

        c.setFillColor(cmyk_crimson)
        c.rect(40, h - 80, w - 80, 6, stroke=0, fill=1)

        c.setFillColor(cmyk_white)
        c.setFont("Helvetica-Bold", 34)
        c.drawCentredString(w / 2, h - 160, (project_name or "GRAPHIC NOVEL").upper()[:36])

        c.setFont("Helvetica-Bold", 14)
        c.setFillColor(cmyk_crimson)
        c.drawCentredString(w / 2, h - 190, "A GRAPHIC NOVEL ADAPTATION")

        c.setFont("Helvetica", 11)
        c.setFillColor(cmyk_slate)
        c.drawCentredString(w / 2, h - 230, f"Created by {writer}")
        c.drawCentredString(w / 2, 60, "MASTER GRAPHIC NOVEL PRINT EDITION  ·  CINEMATRIX STUDIO")

        c.showPage()

        # ── Graphic Novel Pages ──
        for page in pages:
            c.setFillColor(cmyk_white)
            c.rect(0, 0, w, h, stroke=0, fill=1)

            c.setFillColor(cmyk_slate)
            c.setFont("Helvetica-Bold", 8)
            c.drawRightString(w - 40, h - 30, f"PAGE {page['page_number']}")
            c.drawString(40, h - 30, (project_name or "GRAPHIC NOVEL").upper()[:48])

            panels = page.get("panels", [])
            panel_count = len(panels)

            margin = 40
            gutter = 12
            usable_w = w - (margin * 2)
            usable_h = h - 100

            if panel_count == 1:
                cols, rows = 1, 1
            elif panel_count == 2:
                cols, rows = 1, 2
            elif panel_count == 3:
                cols, rows = 1, 3
            elif panel_count <= 4:
                cols, rows = 2, 2
            elif panel_count <= 6:
                cols, rows = 2, 3
            else:
                cols, rows = 3, 3

            p_w = (usable_w - (gutter * (cols - 1))) / cols
            p_h = (usable_h - (gutter * (rows - 1))) / rows

            for p_idx, panel in enumerate(panels):
                row = p_idx // cols
                col = p_idx % cols

                px = margin + col * (p_w + gutter)
                py = h - 60 - ((row + 1) * p_h) - (row * gutter)

                # Panel Frame Border
                c.setStrokeColor(cmyk_ink)
                c.setLineWidth(2)
                c.setFillColor(cmyk_panel_bg)
                c.rect(px, py, p_w, p_h, stroke=1, fill=1)

                # Embed Panel Artwork when available
                img_reader = ExportService._fetch_image_reader(panel.get("image_path"))
                art_bottom = py + 38
                art_top = py + p_h - 20
                art_h = max(0.0, art_top - art_bottom)
                if img_reader and art_h > 30:
                    try:
                        c.drawImage(
                            img_reader,
                            px + 4,
                            art_bottom,
                            width=p_w - 8,
                            height=art_h,
                            preserveAspectRatio=True,
                            anchor="c",
                        )
                    except Exception as exc:
                        logger.warning("GRAPHIC NOVEL PDF: Panel %s drawImage failed: %s", panel.get("panel_index"), exc)
                        img_reader = None

                # Panel Header Caption Bar
                c.setFillColor(cmyk_white)
                c.rect(px + 2, py + p_h - 18, p_w - 4, 16, stroke=0, fill=1)
                c.setFillColor(cmyk_ink)
                c.setFont("Helvetica-Bold", 7.5)
                c.drawString(px + 6, py + p_h - 13, f"PANEL {panel['panel_index']}: {panel['heading'][:34]}")

                # Fallback description text when no image was drawn
                if not img_reader:
                    c.setFillColor(cmyk_slate)
                    c.setFont("Helvetica", 7.5)
                    desc = panel.get("description", "")
                    lines = simpleSplit(desc, "Helvetica", 7.5, p_w - 16)
                    curr_y = py + p_h - 32
                    for line in lines[:4]:
                        c.drawString(px + 8, curr_y, line)
                        curr_y -= 10

                # Speech Balloon Overlay (multi-line wrapped, supports up to 2 balloons — CRIT-04)
                balloons = [b for b in (panel.get("dialogue_balloons") or []) if str(b).strip()][:2]
                if balloons:
                    b_cursor_y = py + 8
                    for raw_b in reversed(balloons):
                        wrapped = simpleSplit(f'"{str(raw_b).strip()[:160]}"', "Helvetica-Bold", 6.8, p_w - 28)[:3]
                        box_h = max(20, len(wrapped) * 9 + 8)
                        c.setFillColor(cmyk_white)
                        c.setStrokeColor(cmyk_ink)
                        c.setLineWidth(1)
                        c.roundRect(px + 8, b_cursor_y, p_w - 16, box_h, 6, stroke=1, fill=1)

                        c.setFillColor(cmyk_ink)
                        c.setFont("Helvetica-Bold", 6.8)
                        ty = b_cursor_y + box_h - 11
                        for wline in wrapped:
                            c.drawString(px + 14, ty, wline)
                            ty -= 9
                        b_cursor_y += box_h + 4

            # CMYK 0.125" (9 pt) Print Trim / Crop Marks
            crop = 9
            c.setStrokeColor(cmyk_ink)
            c.setLineWidth(0.5)
            for cx, cy, dx, dy in [
                (margin, h - 40, -1, 1),
                (w - margin, h - 40, 1, 1),
                (margin, 36, -1, -1),
                (w - margin, 36, 1, -1),
            ]:
                c.line(cx + dx * 3, cy, cx + dx * (3 + crop), cy)
                c.line(cx, cy + dy * 3, cx, cy + dy * (3 + crop))

            c.showPage()

        c.save()
        buffer.seek(0)
        return buffer.getvalue()
