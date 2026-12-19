# CineMatrix Studio — Master Technical Roadmap & Horizons

**Author:** Kirk LaSalle  
**Governance:** PRISM Sacred Covenant & Permanent Active Directives (The 10 Laws)  
**Quality Benchmark:** Level 3 / Level 4 — Oscar & Studio Prestige Standard  
**Current version:** 3.4.0 (Hardened Beta) · **Last reviewed:** 2026-12-19

> Current project state is tracked in [STATUS.md](./STATUS.md). Shipped history is in [CHANGELOG.md](./CHANGELOG.md). Latest remediation evidence is in [AUDIT_2026-12-19.md](./AUDIT_2026-12-19.md) (superseding earlier audits).

---

## Executive Summary

CineMatrix Studio is an enterprise-grade, multimodal AI creative suite for screenwriters, directors, cinematographers, showrunners, and graphic novelists. It turns raw written narrative into production-ready visual storyboards, animatic reels, beat sheet coverage analysis, character look-books, table-read audio performances, and graphic novel editions.

Phases 1–10 delivered the feature surface. **Phases 11–14 exist to make that surface production-grade**, and take priority over the exploratory horizons in Phases 15–19. The October 2026 audit established that feature breadth had outrun operational rigour: the product shipped a complete creative toolchain that could not be installed from a clean checkout. The roadmap below corrects that ordering.

---

## 🏆 Completed Milestones (Phases 1 through 10)

```
[Phase 1: Multi-Provider] ──► [Phase 2: Export Suite] ──► [Phase 3: Casting & Archetypes]
            │                                                      │
[Phase 4: Motion Animatics] ◄─ [Phase 5: Story Doctor] ◄── [Phase 6: Universal Formats]
            │                                                      │
[Phase 7: Table Read Studio] ─► [Phase 8: Concept Art] ──► [Phase 9: Graphic Novel Studio]
            │
[Phase 10: 27-Script World-Class Examples Suite & Master Catalog]  (COMPLETED)
```

### ✅ Phase 1: Stability & Multi-Provider AI Architecture
- Canonical `BaseProvider` interface and unified `ImageGenerationError` telemetry.
- Multi-provider integrations: **OpenAI** (GPT-4o, DALL-E 3), **Anthropic** (Claude 3.5 Sonnet), **Google AI** (Gemini 2.5 Flash, Imagen 3, Nano Banana), **Groq** (Llama 3.1 70B), **OpenRouter** (400+ models), and **Local Ollama / Stable Diffusion**.
- Resilient zero-downtime SQLite schema migrations and encrypted API key management.

### ✅ Phase 2: Master Presentation Export Suite & Projects Hub
- Oscar-grade **16:9 Landscape PDF Presentation Deck** generated via ReportLab.
- Formatted **Shot-List CSV** for Directors of Photography (DPs) and Assistant Directors (ADs).
- **ZIP Frame Archive** with complete visual metadata.
- Interactive Projects Hub with telemetry counters and search.

### ✅ Phase 3: Casting, Voice Audition Player & Character Consistency
- 14,000+ combination character taxonomy (14 narrative roles × 12 Jungian archetypes × 6 production tiers × 14 genre types).
- Interactive voice audition player powered by 6 voice archetypes (`alloy`, `echo`, `fable`, `onyx`, `nova`, `shimmer`).
- Visual prompt injection ensuring consistent facial, wardrobe, and lighting traits across all generated frames.

### ✅ Phase 4: Multimodal Animatics & Motion Video Engine
- Local OpenCV Ken Burns camera interpolation engine.
- 6 camera motion presets: **Dolly In**, **Dolly Out**, **Pan Left**, **Pan Right**, **Handheld Shaky-Cam**, and **Slow-Mo Drift**.
- Master **Animatic Reel Compiler (`.mp4`)** with director title slates and audio scoring.

### ✅ Phase 5: AI Story Doctor & Beat Sheet Structural Analyzer
- Blake Snyder 15-beat structural screenplay classifier.
- Time-series narrative tension, dramatic volatility, and pacing arc graphing.
- Interactive AI Story Doctor consultation studio for scene punch-ups.
- Studio executive script coverage report generator.

### ✅ Phase 6: Universal Ingestion Parsers & Comic Archives
- Multi-format ingestion: **Fountain**, **Final Draft 12 (`.fdx`)**, **MS Word (`.docx`)**, **Screenplay (`.pdf`)**, **Audio/Visual Two-Column (`.txt`)**, **Broadway Stage Play (`.txt`)**, **Comic Archives (`.cbz`/`.cbr`)**, and **ePub Novels (`.epub`)**.
- Automatic format detection via magic bytes and content heuristics.

### ✅ Phase 7: Virtual Table Read Studio
- Multi-character synchronized teleprompter with real-time speech cadence (~150 WPM).
- Director performance notes and dialogue cue extraction.
- Instant vocal audition triggers for individual lines or full scenes.

### ✅ Phase 8: Character Concept Art Studio & Model Sheets
- 4-angle turnaround model sheet generator (Front, 3/4, Profile, Back).
- 6-expression model sheet matrix generator (Neutral, Joy, Anger, Sorrow, Fear, Resolve).
- Executive Casting & Character Look-Book PDF deck exporter.

### ✅ Phase 9: Graphic Novel Creation Studio
- Multi-panel dynamic layout engine (4-Quadrant, 6-Grid, Dynamic Action, Manga Split, Webtoon Vertical).
- Geometry-aware dialogue balloon and caption box placement.
- 300 DPI CMYK-ready Graphic Novel Print PDF and CBZ comic export.

### ✅ Phase 10: World-Class 27-Script Example Suite & Master Catalog
- Comprehensive collection of **27 authentic sample scripts** in `docs/examples/`:
  - **9 Format Verification Scripts** (`.fountain`, `.fdx`, `.docx`, `.pdf`, AV `.txt`, Stage Play `.txt`, `.cbz`, `.epub`, Standard `.txt`).
  - **6 Flagship Engine Showcases** (Story Doctor 15-Beats, Table Read Voice Casting, Camera Motion, Graphic Novel Studio, Audio Scoring/Foley, Character Look-Book).
  - **9 Genre & Visual Style Masterpieces** (Cyberpunk Neo-Noir, Historical Prestige, Expressionist Horror, Kinetic Action, Wes Anderson Symmetry, Wong Kar-wai Impressionism, Dogme Verité, Anime Ghibli Fantasy, Spaghetti Western).
  - **3 Duration Spectrum Tiers** (1-Min Micro Pitch, 5-Min Short Film, 10-Min TV Pilot Teaser).
- Master interactive catalog [`docs/examples/README.md`](./examples/README.md) with 100% test automation verification.

---

## 🛠️ Remediation Phases (11 through 14) — **Current Priority**

Derived from the [October 2026 audit](./AUDIT_2026-10-14.md). These phases take precedence over the exploratory horizons below. Each closes a specific, evidenced finding.

```
[Phase 0: Release Blockers ✅] ──► [Phase 11: Security Hardening]
                                              │
        [Phase 14: Packaging] ◄── [Phase 13: Frontend Quality] ◄── [Phase 12: Reliability]
```

### ✅ Phase 0: Release Blockers — **COMPLETE (v3.4.0)**
- Completed and pinned `backend/requirements.txt`; the app can now install and boot from a clean checkout.
- Replaced the legacy `google-generativeai` SDK with `google-genai`, which the provider actually imports.
- Closed a confirmed arbitrary file read in the sample-script loading endpoints.
- Restored the non-functional ESLint configuration and repaired the GitHub Actions CI pipeline.
- Single-sourced the API version across OpenAPI, `/health`, `/`, and `package.json`.
- Added 13 regression tests (suite: 104 → 117).

### ✅ Phase 11: Security Hardening — **COMPLETE (2026-12-19)**
- **Fail-closed encryption (`SEC-07`)**: 600,000-iteration PBKDF2-HMAC-SHA256 (`enc:v2:`) with per-install random keyfile (`.cinematrix.key`) when `STORYBOARD_SECRET_KEY` is unset, fail-closed `encrypt_api_key()`, and transparent migration decryption for legacy `enc:` tokens.
- **Credential & trust-boundary isolation (`SEC-01`–`SEC-06`, `SEC-09`, `SEC-12`, `SEC-13`)**: Blocked `base_url` persisted-key exfiltration, cross-provider key reuse/leakage, animatic path-traversal writes, SSRF, clipboard key leaks, unconditional Pollinations.ai cloud fallbacks, CSV/header injection, and tautological governance hash checks; enforced loopback-only binds and explicit frontend CORS origins.
- **Upload & XML hardening (`SEC-08`)**: Enforced ZIP entry/size decompression budgets, rejected XML `DOCTYPE`/`ENTITY`, and clamped audio/video duration inputs.
- **Permissive license compliance (`SEC-11`)**: Removed AGPL-3.0 `PyMuPDF` in favor of `pypdf`/`pdfplumber`; ran `npm audit fix`; re-enabled Dependabot.
- **Sanitised error envelope**: Global handler returns correlation `error_id` with stack traces written to local logs only.
- **Negative-path regression suite**: Added `backend/tests/test_audit_remediation.py` locking in all security & correctness fixes.

### ✅ Phase 12: Reliability & Performance — *CORE COMPLETE (2026-12-19)*
- ✅ **Moved blocking work off the event loop**: PDF/DOCX/CBZ/EPUB parsing, ReportLab exports, OpenCV animatics, and NumPy-vectorized WAV synthesis now run off-loop via `asyncio.to_thread()`; `GoogleProvider` uses async SDK / thread offloading; SQLite WAL + `foreign_keys=ON` enabled.
- ✅ **Core workflow repairs**: Preserved dialogue cues through parsers, fixed `gpt-image-1` OpenAI calls, embedded artwork in `.cbz` and Graphic Novel Print PDF, fixed transactional script versioning and batch master-reel compilation without temp file leaks, and removed dead `chromadb` / orphaned modules.
- ✅ **Resumable batch generation**: SQLite-persisted frame IDs/options/checkpoints, atomic frame-result/checkpoint commits, startup recovery, retry of incomplete failures, progress polling, SSE, and cooperative cancellation.
- ✅ **Query efficiency**: `GET /projects` uses grouped counts rather than per-project count queries. `backend/tests/test_project_list_query_budget.py` verifies that the SELECT count remains constant as projects are added.

### ⚙️ Phase 13: Frontend Quality — *core gates complete; UI refinement remains*
- ✅ **Automated checks**: 4 Vitest/Testing Library tests and 6 Playwright browser tests. Axe runs across all seven primary navigation destinations, the project card, uploader, and project-backed studio states; 14 WCAG 2 A/AA and WCAG 2.1 A/AA page-state scans report no violations.
- ✅ **Lint and dependency security**: ESLint 10 flat config with `lint:strict` at zero warnings; Vite 8 and the current ESLint toolchain are installed, and `npm audit` reports zero vulnerabilities.
- ✅ **Shared API/error handling**: Frontend component requests use the shared `apiFetch`/`apiFetchJson` layer; accessible load-error notices and retry behavior now cover the project list and storyboard, with explicit load errors in the other major data views.
- ✅ **Accessibility fixes**: Corrected contrast, control-name, and keyboard-scroll issues found by axe across Configuration, Story Doctor, Table Read, Script Upload, the production rail, storyboard frames, and no-project states.
- ✅ **Component decomposition**: Extracted storyboard image-generation telemetry and notifications into `StoryboardImageStatus.tsx`, reducing `StoryboardGallery.tsx` from 1,082 to 898 lines.
- ⬜ **Remaining UI refinement**: Continue decomposing other large views and add targeted checks for remaining modal and transient interaction states. The 14 automated scans cover all primary navigation destinations and key project workflows, but do not claim conformance across every possible UI state.

### 📦 Phase 14: Packaging & Portability — *target v4.0.0*
- ✅ **Cross-platform launch**: `desktop_launcher.py` discovers browsers on Windows, macOS, and Linux; release bundles include both `start_cinematrix.bat` and `start_cinematrix.sh`.
- ✅ **Orphaned modules**: the unused `memory_service.py`, `feedback_engine.py`, and `prompt_optimizer.py` have been removed.
- ✅ **Reproducible unsigned build artifacts**: `build_desktop.py` normalizes archive timestamps/order and emits `CineMatrix-Studio.zip` plus a SHA-256 sidecar. Two consecutive Windows builds produced the same hash; the clean Windows bundle smoke test passed.
- ⚠ **Cross-platform CI verification**: a Windows/macOS/Linux matrix runs PDF readback checks, builds twice and compares hashes, launches a clean bundle, and uploads artifacts. Run `50533103866` was blocked before runner startup because GitHub reports the account is locked for a billing issue; rerun after the account is restored.
- ⚠ **Artifact signing workflow**: after the platform matrix succeeds on `main`, GitHub Actions uses Sigstore keyless signing via GitHub OIDC to sign and verify each package, then uploads the signature bundles. No long-lived signing key or repository secret is required. The signing job was skipped because the matrix could not start; rerun after the billing lock is resolved.
- ⏸ **GPU scheduling**: deferred because the current runtime has no local GPU Whisper/TTS/diffusion workload to schedule.
- ⚙ **PDF portability**: the platform matrix generates and parses both storyboard and graphic-novel PDFs. Current ReportLab output uses standard PDF fonts and has no host font-file lookup path.

---

## 🔮 Future Evolutionary Horizons (Phases 15 through 19)

```
[Phase 15: Real-Time Collaboration] ──► [Phase 16: Neural Voice Cloning]
                │                                    │
[Phase 17: 3D Spatial OpenUSD] ◄───── [Phase 18: Mobile Director PWA]
                │
[Phase 19: Enterprise Cloud Cluster & NLE Export]
```

### 🚀 Phase 15: Real-Time Multi-User Writer's Room Collaboration
- **WebSockets / CRDT Synchronization**: Simultaneous multi-user script editing, scene reordering, and storyboard prompt tuning.
- **Role-Based Permissions**: Writer, Director, DP, Producer, and Client review access tiers.
- **Inline Annotation Threads**: Frame-by-frame director feedback, timestamped voice notes, and change revision tracking.

### 🎙️ Phase 16: Neural Voice Cloning & Expressive Audio Stems
- **Zero-Shot Voice Cloning**: Ability for voice actors and directors to upload 10-second reference samples to create custom character voices.
- **Dynamic Emotional Inflection**: LLM-driven vocal modulation based on scene intensity (whispering, shouting, trembling, breathless).
- **Multi-Track Audio Stems (DAW Export)**: Export separate dialogue stems, background music score tracks, and foley SFX channels (`.wav` stems or OMF/AAF formats).

### 🌐 Phase 17: 3D Spatial Scene Reconstruction & OpenUSD/Blender Pipeline
- **2D-to-3D Spatial Depth Extraction**: Generating depth maps and 3D Gaussian Splats from rendered 2D storyboard frames.
- **Universal Scene Description (OpenUSD)**: Export 3D camera frustums, stage geometry, and character placement into Blender, Unreal Engine 5, and Maya.
- **Virtual Camera Path Keyframing**: True 3D orbital camera sweeps, crane maneuvers, and lens focal adjustments.

### 📱 Phase 18: Mobile & iPad Director Viewfinder App
- **Progressive Web App (PWA) & Offline Sync**: On-set tablet mode with offline caching of shot lists, frames, and audio reads.
- **AR Camera Framing Slate**: Augmented reality framing assistant to preview generated storyboard camera angles on physical filming locations.
- **Live Shot Logging**: Mark scenes as *Shot*, *Next Up*, or *Omitted* during physical production with instant cloud sync.

### ⚡ Phase 19: Enterprise Cloud Cluster & Non-Linear Editor (NLE) Bridge
- **Distributed GPU Cloud Rendering**: Asynchronous distributed batch rendering of thousands of storyboard frames in parallel.
- **Native NLE Timeline Export**: Export directly to **Apple Final Cut Pro XML**, **Adobe Premiere Pro XML**, and **DaVinci Resolve Timeline (`.edl`/`.xml`)** with video animatics and synchronized audio pre-assembled on the timeline.
- **Single Sign-On (SSO) & Studio Security**: Enterprise SAML/Okta integration, SOC2-compliant encryption, and automated NDA content watermarking.

---

## Technical Governance & Standards

- **Architectural Tenet**: Clean, modular micro-engines with decoupled providers.
- **Code Quality**: 199 backend tests currently pass, with 4 frontend unit tests and 6 browser tests. Browser accessibility coverage spans 14 primary-view/project-state scans; full statement coverage and every transient/modal UI state are not claimed.
- **Release Gate**: no release ships unless it installs and boots from a clean checkout, the full suite is green, and CI passes on `main`.
- **Directives**: Governed by the **PRISM Sacred Covenant** and the **10 Permanent Active Directives**.
