"""
Tests for the hand-labeled Blake Snyder beat evaluation set (NOV-01),
word-boundary keyword matching (CRIT-10), text-intensity fallback, and
CRIT-07 (no pacing grade without scored frames).
"""
import beat_eval
from story_doctor import StoryDoctor, _count_keyword_hits, estimate_text_intensity


def test_beat_eval_fixtures_integrity_and_scene_counts():
    scripts = beat_eval.load_eval_set("all")
    assert len(scripts) == 9
    for script in scripts:
        info = beat_eval.verify_fixture_integrity(script)
        assert info["sha_ok"], f"Fixture {info['key']} sha256 mismatch (frozen eval set modified!)"
        assert info["scene_count"] == info["expected_scenes"], (
            f"Fixture {info['key']} parsed {info['scene_count']} scenes, expected {info['expected_scenes']}"
        )


def test_beat_eval_dev_hybrid_beats_or_ties_positional():
    pos = beat_eval.evaluate("dev", "positional")["interior"]
    hyb = beat_eval.evaluate("dev", "hybrid")["interior"]
    assert hyb["within1_acc"] >= pos["within1_acc"]
    assert hyb["exact_acc"] > pos["exact_acc"]


def test_beat_eval_test_regression_lock():
    # Locked from the single held-out TEST run on 2026-12-19:
    # hybrid int(13): within1_acc=0.9615, exact_acc=0.7500, mae=0.2885
    hyb = beat_eval.evaluate("test", "hybrid")["interior"]
    assert hyb["within1_acc"] >= 0.9415
    assert hyb["exact_acc"] >= 0.7300


def test_crit10_keyword_hits_use_word_boundaries():
    assert _count_keyword_hits(["end"], "my best friend stays") == 0
    assert _count_keyword_hits(["dead"], "the deadline is tomorrow") == 0
    assert _count_keyword_hits(["end"], "this is the end of the road") == 1
    assert _count_keyword_hits(["dead"], "the engine is dead") == 1


def test_estimate_text_intensity_distinguishes_action_and_quiet():
    quiet = "She sits alone in quiet morning silence sipping warm tea."
    action = "Alarms scream! Gunfire shatters the glass as explosions roar and blood hits the floor!"
    q_score = estimate_text_intensity(quiet)
    a_score = estimate_text_intensity(action)
    assert 1.0 <= q_score < 5.0
    assert 7.0 < a_score <= 10.0
    assert a_score > q_score + 3.0


def test_crit07_unscored_script_is_not_yet_graded():
    scenes = [
        {"scene_number": i, "heading": f"INT. ROOM {i} - DAY", "content": "Quiet conversation."}
        for i in range(1, 13)
    ]
    beats = StoryDoctor.analyze_beat_sheet(scenes, frames=None)
    assert beats["pacing_grade"] == "Not yet graded"
    assert beats["pacing_score"] is None
    assert any("Analyze the script" in w for w in beats["pacing_warnings"])

    cov = StoryDoctor.generate_coverage_summary("Unanalyzed", scenes, frames=None, characters=[])
    assert cov["pacing_grade"] == "Not yet graded"
    assert cov["pacing_score"] is None
