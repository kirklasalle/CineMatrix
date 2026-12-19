# Changelog — CineMatrix Studio

All notable changes to **CineMatrix Studio** (formerly *Storyboard AI*) are documented in this file.
This project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html) and is governed by **The PRISM Sacred Covenant** and **Permanent Active Directives (The 10 Laws)** by Kirk LaSalle.

Current status is tracked in [STATUS.md](./STATUS.md). Forward plans live in [ROADMAP.md](./ROADMAP.md).

---

## [Unreleased]

### 📦 Phase 12–14 Reliability, Frontend Quality & Packaging Follow-up (2026-12-19)

- **Phase 12 query budget:** Confirmed `GET /projects` uses grouped counts and added a regression test that verifies SELECT query count stays constant as the project list grows.
- **Frontend quality gates:** Added Playwright dashboard/retry/accessibility checks; the browser suite now passes 6 tests, alongside 4 Vitest tests. ESLint 10 strict lint passes with zero warnings, typecheck/build pass, and `npm audit` reports zero vulnerabilities.
- **View-wide accessibility review:** Ran 14 axe WCAG 2/2.1 A/AA scans across all primary navigation destinations, project-backed studios, upload, and project-card states. Fixed discovered text contrast and accessible-name issues; all 14 scans pass without violations.
- **Studio decomposition:** Extracted storyboard image telemetry and notification UI into `StoryboardImageStatus.tsx`, reducing `StoryboardGallery.tsx` from 1,082 to 898 lines. Further decomposition and checks for modal/transient states remain planned.
- **Shared API and visible errors:** Routed frontend component API traffic through the shared fetch helper and added accessible retry/error notices across major views.
- **Reproducible unsigned desktop package:** The builder now normalizes ZIP entry timestamps/order, includes the Unix launcher, emits `CineMatrix-Studio.zip` and a SHA-256 sidecar, and uses `SOURCE_DATE_EPOCH`. Two consecutive Windows builds matched byte-for-byte; a clean Windows bundle smoke test passed.
- **Cross-platform release verification and signing:** CI defines Windows/macOS/Linux PDF readback, repeat-build hash comparison, clean bundle launch, and unsigned intermediate artifact upload. On successful `main` builds, Cosign keyless-signs and verifies each package via GitHub OIDC, then uploads signed archives and Sigstore bundles; no long-lived signing secret is required. Hosted run `50533103866` was blocked before runner startup by GitHub's account billing lock; its signing job was skipped, so hosted verification still needs a rerun after account access is restored.
- **Verification:** Backend `pytest` — 199 passed; frontend unit tests — 4 passed; Playwright — 6 passed (14 axe page-state scans); `lint:strict`, `typecheck`, `build`, and `npm audit` passed.

### 🔐 Phase 1 Security & Phase 2 Reliability Remediation (2026-12-19)

- **Phase 1 security hardening:** Added trusted-host validation, browser-origin mutation tokens across routes, bounded Story Doctor inputs, knowledge-base provenance/confidence controls, streamed Greenlight ZIP exports, runtime ElevenLabs voice discovery, and a pinned FFmpeg dependency with a licensing note.
- **Restart-resumable production jobs (`CRIT-05`):** Extracted batch execution into `ProductionJobService`; persisted frame selections, options, and completion checkpoints; committed frame database results with their checkpoints atomically; resumed queued/interrupted work on startup; retried failed items while skipping completed ones; and retained progress, SSE, and cooperative cancellation.
- **Character reference conditioning (`CRIT-08`):** Frame generation now sends embedded PNG/JPEG/WebP references to OpenAI `gpt-image-1`; text-only providers and unsupported references explicitly report a prompt-only fallback.
- **Unified story structure (`CRIT-11`, `CRIT-12`):** Shared act-boundary classification between beat distribution and the narrative arc, and replaced randomized turnaround `hash()` seeds with stable SHA-256-derived seeds.
- **Scoped architecture plan (`ARCH-01`):** Documented phased router decomposition and added restart, migration, cancellation, reference-conditioning, and act-boundary regressions.
- **Verification at Phase 2 commit:** All 192 backend tests passed (2 dependency deprecation warnings); 4 frontend tests passed; frontend typecheck/build passed and lint reported 71 warnings. Later Phase 12–14 verification is recorded above.

### 🎬 Oscar-Caliber Start-to-Finish Production Pipeline & R&D Upgrades (2026-12-18)

- **Guided 6-Stage All-Acts Production Rail (`PROD-01`, `PROD-07`):** Added persistent `ProductionPipelineRail` across all project studios with live stage completion (`GET /projects/{id}/production-status`), **Next Step →** guidance, Act I–III scene jumping, and one-click **Greenlight Pitch Package** download.
- **Unified Greenlight Executive Pitch Package (`PROD-06`):** Added `GET /projects/{id}/export/greenlight-package.zip` bundling the Executive Storyboard PDF, All-Acts Story Doctor Coverage JSON, Visual Character Look-Book PDF, formula-safe Shot List CSV, Fountain Screenplay, Scored H.264 Master Animatic Reel MP4, and provenance manifest.
- **Real All-Acts Story Doctor & Versioned Script Rewrites (`PROD-02`, `CRIT-03`):** Upgraded `StoryDoctor` from index-percentage math to hybrid intensity/dramaturgic beat matching with dynamic pacing grades, warnings, and non-static coverage strengths/recommendations; wired `POST /projects/{id}/scenes/{scene_number}/apply-rewrite` to save Story Doctor punch-ups as versioned `Script` snapshots.
- **Audible Table Read & Soundstage Studio (`PROD-03`, `PROD-04`):** Upgraded `TableReadStudio` to play synchronized multi-voice dialogue (OpenAI TTS-1 / ElevenLabs / offline Web Speech API fallback) and added the Soundstage panel for 44.1 kHz stereo WAV cinematic score & foley synthesis.
- **Browser-Universal H.264 + Scored Master Reel (`CRIT-01`):** Upgraded `VideoEngine` to encode `libx264` (`yuv420p` + `faststart`) via `imageio-ffmpeg` and mux synchronized AAC score audio into Master Reels.
- **Character 4-Angle Turnaround & Visual Look-Book (`NOV-03`, `PROD-04`):** Added `POST /projects/{id}/characters/{char_id}/generate-turnaround`, embedded character reference visuals in `ConceptArtEngine.generate_lookbook_pdf()`, and wired **Export Look-Book PDF** in `CharacterLibraryView`.
- **Multi-Balloon CMYK Print Graphic Novel (`CRIT-04`):** Upgraded `GraphicNovelEngine.generate_print_pdf()` with wrapped multi-balloon lettering and 0.125" CMYK print crop marks.
- **Resumable Background Job Queue (`ARCH-01`) & Tier-2 Media Adapters (`NOV-01`, `NOV-05`):** Added SQLite-backed `ProductionJob` queue (`POST /projects/{id}/jobs`, `GET /jobs/{id}`, SSE `/events`, `POST /cancel`) and optional ElevenLabs TTS + Veo/Runway/Kling capability registry (`GET /media/adapters`).
- **Security & Scale Hardening (`SEC-01`–`SEC-03`, `ARCH-02`–`ARCH-04`, `CRIT-02`, `CRIT-05`):** Added per-session `X-CineMatrix-Token` CSRF protection on `/system/shutdown` and batch routes, XML prompt framing (`wrap_untrusted_xml`), grouped SQLite aggregates in `GET /projects`, streaming KB distillation + temporal decay, cross-platform macOS/Linux browser discovery in `desktop_launcher.py`, `resolveAssetUrl()` + `/static` Vite proxy, and a **Vitest + React Testing Library** frontend test suite.

### 🔒 Security Hardening & Compliance (2026-11-25 Audit Remediation)

- **Blocked credential exfiltration via `base_url` override (`SEC-01`):** `_merge_with_persisted_config()` now refuses to attach persisted API keys when a request overrides `base_url` to a host other than the saved or canonical provider host.
- **Closed arbitrary `.mp4` path-traversal write (`SEC-02`):** `POST /frames/{id}/generate-animatic` allow-lists `motion_preset` against `MOTION_PRESETS`, and `VideoEngine` enforces strict `VIDEO_DIR` containment via `resolve_video_output_path()`.
- **Enforced loopback-only binding everywhere (`SEC-03`):** `backend/main.py` `__main__` now binds `127.0.0.1:8000` (previously `0.0.0.0:8000`).
- **Redacted plaintext API keys in frontend state & debug copy (`SEC-04`):** `App.tsx` strips `api_key` from root state and redacts it in `copyDebugInfo()`; `Configuration.tsx` no longer passes raw keys up via `onSave`.
- **Closed cross-provider credential leakage (`SEC-05`):** `POST /characters/audition` now verifies `config.type == "openai"` before contacting OpenAI; `POST /providers/save` clears the stored key when switching providers with a blank key field.
- **SSRF & local file read containment (`SEC-06`):** `GET /providers/local/models` requires loopback URLs; `ExportService`, `VideoEngine`, and `comic_parser` validate external URLs against private/loopback/metadata IPs (`follow_redirects=False`) and restrict local file reads strictly to `STATIC_DIR`.
- **Fail-closed v2 encryption with per-install random key (`SEC-07`):** `crypto_utils.py` now derives keys with 600,000-iteration PBKDF2-HMAC-SHA256 (`enc:v2:`), auto-generates a per-install random secret in `.cinematrix.key` when `STORYBOARD_SECRET_KEY` is unset, fails closed on encryption errors, and retains transparent read-only decryption for legacy `enc:` tokens.
- **Upload, XML & duration DoS hardening (`SEC-08`):** Added shared `backend/security_utils.py` enforcing ZIP entry-count (500) and uncompressed-size budgets (50 MB total / 10 MB per member) across `.cbz`, `.epub`, and `.docx`; rejected XML `<!DOCTYPE`/`<!ENTITY` declarations; clamped audio (`0.5–60s`) and animatic (`0.5–15s`) durations and rejected `NaN`/`Inf`.
- **Completed privacy-first opt-in cloud image fallback (`SEC-09`):** Added `allow_cloud_image_fallback` column/schema/UI toggle (default `False`), removed unconditional Pollinations.ai calls from `main.py` and the `onError` Pollinations rewrite from `StoryboardGallery.tsx`.
- **Prompt-injection delimiting (`SEC-10`):** Delimited untrusted screenplay and Knowledge Base context in `StoryboardEngine` prompts and sanitized/capped `knowledge_base.learn()` entries.
- **Resolved AGPL-3.0 license conflict & supply-chain debt (`SEC-11`):** Removed AGPL-3.0 `PyMuPDF` (now uses permissively licensed `pypdf` + `pdfplumber`), aligned `README.md` with MIT `LICENSE`, ran `npm audit fix` (16 → 8 dev-only vulnerabilities), and re-enabled Dependabot (`open-pull-requests-limit: 5`).
- **Fixed tautological governance check (`SEC-12`):** Pinned `EXPECTED_GOVERNANCE_SHA256` in `governance.py` and made `boot_verify()` halt via `RuntimeError` on mismatch.
- **CSV formula neutralization, safe filenames, narrow CORS & sanitized 500s (`SEC-13`):** Sanitized exported CSV cells and `Content-Disposition` filename slugs; narrowed CORS to explicit frontend loopback origins; replaced raw HTTP 500 exception disclosure with correlation `error_id`.

### 🐛 Fixed — Workflow, Runtime & Packaging Integrity

- **Audio API `NameError: base64` crashes (`CRIT-01`):** Imported `base64` at top scope in `main.py`, vectorized `AudioScoringEngine` in NumPy (~100× speedup), added smooth chord crossfades, and fixed `rain_storm` / `gunshot_reverb` synthesis.
- **Image fallback `NameError: random` & `LocalProvider(base_url=None)` (`CRIT-02`):** Removed unimported `random` fallback; defaulted `LocalProvider` cleanly and made `LocalProvider.generate_image()` raise `NotImplementedError` instead of returning a sentence string.
- **Batch master-reel signature mismatch & temp clip leak (`CRIT-03`, `ARCH-03`):** Fixed `VideoEngine.compile_master_reel()` call in `generate_all_project_animatics`, switched intermediate clips to `tempfile.TemporaryDirectory()` (eliminating `static/videos/` leaks), added aspect-ratio-preserving cover crop, and replaced `os._exit(0)` with graceful `SIGINT` shutdown.
- **Dialogue cue preservation (`CRIT-04`):** Preserved speaker cues and newline boundaries in `fountain_parser.py`, `fdx_parser.py`, and `script_parser.py`, fixing Virtual Table Read speaker extraction and Fountain round-trip export.
- **OpenAI `gpt-image-1` API compatibility (`CRIT-05`):** Updated `OpenAIProvider.generate_image()` to use `1536x1024`, `quality="medium"`, and decode `b64_json` data URIs.
- **`.cbz` & Graphic Novel Print PDF artwork (`CRIT-06`, `CRIT-07`):** `create_cbz_package()` now embeds real PNG pages (round-trippable by `parse_cbz()`); `GraphicNovelEngine.generate_print_pdf()` and `GraphicNovelStudio.tsx` now embed panel artwork with CMYK print colors.
- **Script revisioning, 404 semantics, `.cbr` handling & UI fixes (`CRIT-08`, `CRIT-09`):** Enforced SQLite `PRAGMA foreign_keys=ON` + `WAL`, transactional `version + 1` on re-upload, HTTP 404 on missing projects, explicit 400 on `.cbr`, async `GoogleProvider` calls, modern Anthropic/Groq/Google defaults, TableRead timer/bounds fixes, and `benchmark_openrouter.py` decryption.
- **Desktop bundle examples & dead code cleanup (`ARCH-01`, `ARCH-02`, `ARCH-04`):** `build_desktop.py` now packages `docs/examples/` (and excludes `.key` files), `desktop_launcher.py --smoke-test` verifies `/examples` + preview, blocking endpoints offload via `asyncio.to_thread()`, removed dead `chromadb` + `memory_service.py` / `feedback_engine.py` / `prompt_optimizer.py`, made `logging_config.py` idempotent with rotating `governance_audit.log`.

### 📚 Documentation & Artifacts
- Added [docs/AUDIT_2026-11-25.md](./AUDIT_2026-11-25.md) due-diligence audit & remediation ledger; reconciled `README.md`, `SECURITY.md`, `deploy_config.json`, `content_agreement.py`, `ScriptUploader.tsx`, `API_REFERENCE.md`, `STATUS.md`, `ROADMAP.md`, `.nexus_briefing.md`, and `docs/openclaw/README.md`.

### Previously Completed Post-v3.3.0 Follow-ups

### Fixed

- **Shutdown screens pointed at a launcher that does not exist.** The Shutdown dialog and the post-shutdown page told users to run `start_storyboard.bat`; both now name `start_cinematrix.bat`. The dialog title, header tooltip, footer brand, copyright line, and `/system/shutdown` response no longer say "Storyboard AI".
- **The launcher now exits after the in-app Shutdown** instead of waiting for Ctrl+C with a stopped backend (browser-fallback and handed-off-window paths).
- **Missing page icon.** `index.html` referenced `/vite.svg`, which was never shipped (404 in every bundle). Added a CineMatrix clapperboard `favicon.svg`; the bundle smoke test now fails if a declared page icon does not resolve.
- **Replaced deprecated `datetime.utcnow()`** across the backend with `time_utils.utc_now()`. It still returns naive UTC, so stored timestamps and log formats are unchanged. Test-run warnings dropped from 30 to 2 (the remaining two come from Starlette's test client).

### Changed

- **CI:** `actions/checkout`, `actions/setup-python`, and `actions/setup-node` moved to v7 (Node 24 runtime). Frontend builds moved from Node 20 (end-of-life) to Node 24 LTS.

### Tests

- 5 new launcher tests: backend-exit detection, shutdown-aware waiting, the favicon resolving to a shipped file, and restart instructions naming a real `.bat`. Suite total: **136 tests, all passing.**

---

## [3.3.0] — 2026-10-14 — Integrity & Reliability Release

A full codebase and documentation audit ([AUDIT_2026-10-14.md](./AUDIT_2026-10-14.md)) found that **v3.2.0 could not be installed or started from a clean checkout**, and confirmed an exploitable arbitrary file read. This release fixes both, repairs the CI pipeline, and brings every document back in line with the shipped code. No new features.

### 🔴 Fixed — Release Blockers

- **Application could not start from a clean install.** `backend/requirements.txt` omitted packages that `backend/main.py` imports at module load time, so `pip install -r backend/requirements.txt` produced an API that crashed on import:
  - Added `opencv-python-headless` and `numpy` — imported by `backend/video_engine.py`, which `main.py` imports directly. Without them: `ModuleNotFoundError: No module named 'cv2'`.
  - Added `PyMuPDF` and `pypdf` — used by the PDF ingestion fallback chain in `main.py` and `examples_service.py`. The error message at `main.py:1515` told users to install PyMuPDF, a package the project never declared.
  - **Replaced `google-generativeai` with `google-genai`.** `providers/google_provider.py` uses the new Google GenAI SDK (`from google import genai`); the legacy package does not provide it, producing `ImportError: cannot import name 'genai' from 'google'` and taking down the entire API.
- **All runtime dependencies are now version-pinned** against a verified-working set (Python 3.14), making installs reproducible.
- **Added `backend/requirements-dev.txt`** so the test suite has a declared, installable dependency set.
- **Repaired the GitHub Actions CI pipeline**, which installed the incomplete requirements file and therefore could not have been passing on `main`. It now installs `requirements-dev.txt`, runs on Python 3.12, and gates on frontend lint.

### 🟠 Fixed — Security

- **Arbitrary file read via sample-script path traversal.** `POST /projects/{id}/load-example` and `POST /projects/create-with-example` joined attacker-controlled `category` and `filename` values directly onto the examples directory with no containment check. A request with `{"category": "../..", "filename": "README.md"}` returned `200 OK` and ingested the out-of-tree file as project content.
  - Added `resolve_example_path()` in `backend/examples_service.py`, enforcing real-path containment within `EXAMPLES_BASE_DIR` and rejecting absolute paths, drive letters, and traversal sequences.
  - Both body-driven routes and `read_example_content()` now resolve through it; rejected paths return `400 Bad Request` and are logged as security events.
  - Verified: the previously successful exploit now returns `400 {"detail":"Invalid example script path."}`.
- **Desktop bundles included development data.** The packaging ignore pattern did not exclude generated media and copied the local `storyboard.db` into `dist_release/`. The builder now excludes databases, logs, caches, test fixtures, environment files, and generated audio/video while retaining clean runtime directories.

### 🔴 Fixed — Desktop Bundle Could Not Launch

Release verification found that an unzipped `dist_release/` package could not open its interface:

- **The launcher ran `npm run dev` in a `frontend/` folder the bundle does not contain**, and never served the prebuilt `frontend_dist/`. `desktop_launcher.py` now detects *bundled* vs *development* mode and, in bundles, serves `frontend_dist/` itself on `127.0.0.1:5173`. It pins JavaScript/CSS MIME types (the Windows registry can map `.js` to `text/plain`, which blocks ES modules), falls back to `index.html` for client routes, and refuses to share an occupied port.
- **Node.js is no longer required to run a release.** `start_cinematrix.bat` creates a private `.venv` on first run and installs `backend/requirements.txt`, reinstalling automatically when requirements change.
- **Python version selection.** The launcher picks Python 3.14 → 3.13 → 3.12 via the `py` launcher instead of whatever `python` is on PATH. Python 3.15 has no `onnxruntime` wheels yet, so `chromadb` cannot install on it. A `.venv` built with an unsupported version is rebuilt.
- **The app window no longer shuts itself down.** Edge/Chrome app mode now uses a dedicated profile, so the launch is not handed to an already-running browser, which used to return immediately and trigger cleanup. Default-browser fallback waits for Ctrl+C instead of exiting.
- **Stale `v3.2` strings removed** from the launcher banner, User-Agent, batch file, and onboarding guide. The onboarding quickstart now describes the bundle install, not a developer checkout.
- **New `--smoke-test` and `--no-window` launcher flags**, plus a **Windows CI job** that builds the bundle, copies it to a clean directory, and runs the real `start_cinematrix.bat --smoke-test`, verifying first-run setup, `/health`, interface assets, client routing, and CORS.

### 🛠️ Fixed — Tooling & Consistency

- **Restored frontend lint.** `package.json` declared a `lint` script but no ESLint configuration existed anywhere in `frontend/`, so `npm run lint` failed with *"ESLint couldn't find a configuration file"*. Added `frontend/.eslintrc.cjs` (TypeScript + React Hooks + React Refresh) and configured `no-constant-condition` to permit the SSE read loop.
- **Added `typecheck` and `lint:strict` npm scripts.** `lint` now reports warnings without failing the build; `lint:strict` retains the zero-warning gate as the Phase 13 target.
- **Single-sourced the API version.** `FastAPI(version=...)` advertised `2.0.0` while `/health` and `/` reported `3.2.0`. All three now derive from `APP_VERSION` in `backend/main.py`, and the OpenAPI title is corrected from "Storyboard AI API" to "CineMatrix Studio API".
- Aligned `frontend/package.json` to `3.3.0`.

### ✅ Added — Tests

- New `backend/tests/test_security_paths.py` (13 tests) covering:
  - path-traversal rejection across resolver, `load-example`, and `create-with-example`;
  - absolute-path and drive-letter rejection;
  - the dependency contract (required packages declared, legacy Google SDK absent);
  - version consistency across OpenAPI, `/health`, `/`, and the desktop build manifest.
- New `backend/tests/test_desktop_launcher.py` (14 tests) covering bundle/development mode detection, the bundled interface server (MIME types, SPA fallback, 404s, path traversal, occupied-port refusal), single-sourced launcher versions, and the Python-only CRLF batch launcher.
- Suite total: **104 → 131 tests, all passing.**

### 📚 Documentation

- **Added [`docs/STATUS.md`](./STATUS.md)** — the single source of truth for current project state, health dashboard, known limitations, release-readiness gates, and next actions.
- **Added [`docs/AUDIT_2026-10-14.md`](./AUDIT_2026-10-14.md)** — full audit findings with file:line evidence, verified metrics, revised scoring, and the phased remediation plan.
- **Rewrote [`docs/ROADMAP.md`](./ROADMAP.md)** — now records actual delivered state alongside remediation Phases 11–14, replacing the aspirational-only plan.
- **Rewrote [`docs/API_REFERENCE.md`](./API_REFERENCE.md)** — previously documented 31 of 60 endpoints and listed `POST /projects/upload`, which does not exist. Now covers **all 60 routes** with correct paths.
- **Rebranded remaining "Storyboard AI" references** to CineMatrix Studio across the changelog, roadmap, PRD, API reference, user guide, developer guide, and the examples catalog.
- **De-duplicated documentation.** `PRD.md`, `USER_GUIDE.md`, and `DEVELOPER_GUIDE.md` existed as byte-identical copies in both the repository root and `docs/`. `docs/` is now canonical; the root copies are pointer stubs.
- **Corrected false claims** in the PRD, README, and guides: test counts, studio/workspace counts and their keyboard-shortcut order, the `14,000+ archetype combinations` figure, and the broken `d:/Projects/storyboard/...` cross-reference.
- **Rewrote [`SECURITY.md`](../SECURITY.md)** with the explicit local-first deployment model, the loopback-only warning, and the `STORYBOARD_SECRET_KEY` guidance.
- **Archived** five superseded documents into [`docs/archive/`](./archive/) with an index explaining what supersedes each.
- **Single-sourced the desktop release version.** `build_desktop.py` no longer hardcodes `3.2.0`; it reads `APP_VERSION` from `backend/main.py`, and a test prevents the hardcode from returning.

### 📦 Previously Shipped, Now Documented

These changes landed after the 3.2.0 entry was written and had never been recorded in the changelog:

- **Desktop launcher** (`desktop_launcher.py`, `build_desktop.py`, `dist_release/`) — packaged one-click startup with backend health probing and native window shell.
- **NLE keyboard navigation** — J-K-L scrubbing, 1–9 studio switcher, and Spacebar audition via `frontend/src/hooks/useNleKeyboardShortcuts.ts`, with an in-app reference modal (`NleShortcutsModal.tsx`).
- **Screenwriter Onboarding Guide** (`SCREENWRITER_ONBOARDING_GUIDE.md`).
- **GitHub community suite** — CI workflows, issue forms, pull request template, contributing guide, code of conduct, security policy, citation metadata, and licence.

---

## [3.2.0] — 2026-08-14 — World-Class Sample Scripts, Auto-Imaging & Graceful Teardown


### 🌟 Major Additions
- **27 World-Class Sample Screenplay Library (`docs/examples/`)**:
  - Organized across 4 curated categories:
    1. **Universal Formats (9 scripts)**: Final Draft `.fdx`, standard `.fountain`, Microsoft Word `.docx`, shooting `.pdf`, comic archive `.cbz`, manga archive `.cbr`, ePub podcast `.epub`, commercial spec `.txt`, 30-min sitcom teleplay `.fountain`.
    2. **Engine Showcases (6 scripts)**: Blake Snyder 15-Beat Sheet, Multi-Voice Table Read, 24 FPS Chase Animatic, Manga Split Graphic Novel, 44.1kHz Audio Score & Foley, 8 Jungian Archetypes Look-Book.
    3. **Genres & Visual Styles (9 scripts)**: Cyberpunk Neo-Noir, Historical 35mm Drama, Grimdark Psychological Horror, Military Action Blockbuster, Sunlit Romantic Comedy, Urban Fantasy Inks, Cinema Vérité Documentary, Studio Ghibli Anime Fairytale, Sergio Leone Spaghetti Western.
    4. **Duration Spectrum Tiers (3 scripts)**: 1-Minute Micro Scene, 5-Minute Short Film, 15-Minute Feature Act One.
  - Built **Interactive Example Scripts Hub** in the UI with instant 1-click project creation, script previews, and category filtering.
  - Added REST API endpoints: `GET /examples`, `GET /examples/{cat}/{filename}`, `POST /projects/create-with-example`, `POST /projects/{id}/load-example`.

- **Auto-Action Image Generation & Pre-Visualization**:
  - Automatically synthesizes and embeds 16:9 cinematic storyboard visuals whenever an example script is loaded or analyzed.
  - Implemented SSE streamed frame image persistence in SQLite and real-time gallery delivery.
  - Added deterministic high-fidelity fallback rendering so exploration never halts on unconfigured API keys.
  - Added master toolbar batch actions: **"Render All Frames"** (`POST /projects/{id}/generate-all-images`) and **"Animate All Frames"** (`POST /projects/{id}/generate-all-animatics`).

- **Cinematography Specification Bar & Lightbox Inspection**:
  - Redesigned storyboard frame cards to feature a permanent, non-overlapping **Camera & Lighting Spec Bar** displaying Shot Type, Camera Motion, Lens, Lighting, and Director's Notes with zero clipping.
  - Elevated tooltip z-index to `z-[99999]` with backdrop blur.
  - Built Fullscreen Image Lightbox Modal for high-resolution inspection of cinematography frames.

- **Graceful Studio Shutdown System**:
  - Added `POST /shutdown` endpoint with PRISM audit logging, thread safety, and scheduled OS process exit.
  - Built modal dialog confirmation with visual countdown and disconnected state in `frontend/src/components/ShutdownModal.tsx`.
  - Added global top navigation bar button with instant access.

- **Automated Verification**:
  - Expanded backend test suite to **104 automated tests (100% passing)** in `11.33s`.

---

## [3.0.0] — 2026-08-14 — Oscar / Level 3 World-Class Prestige Release

### 🚀 Major Studio Additions
- **Phase 4: Multimodal Animatics & Motion Clips**
  - Built pure local OpenCV sub-pixel affine camera motion engine in `backend/video_engine.py`.
  - Added 6 cinematic motion presets: *Dolly In*, *Dolly Out*, *Pan Left*, *Pan Right*, *Handheld Tension*, and *Slow-Mo Drift*.
  - Built Master Video Reel compiler (`.mp4`) with director title card and lower-third slates.
  - Interactive HD Video Player Modal with loop, playback controls, and direct download.
- **Phase 5: AI Story Doctor & Beat Sheet Analyzer**
  - Implemented Blake Snyder 15-Beat Sheet screenplay classifier in `backend/story_doctor.py`.
  - Real-time narrative tension curve & pacing time-series graph.
  - Interactive Story Doctor chat assistant for scene punch-ups and structural revisions.
  - Executive studio coverage analysis generator (`/projects/{id}/analysis/coverage`).
- **Phase 6: Universal Comic & ePub Parsers**
  - Added `.cbz` and `.cbr` comic book archive parser with `ComicInfo.xml` ingestion.
  - Added `.epub` digital book parser with chapter and dialogue partitioner.
  - Added standard `.cbz` comic book archive exporter.
- **Phase 7: Virtual Table Read Studio**
  - Multi-character synchronized dialogue teleprompter with auto-scrolling line highlighting.
  - Cadence speech timing model (~150 WPM) with natural conversational pauses.
  - Live line voice auditioning across 6 OpenAI TTS voice profiles.
- **Phase 8: Character Concept Art Studio & Model Sheets**
  - 4-angle turnaround model sheet generator (Front, 3/4, Profile, Back).
  - 6-expression model sheet matrix generator.
  - Executive Casting & Character Look-Book PDF deck exporter (`/export/character-lookbook.pdf`).
- **Phase 9: The Graphic Novel Creation Studio**
  - Multi-panel dynamic layout engine: 1-Splash, 2-Cinematic, 3-Strip, 4-Quadrant, 6-Grid Manga, 9-Panel Watchmen, and Webtoon scroll.
  - Geometry-aware speech balloon and caption box placement algorithm.
  - 300 DPI CMYK-ready Graphic Novel Print PDF engine.

### 🎵 Audio & Presentation Enhancements
- **Procedural Cinematic Scoring & Foley Engine (Enhancement B):**
  - 16-bit 44.1kHz stereo WAV procedural synthesizer (`backend/audio_scoring_engine.py`).
  - 6 soundtrack presets: *Cinematic Epic*, *Noir Melancholy*, *Synthwave Thriller*, *Orchestral Drama*, *Horror Drone*, *Tactical Action*.
  - 5 foley SFX presets: *Thunderstorm*, *Gunshot Reverb*, *Footsteps*, *Iron Door Creak*, *Cinematic Braam*.
- **Director Pitch & Presentation Mode (Enhancement A):**
  - Fullscreen theater mode (`frontend/src/components/PresentationMode.tsx`).
  - Keyboard navigation (`Space`, `Arrows`, `F` fullscreen, `N` notes, `Esc` exit).
  - Bottom scene thumbnail scrubber bar.

### 🛠️ Launchers & Developer Tooling
- Added `start_storyboard.bat` one-click desktop launcher for Windows.
- Added `start_storyboard.ps1` PowerShell desktop launcher.
- Added `run_tests.bat` complete test runner.

---

## [2.0.0] — 2026-08-14 — Master Presentation Export Suite & Casting

### Added
- **16:9 Landscape PDF Presentation Deck:** Full-bleed cinematic slide deck with shot types, camera framing, director notes, and intensity indicators.
- **Full ZIP Frame Archive:** Bulk exporter packaging all rendered frames into `/frames/` with CSV metadata index.
- **Projects Hub Dashboard:** Central workspace managing saved projects, telemetry counters, script formats, and one-click actions.
- **Voice Audition Player:** Interactive HTML5 audio player supporting 6 vocal profiles (`alloy`, `echo`, `fable`, `onyx`, `nova`, `shimmer`).
- **Injected Character Look-Books:** Visual consistency prompts injected into frame generation pipeline.

### Fixed
- Standardized canonical `ImageGenerationError` across all AI providers.
- Added missing logger imports in `local_provider.py`.
- Fixed intensity score calculation in gallery UI (`Math.round(score * 10)%`).

---

## [1.0.0] — 2026-08-10 — Initial Release

### Added
- Core multi-format screenplay ingestion (`.fdx`, `.fountain`, `.docx`, `.pdf`, `.txt`).
- 16-Style Master Visual Style Vault (Oscar Prestige, Cyberpunk, Nordic Noir, Vintage Noir, Anime, etc.).
- Multi-provider AI generation engine (OpenAI DALL-E, Google Imagen, Anthropic Claude, Groq, Local SD).
- SQLite database persistence with automated schema migrations.
- React/TypeScript/Tailwind/Vite frontend UI.
