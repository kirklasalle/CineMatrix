# Beat Detection Evaluation Benchmark (`NOV-01`)

**Last updated:** 2026-12-19  
**Harness:** [backend/beat_eval.py](../backend/beat_eval.py)  
**Fixtures & labels:** [backend/tests/fixtures/beat_eval/labels.json](../backend/tests/fixtures/beat_eval/labels.json)  
**Regression test:** [backend/tests/test_beat_eval.py](../backend/tests/test_beat_eval.py)

---

## 1. Methodology & Leakage Controls

To validate `StoryDoctor`'s Blake Snyder 15-beat matcher without relying on the tagged sample script (`10_story_doctor_15_beats.fountain`), we constructed **8 new natural-prose Fountain benchmark screenplays** spanning 8 distinct genres and lengths (16–36 scenes), split 50/50 into **DEV** (used for tuning) and **TEST** (held out and run once after freezing).

### Leakage Controls
- **No beat tags or meta-words:** Every fixture was checked against `\b(beat|catalyst|midpoint|act|finale)\b|\[BEAT` with **0 hits**.
- **Frozen SHA-256 hashes:** Each file's SHA-256 digest is recorded in `labels.json` and asserted on every `pytest` run.
- **Order-index scoring:** Predictions are mapped to 1-based scene *list order* index rather than `scene_number`.
- **Separate interior metrics:** `opening_image` and `final_image` are anchored to scene 1 and scene N; primary metrics cover the **13 interior beats** (`int(13)`) with `all(15)` reported alongside.
- **DEV-only tuning:** The only algorithmic changes were (a) fixing word-boundary regex matching (`CRIT-10`) and (b) adding `estimate_text_intensity(text)` when no AI storyboard frame scores exist. The original weights `(0.50, 0.30, 0.20, window=0.14)` outperformed every grid alternative tested on DEV and were retained unchanged.

---

## 2. Benchmark Scripts & Split

| Key | File | Genre | Scenes | Split |
|---|---|---|---|---|
| A | `a_last_lighthouse.fountain` | Family drama | 20 | `dev` |
| B | `b_neon_parallax.fountain` | Cyberpunk heist | 24 | `dev` |
| C | `c_salt_and_iron.fountain` | Western revenge | 18 | `dev` |
| D | `d_quiet_hour.fountain` | Psychological horror | 28 | `dev` |
| E | `e_paper_cranes.fountain` | Romantic comedy | 22 | `test` |
| F | `f_orbital_decay.fountain` | Space survival thriller | 32 | `test` |
| G | `g_cartographers_daughter.fountain` | Fantasy adventure | 36 | `test` |
| H | `h_verdict.fountain` | Legal drama | 16 | `test` |
| S | `docs/examples/engines/10_story_doctor_15_beats.fountain` | Tagged sanity fixture | 15 | `sanity` |

Full 15-beat ground-truth scene indices are stored in `backend/tests/fixtures/beat_eval/labels.json`.

---

## 3. Results

### Before vs. After on DEV (4 scripts, 52 interior beats)

| Mode | Scope | Exact | ±1 Acc | MAE (scenes) | nMAE |
|---|---|---:|---:|---:|---:|
| Positional baseline | `int(13)` | 55.8% | 94.2% | 0.50 | 0.0230 |
| Old hybrid (substring, no text intensity) | `int(13)` | 71.2% | 96.2% | 0.33 | 0.0145 |
| Word-boundary hybrid (no text intensity) | `int(13)` | 65.4% | 96.2% | 0.38 | 0.0167 |
| **Tuned hybrid (word-boundary + text intensity)** | `int(13)` | **78.8%** | **100.0%** | **0.21** | **0.0093** |
| **Tuned hybrid (word-boundary + text intensity)** | `all(15)` | **81.7%** | **100.0%** | **0.18** | **0.0081** |

### Held-Out TEST Evaluation (4 scripts, 52 interior beats — run once)

| Mode | Scope | Exact | ±1 Acc | MAE (scenes) | nMAE |
|---|---|---:|---:|---:|---:|
| Positional baseline | `int(13)` | 53.8% | **98.1%** | 0.48 | 0.0223 |
| Positional baseline | `all(15)` | 60.0% | **98.3%** | 0.42 | 0.0193 |
| **Tuned hybrid (word-boundary + text intensity)** | `int(13)` | **75.0%** | 96.2% | **0.29** | **0.0151** |
| **Tuned hybrid (word-boundary + text intensity)** | `all(15)` | **78.3%** | 96.7% | **0.25** | **0.0131** |

### Tagged Sanity Fixture (`S`, 13 interior beats)

| Mode | Scope | Exact | ±1 Acc | MAE |
|---|---|---:|---:|---:|
| Positional baseline | `int(13)` | 38.5% | 92.3% | 0.69 |
| **Tuned hybrid** | `int(13)` | **100.0%** | **100.0%** | **0.00** |

### Takeaway
The tuned hybrid matcher generalizes cleanly from DEV (`78.8%` exact, `0.21` MAE) to held-out TEST (`75.0%` exact, `0.29` MAE — only a 3.8 pt gap), beating the positional baseline by **+21.2 percentage points exact** and cutting MAE by **~40%**. On TEST ±1 accuracy, positional was slightly ahead (51/52 vs. 50/52).

---

## 4. Known Limits
- Fixtures are concise (16–36 scenes) author-generated scripts with a single labeler and follow classical Blake Snyder pacing reasonably closely.
- Real 90–120 scene screenplays with non-linear structure, cold opens, or multiple POV subplots will be substantially harder; testing against public-domain feature screenplays and LLM-assisted semantic classification is tracked in `docs/RESEARCH_AND_DEVELOPMENT.md`.
