"""
CineMatrix Studio — Hand-Labeled Beat Detection Evaluation Harness (NOV-01).

Measures StoryDoctor's Blake Snyder 15-beat matcher against frozen Fountain
benchmark scripts (`backend/tests/fixtures/beat_eval/labels.json`) and compares
against a pure positional baseline.

Usage:
    python backend/beat_eval.py --split dev --mode both
    python backend/beat_eval.py --split test --mode both
    python backend/beat_eval.py --split all --mode both --json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

REPO_ROOT = Path(__file__).resolve().parent.parent
LABELS_PATH = REPO_ROOT / "backend" / "tests" / "fixtures" / "beat_eval" / "labels.json"

if str(REPO_ROOT / "backend") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "backend"))

from script_parser import ScriptParser  # type: ignore
from story_doctor import BLAKE_SNYDER_BEATS, StoryDoctor  # type: ignore

INTERIOR_BEATS = [
    b["id"] for b in BLAKE_SNYDER_BEATS if b["id"] not in ("opening_image", "final_image")
]
ALL_BEATS = [b["id"] for b in BLAKE_SNYDER_BEATS]


def load_eval_set(split: str = "all") -> List[Dict[str, Any]]:
    data = json.loads(LABELS_PATH.read_text(encoding="utf-8"))
    scripts = data["scripts"]
    if split == "all":
        return scripts
    if split == "dev":
        return [s for s in scripts if s["split"] == "dev"]
    if split == "test":
        return [s for s in scripts if s["split"] == "test"]
    if split == "sanity":
        return [s for s in scripts if s["split"] == "sanity"]
    raise ValueError(f"Unknown split: {split!r}")


def verify_fixture_integrity(script: Dict[str, Any]) -> Dict[str, Any]:
    path = REPO_ROOT / script["path"]
    raw = path.read_bytes()
    actual_sha = hashlib.sha256(raw).hexdigest()
    scenes = ScriptParser.parse(raw.decode("utf-8"), format_hint="fountain")
    return {
        "key": script["key"],
        "sha_ok": actual_sha == script["sha256"],
        "actual_sha": actual_sha,
        "expected_sha": script["sha256"],
        "scene_count": len(scenes),
        "expected_scenes": script["n_scenes"],
    }


def _positional_predictions(n_scenes: int) -> Dict[str, int]:
    preds: Dict[str, int] = {}
    for beat in BLAKE_SNYDER_BEATS:
        idx = max(0, min(n_scenes - 1, int(round((beat["target_pct"] / 100.0) * (n_scenes - 1)))))
        preds[beat["id"]] = idx + 1  # 1-based scene order index
    return preds


def _hybrid_predictions(scenes: List[Dict[str, Any]]) -> Dict[str, int]:
    # Build scene_number -> 1-based list order index lookup
    # Note: analyze_beat_sheet returns matched_scene_number; map back to list order
    # by matching object order (unique synthetic scene_numbers guarantee exactness).
    indexed_scenes = []
    for pos, s in enumerate(scenes, start=1):
        copy = dict(s)
        copy["scene_number"] = pos
        indexed_scenes.append(copy)

    res = StoryDoctor.analyze_beat_sheet(indexed_scenes, frames=None)
    preds: Dict[str, int] = {}
    for b in res["beats"]:
        preds[b["id"]] = int(b["matched_scene_number"])
    return preds


def _compute_metrics(rows: List[Dict[str, Any]], beat_ids: List[str]) -> Dict[str, float]:
    total = 0
    exact = 0
    within_1 = 0
    abs_err_sum = 0.0
    norm_err_sum = 0.0

    for row in rows:
        n = row["n_scenes"]
        labels = row["labels"]
        preds = row["preds"]
        for bid in beat_ids:
            err = abs(preds[bid] - labels[bid])
            total += 1
            if err == 0:
                exact += 1
            if err <= 1:
                within_1 += 1
            abs_err_sum += err
            norm_err_sum += err / float(max(1, n))

    return {
        "n_beats": total,
        "exact_acc": round(exact / max(1, total), 4),
        "within1_acc": round(within_1 / max(1, total), 4),
        "mae": round(abs_err_sum / max(1, total), 4),
        "norm_mae": round(norm_err_sum / max(1, total), 4),
    }


def evaluate(split: str = "dev", mode: str = "hybrid") -> Dict[str, Any]:
    scripts = load_eval_set(split)
    rows: List[Dict[str, Any]] = []
    per_script: List[Dict[str, Any]] = []

    for script in scripts:
        raw = (REPO_ROOT / script["path"]).read_text(encoding="utf-8")
        scenes = ScriptParser.parse(raw, format_hint="fountain")
        preds = _positional_predictions(len(scenes)) if mode == "positional" else _hybrid_predictions(scenes)
        row = {
            "key": script["key"],
            "split": script["split"],
            "n_scenes": len(scenes),
            "labels": script["labels"],
            "preds": preds,
        }
        rows.append(row)
        per_script.append({
            "key": script["key"],
            "n_scenes": len(scenes),
            "interior": _compute_metrics([row], INTERIOR_BEATS),
            "all15": _compute_metrics([row], ALL_BEATS),
        })

    return {
        "split": split,
        "mode": mode,
        "interior": _compute_metrics(rows, INTERIOR_BEATS),
        "all15": _compute_metrics(rows, ALL_BEATS),
        "per_script": per_script,
    }


def _print_report(results: List[Dict[str, Any]]) -> None:
    print(f"{'Split':<8} {'Mode':<11} {'Scope':<9} {'N':>4} {'Exact':>8} {'±1 Acc':>8} {'MAE':>7} {'nMAE':>7}")
    print("-" * 70)
    for r in results:
        for scope_key, label in (("interior", "int(13)"), ("all15", "all(15)")):
            m = r[scope_key]
            print(
                f"{r['split']:<8} {r['mode']:<11} {label:<9} {m['n_beats']:4d} "
                f"{m['exact_acc']*100:7.1f}% {m['within1_acc']*100:7.1f}% {m['mae']:7.2f} {m['norm_mae']:7.4f}"
            )


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Evaluate StoryDoctor beat detection accuracy.")
    parser.add_argument("--split", choices=["dev", "test", "sanity", "all"], default="dev")
    parser.add_argument("--mode", choices=["hybrid", "positional", "both"], default="both")
    parser.add_argument("--json", action="store_true", help="Emit JSON output")
    args = parser.parse_args(argv)

    modes = ["positional", "hybrid"] if args.mode == "both" else [args.mode]
    results = [evaluate(args.split, m) for m in modes]

    if args.json:
        print(json.dumps(results, indent=2))
    else:
        _print_report(results)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
