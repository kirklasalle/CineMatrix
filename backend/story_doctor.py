"""
CineMatrix Studio — Story Doctor & Beat Sheet Analyzer (Phase 5 · Oscar Dramaturgy).
Evaluates screenplay structure across Act I, Act IIA, Act IIB, and Act III using
Blake Snyder's 15-beat methodology, intensity/dramaturgic signal matching,
dynamic pacing diagnostics, and data-driven executive studio coverage.
"""
import logging
import math
import re
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

BLAKE_SNYDER_BEATS = [
    {
        "id": "opening_image",
        "name": "Opening Image",
        "act": "Act I",
        "act_key": "act_1",
        "target_pct": 1.0,
        "ideal_intensity": 4.5,
        "keywords": ["dawn", "morning", "alone", "city", "silence", "opens", "begins", "ordinary"],
        "description": "Visual snapshot of the protagonist's world before the journey begins.",
    },
    {
        "id": "theme_stated",
        "name": "Theme Stated",
        "act": "Act I",
        "act_key": "act_1",
        "target_pct": 5.0,
        "ideal_intensity": 5.0,
        "keywords": ["truth", "remember", "never", "always", "choice", "price", "lesson", "heart"],
        "description": "A hint or question posed about what the protagonist must learn.",
    },
    {
        "id": "set_up",
        "name": "Set-up",
        "act": "Act I",
        "act_key": "act_1",
        "target_pct": 10.0,
        "ideal_intensity": 4.8,
        "keywords": ["home", "office", "routine", "family", "partner", "desk", "street"],
        "description": "Introduction to the status quo, flaws, and supporting cast.",
    },
    {
        "id": "catalyst",
        "name": "Catalyst (Inciting Incident)",
        "act": "Act I",
        "act_key": "act_1",
        "target_pct": 12.0,
        "ideal_intensity": 7.8,
        "keywords": ["suddenly", "alarm", "dead", "murder", "call", "letter", "discover", "attack", "crash", "news"],
        "description": "The life-changing moment that disrupts the protagonist's world.",
    },
    {
        "id": "debate",
        "name": "Debate",
        "act": "Act I",
        "act_key": "act_1",
        "target_pct": 20.0,
        "ideal_intensity": 6.0,
        "keywords": ["can't", "cannot", "refuse", "doubt", "afraid", "risk", "wait", "why"],
        "description": "The hesitation, resistance, and doubt before committing to the journey.",
    },
    {
        "id": "break_into_two",
        "name": "Break into Two",
        "act": "Act I -> II",
        "act_key": "act_1",
        "target_pct": 25.0,
        "ideal_intensity": 7.5,
        "keywords": ["leave", "board", "cross", "door", "train", "flight", "decides", "packs", "enters"],
        "description": "The definitive choice to enter the upside-down 'New World' of Act II.",
    },
    {
        "id": "b_story",
        "name": "B Story",
        "act": "Act IIA",
        "act_key": "act_2a",
        "target_pct": 30.0,
        "ideal_intensity": 5.5,
        "keywords": ["meet", "mentor", "ally", "love", "trust", "secret", "eyes", "hand"],
        "description": "The love interest, mentor, or relationship that embodies the theme.",
    },
    {
        "id": "fun_and_games",
        "name": "Fun and Games",
        "act": "Act IIA",
        "act_key": "act_2a",
        "target_pct": 40.0,
        "ideal_intensity": 7.2,
        "keywords": ["chase", "plan", "test", "mission", "clue", "stage", "fight", "escape", "discover"],
        "description": "The core promise of the premise — trailer moments and signature scenes.",
    },
    {
        "id": "midpoint",
        "name": "Midpoint",
        "act": "Act IIA -> IIB",
        "act_key": "act_2a",
        "target_pct": 50.0,
        "ideal_intensity": 8.5,
        "keywords": ["reveal", "betray", "trap", "kiss", "truth", "clock", "exposed", "twist", "stakes"],
        "description": "False victory or false defeat; stakes raise from public to personal.",
    },
    {
        "id": "bad_guys_close_in",
        "name": "Bad Guys Close In",
        "act": "Act IIB",
        "act_key": "act_2b",
        "target_pct": 65.0,
        "ideal_intensity": 8.0,
        "keywords": ["surrounded", "ambush", "cornered", "hunted", "argument", "fracture", "threat", "closing"],
        "description": "Internal and external pressure mounts as internal flaws resurface.",
    },
    {
        "id": "all_hope_is_lost",
        "name": "All Hope is Lost",
        "act": "Act IIB",
        "act_key": "act_2b",
        "target_pct": 75.0,
        "ideal_intensity": 8.8,
        "keywords": ["dead", "lost", "gone", "fallen", "failed", "defeat", "blood", "ruins", "empty"],
        "description": "The lowest point; the 'whiff of death' where the old self dies.",
    },
    {
        "id": "dark_night_of_soul",
        "name": "Dark Night of the Soul",
        "act": "Act IIB -> III",
        "act_key": "act_2b",
        "target_pct": 78.0,
        "ideal_intensity": 5.2,
        "keywords": ["alone", "rain", "tears", "silence", "grief", "regret", "night", "dark", "broken"],
        "description": "The moment of despair before an epiphany provides the true answer.",
    },
    {
        "id": "break_into_three",
        "name": "Break into Three",
        "act": "Act III",
        "act_key": "act_3",
        "target_pct": 80.0,
        "ideal_intensity": 7.6,
        "keywords": ["realize", "answer", "together", "plan", "rise", "ready", "return", "idea"],
        "description": "The breakthrough insight that spurs the protagonist into action.",
    },
    {
        "id": "finale",
        "name": "Finale (Climax)",
        "act": "Act III",
        "act_key": "act_3",
        "target_pct": 92.0,
        "ideal_intensity": 9.5,
        "keywords": ["final", "showdown", "confront", "fire", "explosion", "standoff", "battle", "sacrifice", "truth"],
        "description": "The climactic confrontation testing the transformed protagonist.",
    },
    {
        "id": "final_image",
        "name": "Final Image",
        "act": "Act III",
        "act_key": "act_3",
        "target_pct": 100.0,
        "ideal_intensity": 5.5,
        "keywords": ["sunrise", "horizon", "fade", "smiles", "peace", "walks", "new", "end", "quiet"],
        "description": "The mirror image to the Opening Image, proving profound change.",
    },
]


ACTION_LEXICON = frozenset({
    "burst", "crash", "slam", "slams", "explosion", "explode", "fire", "gun", "gunfire", "shot",
    "rifle", "pistol", "blood", "bleeding", "scream", "screams", "screaming", "shatter", "shatters",
    "alarm", "alarms", "siren", "sirens", "ambush", "attack", "chase", "sprint", "sprints", "fight",
    "confront", "confronts", "showdown", "battle", "trap", "trapped", "surrounded", "dead", "murder",
    "collapse", "collapses", "lost", "defeat", "defeated", "ruins", "broken", "panic",
    "roar", "roaring", "thunder", "lightning", "storm", "shockwave", "blast", "rips", "tears",
    "wounded", "unconscious", "flatline", "shackles", "swarms", "swarm", "freezes", "horror",
})

QUIET_LEXICON = frozenset({
    "alone", "quiet", "quietly", "silence", "silent", "silently", "soft", "softly", "calm", "calmly",
    "gently", "gentle", "morning", "sunrise", "sunset", "dawn", "tea", "coffee", "sits", "sit",
    "weeps", "sigh", "pauses", "sleep", "sleeping", "warm", "warmly", "smiles", "smiling",
    "drifts", "peaceful", "fade", "fades", "empty", "still", "dust", "motes", "whispers", "whisper",
})


def estimate_text_intensity(text: str) -> float:
    """
    Heuristic dramatic intensity estimate (1.0–10.0) directly from scene prose
    for beat-placement fallback when no AI storyboard frame score exists yet.
    """
    low = (text or "").lower()
    words = re.findall(r"[a-z']+", low)
    if not words:
        return 5.0
    score = 5.0
    action_hits = sum(1 for w in words if w in ACTION_LEXICON)
    quiet_hits = sum(1 for w in words if w in QUIET_LEXICON)
    bangs = low.count("!")
    score += min(3.8, action_hits * 0.65)
    score += min(2.2, bangs * 0.55)
    score -= min(2.8, quiet_hits * 0.40)
    sents = [s.strip() for s in re.split(r"[.!?]+", text or "") if s.strip()]
    if len(sents) >= 4 and (len(words) / len(sents)) < 9.0:
        score += 0.5
    return round(max(1.0, min(10.0, score)), 2)


def _count_keyword_hits(keywords: List[str], text_lower: str) -> int:
    """Count dramaturgic keyword matches using strict word boundaries (CRIT-10)."""
    return sum(1 for kw in keywords if re.search(rf"\b{re.escape(kw.lower())}\b", text_lower))


def _act_for_progress(progress_pct: float) -> str:
    if progress_pct <= 25.0:
        return "act_1"
    if progress_pct <= 50.0:
        return "act_2a"
    if progress_pct <= 75.0:
        return "act_2b"
    return "act_3"


class StoryDoctor:
    """Narrative structure, beat sheet, and pacing analysis engine."""

    @staticmethod
    def analyze_beat_sheet(
        scenes: List[Dict[str, Any]],
        frames: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        """
        Maps screenplay scenes to Blake Snyder's 15-beat structure using a
        hybrid positional + intensity + dramaturgic keyword matcher, and
        computes genuine structural pacing diagnostics across all 4 act blocks.
        """
        total_scenes = len(scenes)
        if total_scenes == 0:
            return {
                "total_scenes": 0,
                "beats": [],
                "act_distribution": {"act_1": 0, "act_2a": 0, "act_2b": 0, "act_3": 0},
                "pacing_grade": "N/A",
                "pacing_warnings": ["No scenes parsed yet. Upload or select a script to analyze."],
                "summary": "No scenes provided for analysis.",
            }

        frame_intensity_map: Dict[int, Dict[str, Any]] = {}
        has_scored_frames = False
        if frames:
            for f in frames:
                s_num = f.get("scene_number", 1)
                raw_score = f.get("intensity_score")
                if raw_score is not None:
                    has_scored_frames = True
                frame_intensity_map[s_num] = {
                    "score": float(raw_score if raw_score is not None else 5.0),
                    "type": f.get("intensity_type") or "Scene",
                    "moment": f.get("moment_summary") or "",
                    "image": f.get("image_path") or "",
                }

        annotated_beats: List[Dict[str, Any]] = []
        used_indices: set = set()
        window_radius = max(1, int(math.ceil(total_scenes * 0.14)))

        for beat in BLAKE_SNYDER_BEATS:
            ideal_idx = max(
                0,
                min(total_scenes - 1, int(round((beat["target_pct"] / 100.0) * (total_scenes - 1)))),
            )

            # Anchor Opening Image to scene 0 and Final Image to last scene
            if beat["id"] == "opening_image":
                best_idx = 0
                best_conf = "high"
            elif beat["id"] == "final_image":
                best_idx = total_scenes - 1
                best_conf = "high"
            else:
                low = max(0, ideal_idx - window_radius)
                high = min(total_scenes - 1, ideal_idx + window_radius)
                best_idx = ideal_idx
                best_score = -1e9
                best_kw_hits = 0

                for cand_idx in range(low, high + 1):
                    cand = scenes[cand_idx]
                    c_num = cand.get("scene_number", cand_idx + 1)
                    c_info = frame_intensity_map.get(c_num, {})
                    raw_text = f"{cand.get('heading', '')} {cand.get('content', '')}"
                    c_int = (
                        float(c_info["score"])
                        if "score" in c_info
                        else estimate_text_intensity(raw_text)
                    )
                    c_text = raw_text.lower()

                    # 1. Proximity score (0..1)
                    dist_norm = abs(cand_idx - ideal_idx) / max(1.0, float(window_radius))
                    prox_score = 1.0 - 0.55 * dist_norm

                    # 2. Intensity alignment (0..1)
                    int_diff = abs(c_int - beat["ideal_intensity"])
                    int_score = max(0.0, 1.0 - (int_diff / 6.0))

                    # 3. Dramaturgic keyword signal (word-boundary matched, CRIT-10)
                    kw_hits = _count_keyword_hits(beat["keywords"], c_text)
                    kw_score = min(1.0, kw_hits * 0.35)

                    # 4. Slight penalty for reusing an already-claimed scene when alternatives exist
                    reuse_pen = 0.25 if (cand_idx in used_indices and total_scenes >= 10) else 0.0

                    total_score = (prox_score * 0.50) + (int_score * 0.30) + (kw_score * 0.20) - reuse_pen
                    if total_score > best_score:
                        best_score = total_score
                        best_idx = cand_idx
                        best_kw_hits = kw_hits

                if best_kw_hits >= 1 or abs(best_idx - ideal_idx) <= 1:
                    best_conf = "high" if best_score >= 0.65 else "medium"
                else:
                    best_conf = "low"

            used_indices.add(best_idx)
            matched_scene = scenes[best_idx]
            scene_num = matched_scene.get("scene_number", best_idx + 1)
            frame_info = frame_intensity_map.get(scene_num, {})
            actual_pct = round((best_idx / max(1, total_scenes - 1)) * 100.0, 1)

            annotated_beats.append({
                "id": beat["id"],
                "name": beat["name"],
                "act": beat["act"],
                "act_key": beat["act_key"],
                "target_pct": beat["target_pct"],
                "actual_pct": actual_pct,
                "confidence": best_conf,
                "description": beat["description"],
                "matched_scene_number": scene_num,
                "scene_heading": matched_scene.get("heading", f"SCENE {scene_num}"),
                "scene_excerpt": (matched_scene.get("content") or "")[:240],
                "intensity_score": frame_info.get("score", 5.0),
                "intensity_type": frame_info.get("type", "Scene"),
                "moment_summary": frame_info.get("moment", ""),
                "image_path": frame_info.get("image", ""),
            })

        # Calculate Act Distribution
        act_1_count = sum(1 for i in range(total_scenes) if (i / total_scenes) < 0.25)
        act_2a_count = sum(1 for i in range(total_scenes) if 0.25 <= (i / total_scenes) < 0.50)
        act_2b_count = sum(1 for i in range(total_scenes) if 0.50 <= (i / total_scenes) < 0.75)
        act_3_count = sum(1 for i in range(total_scenes) if (i / total_scenes) >= 0.75)

        # Compute real structural pacing diagnostics & grade
        scores = [
            float(frame_intensity_map.get(s.get("scene_number", idx + 1), {}).get("score", 5.0))
            for idx, s in enumerate(scenes)
        ]
        mean_score = sum(scores) / len(scores)
        variance = sum((x - mean_score) ** 2 for x in scores) / len(scores)
        std_dev = math.sqrt(variance)

        act1_scores = scores[: max(1, act_1_count)]
        act3_scores = scores[max(0, total_scenes - max(1, act_3_count)) :]
        max_act1 = max(act1_scores) if act1_scores else 5.0
        max_act3 = max(act3_scores) if act3_scores else 5.0

        pacing_warnings: List[str] = []
        pacing_score: Optional[int]

        if not has_scored_frames:
            # CRIT-07: Never award a pacing grade without analyzed storyboard frame scores.
            pacing_grade = "Not yet graded"
            pacing_score = None
            pacing_warnings.append("Analyze the script to grade pacing.")
        else:
            grade_points = 100

            if total_scenes < 6:
                pacing_warnings.append(
                    f"Short structural canvas ({total_scenes} scenes): multiple Blake Snyder beats share scenes."
                )
                grade_points -= 14
            elif total_scenes < 10:
                grade_points -= 6

            if std_dev < 0.65:
                pacing_warnings.append(
                    f"Flat tension arc (σ={std_dev:.2f}): vary quiet character beats against high-stakes escalations."
                )
                grade_points -= 15

            if max_act3 < max_act1:
                pacing_warnings.append(
                    f"Act III climax intensity ({max_act3:.1f}) trails Act I peak ({max_act1:.1f}); escalate third-act stakes."
                )
                grade_points -= 12

            if max_act3 < 7.0:
                pacing_warnings.append(
                    f"Climax intensity ({max_act3:.1f}/10) is restrained; sharpen the Finale confrontation."
                )
                grade_points -= 8

            if act_1_count == 0 or act_3_count == 0:
                pacing_warnings.append("Missing dedicated Act I or Act III scene allocation.")
                grade_points -= 15

            if grade_points >= 90:
                pacing_grade = "A (Oscar Grade)"
            elif grade_points >= 82:
                pacing_grade = "A- (Festival Ready)"
            elif grade_points >= 74:
                pacing_grade = "B+ (Solid Draft)"
            elif grade_points >= 64:
                pacing_grade = "B (Needs Act Polish)"
            else:
                pacing_grade = "C+ (Structural Rewrite)"
            pacing_score = max(0, min(100, grade_points))

        return {
            "total_scenes": total_scenes,
            "beats": annotated_beats,
            "act_distribution": {
                "act_1": act_1_count,
                "act_2a": act_2a_count,
                "act_2b": act_2b_count,
                "act_3": act_3_count,
            },
            "pacing_grade": pacing_grade,
            "pacing_score": pacing_score,
            "intensity_std_dev": round(std_dev, 2),
            "pacing_warnings": pacing_warnings,
            "summary": (
                f"Mapped {total_scenes} scenes across 15 beats "
                f"(Act I: {act_1_count}, Act IIA: {act_2a_count}, Act IIB: {act_2b_count}, Act III: {act_3_count})."
            ),
        }

    @staticmethod
    def calculate_narrative_arc(
        scenes: List[Dict[str, Any]],
        frames: Optional[List[Dict[str, Any]]] = None,
    ) -> List[Dict[str, Any]]:
        """Calculates time-series tension and pacing curve across scenes."""
        total_scenes = len(scenes)
        if total_scenes == 0:
            return []

        frame_score_map: Dict[int, float] = {}
        if frames:
            for f in frames:
                frame_score_map[f.get("scene_number", 1)] = float(f.get("intensity_score") or 5.0)

        curve = []
        for idx, s in enumerate(scenes):
            scene_num = s.get("scene_number", idx + 1)
            raw_score = frame_score_map.get(scene_num, 5.0)
            progress_pct = round((idx / max(1, total_scenes - 1)) * 100.0, 1)

            if progress_pct <= 25:
                phase = "Act I: Setup & Catalyst"
            elif progress_pct <= 50:
                phase = "Act IIA: Rising Action"
            elif progress_pct <= 75:
                phase = "Act IIB: Complications & Crisis"
            else:
                phase = "Act III: Climax & Resolution"

            curve.append({
                "scene_number": scene_num,
                "heading": s.get("heading", f"SCENE {scene_num}"),
                "progress_pct": progress_pct,
                "act_key": _act_for_progress(progress_pct),
                "tension_score": raw_score,
                "phase": phase,
            })

        return curve

    @staticmethod
    def generate_coverage_summary(
        project_name: str,
        scenes: List[Dict[str, Any]],
        frames: Optional[List[Dict[str, Any]]] = None,
        characters: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        """
        Generates data-driven executive script coverage grounded in actual
        scene pacing, intensity dynamics, cast architecture, and Act I–III balance.
        """
        beat_analysis = StoryDoctor.analyze_beat_sheet(scenes, frames)
        arc = StoryDoctor.calculate_narrative_arc(scenes, frames)
        char_list = characters or []
        lead_chars = [c.get("name") for c in char_list if c.get("is_lead") and c.get("name")]
        all_chars = [c.get("name") for c in char_list if c.get("name")]

        scores = [float(f.get("intensity_score") or 5.0) for f in (frames or []) if f.get("intensity_score") is not None]
        avg_intensity = round(sum(scores) / len(scores), 1) if scores else 5.0
        peak_point = max(arc, key=lambda p: p["tension_score"]) if arc else None
        quiet_point = min(arc, key=lambda p: p["tension_score"]) if arc else None

        # Estimate page count from actual word volume (industry rule: ~180 words/page) with scene floor
        total_words = sum(len(re.findall(r"\w+", s.get("content") or "")) for s in scenes)
        est_pages = max(1, int(round(total_words / 180.0))) if total_words >= 90 else max(1, int(len(scenes) * 1.5))

        strengths: List[str] = []
        recommendations: List[str] = []

        if len(scenes) >= 12:
            strengths.append(
                f"Full-spectrum structural canvas ({len(scenes)} scenes, ~{est_pages} est. pages) supporting distinct Act I–III turns."
            )
        elif len(scenes) >= 6:
            strengths.append(
                f"Focused narrative economy ({len(scenes)} scenes, ~{est_pages} est. pages) well-suited for tight short/pilot pacing."
            )

        if peak_point and peak_point["tension_score"] >= 7.5:
            strengths.append(
                f"Strong dramatic peak in Scene {peak_point['scene_number']} ({peak_point['heading'][:42]}) at {peak_point['tension_score']:.1f}/10 intensity."
            )

        if quiet_point and peak_point and (peak_point["tension_score"] - quiet_point["tension_score"]) >= 2.0:
            strengths.append(
                f"Dynamic tonal range ({quiet_point['tension_score']:.1f} → {peak_point['tension_score']:.1f}) creates breathing room between set-pieces."
            )

        if lead_chars:
            strengths.append(
                f"Anchored by {len(lead_chars)} lead character(s) ({', '.join(lead_chars[:3])}) within a {len(all_chars)}-person ensemble."
            )
        elif all_chars:
            strengths.append(f"Ensemble of {len(all_chars)} identified speaking roles ready for Table Read casting.")

        if not strengths:
            strengths.append("Screenplay ingested cleanly and ready for visual shot breakdown and dramaturgy.")

        # Recommendations directly derived from measured gaps
        for warn in beat_analysis.get("pacing_warnings", []):
            recommendations.append(warn)

        if len(all_chars) == 0:
            recommendations.append("Run Storyboard Analysis to extract cast profiles and vocal casting assignments.")
        elif len(lead_chars) == 0:
            recommendations.append("Clarify protagonist focus—no single character currently dominates lead scene share.")

        if not frames:
            recommendations.append("Generate Storyboard Analysis so intensity scores and cinematography specs inform Act pacing.")
        elif peak_point and peak_point["progress_pct"] < 65.0:
            recommendations.append(
                f"Highest intensity occurs early at {peak_point['progress_pct']}% (Scene {peak_point['scene_number']}); build a higher Act III Finale crescendo."
            )

        if not recommendations:
            recommendations.append(
                "Act I–III structural balance is strong—proceed to Cast Look-Book, Table Read auditioning, and Scored Master Reel."
            )

        return {
            "title": project_name,
            "scene_count": len(scenes),
            "estimated_page_count": est_pages,
            "lead_characters": lead_chars or all_chars[:2],
            "cast_size": len(all_chars),
            "average_intensity": avg_intensity,
            "pacing_grade": beat_analysis["pacing_grade"],
            "pacing_score": beat_analysis.get("pacing_score"),
            "act_distribution": beat_analysis["act_distribution"],
            "diagnostics": beat_analysis.get("pacing_warnings", []),
            "strengths": strengths,
            "recommendations": recommendations,
        }
