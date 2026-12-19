# CineMatrix Studio — Project Status

**Document owner:** Kirk LaSalle
**Last updated:** 2026-12-19
**Current version:** 3.4.0
**Release channel:** Early Adopter Creator Desktop Release
**Overall state:** 🟡 **Phase 12 complete; Phase 13 primary-view accessibility review and quality gates complete; Phase 14 packaging and keyless-signing workflows implemented.** Hosted verification is blocked because GitHub reports the account is locked for a billing issue; further component decomposition and modal/transient-state accessibility checks remain.

> This is the single source of truth for "where is CineMatrix right now?".
> Latest evidence: [Due-Diligence Audit #3, 2026-12-19](./AUDIT_2026-12-19.md). Prior audits: [AUDIT_2026-11-25.md](./AUDIT_2026-11-25.md), [AUDIT_2026-10-16.md](./AUDIT_2026-10-16.md), [AUDIT_2026-10-14.md](./AUDIT_2026-10-14.md). Forward plan: [ROADMAP.md](./ROADMAP.md).

---

## 1. At a Glance

| | |
| --- | --- |
| **Version** | 3.4.0 |
| **Previous version** | 3.3.0 |
| **Repository** | [`kirklasalle/CineMatrix`](https://github.com/kirklasalle/CineMatrix) |
| **Backend** | FastAPI 0.139 · Python 3.14 (CI: 3.12) · 74 REST endpoints |
| **Frontend** | React 18 · TypeScript 5.2 (strict) · Vite 8.4.4 · Tailwind 3 |
| **Tests** | **199 backend passing** (`pytest`) · **4 frontend unit tests passing** · **6 Playwright browser tests passing** · 0 failing |
| **Build** | ✅ Typecheck and Vite production build · ✅ `build_desktop.py` bundle with 27 examples · ✅ repeated archive hash is stable |
| **Lint** | ✅ `lint:strict` passes with 0 warnings |
| **Dependency audit** | ✅ `npm audit` reports 0 vulnerabilities |
| **Licensing** | ✅ 100% permissive runtime dependencies (AGPL-3.0 `PyMuPDF` & unused `chromadb` removed) |
| **Audit Remediation** | **Phase 0–2 findings verified; Phase 3 UX items remain open** (see [AUDIT_2026-12-19.md](./AUDIT_2026-12-19.md)) |

---

## 2. Health Dashboard

| Area | Status | Notes |
| --- | --- | --- |
| Install from clean checkout | 🟢 Healthy | Lean permissive dependency set (`pypdf`/`pdfplumber`, no `PyMuPDF`, no `chromadb`) |
| Backend boot & governance | 🟢 Healthy | Pinned SHA-256 governance integrity verification halts on tampering; rotating logs |
| Security & trust boundaries | 🟢 Hardened | Loopback-only binds, `TrustedHostMiddleware`, explicit CORS, mutation session tokens, bounded sensitive inputs, fail-closed `enc:v2:` crypto, `base_url` key-merge guard, SSRF/static-dir guards, ZIP/XML limits, opt-in cloud fallback |
| Backend test suite | 🟢 Healthy | 199/199 passing (2 dependency deprecation warnings) |
| Frontend build & typecheck | 🟢 Healthy | Strict TypeScript, clean Vite production build, API keys redacted from App state/debug |
| Frontend quality | 🟢 Primary views audited | 4 Vitest tests, 6 Playwright tests, zero-warning strict lint; 14 axe page-state scans across all primary views/project workflows report no WCAG 2/2.1 A/AA violations |
| Desktop release bundle | 🟢 Healthy | Ships all 27 examples; clean Windows bundle smoke passes; reproducible `CineMatrix-Studio.zip` and SHA-256 sidecar generated |
| Cross-studio workflows | 🟢 Verified | Streaming persists `Scene` & `Character`; Table Read preserves dialogue cues; `.cbz` & Graphic Novel PDF embed images; batch master reel compiles cleanly without temp file leaks |
| Performance under load | 🟢 Improved | Blocking PDF/ZIP/CBZ/MP4/Audio/Upload endpoints offloaded via `asyncio.to_thread`; vectorized NumPy audio DSP; SQLite WAL mode |
| Frontend test coverage | 🟢 Active | 4 unit tests plus 6 Playwright tests covering all primary navigation views, project-backed studios, upload, retry/error recovery, and project-card actions |
| Cross-platform support | ⚠ Blocked externally | Workflow `50533103866` could not start runners due to a GitHub account billing lock; rerun after account access is restored |
| Artifact signing | ⚠ Blocked externally | Sigstore keyless signing is configured without persistent credentials; signing job was skipped because platform runners could not start |

---

## 3. Implemented Capability Inventory

### Creative studios (6)
1. **Storyboard Gallery** — auto image generation, offline local placeholder fallback (Pollinations.ai opt-in), camera/lighting spec bar, batch render, lightbox, SSE streaming.
2. **24 FPS Animatics Studio** — local OpenCV sub-pixel Ken Burns motion (aspect-ratio-preserving cover crop), 6 allow-listed presets, leak-free master MP4 reel compiler.
3. **AI Story Doctor** — Blake Snyder 15-beat classifier, narrative tension curve, executive coverage, interactive chat.
4. **Virtual Table Read Studio** — lossless dialogue cue extraction across Fountain/FDX/Screenplay, synchronized teleprompter (~150 WPM), 6-voice OpenAI TTS auditioning (gated to OpenAI config).
5. **Character & Casting Library** — 12 foundational archetypes (18,432 taxonomy combinations), voice assignment, visual-consistency prompt injection, look-book PDF export.
6. **Graphic Novel Studio** — multi-panel layout engine, embedded artwork in UI & CMYK-styled print PDF, real image `.cbz` round-trip export.

### Supporting views (3)
7. **Projects Hub** · 8. **Example Scripts Hub** (27 scripts, bundled in desktop releases) · 9. **Provider Configuration** (with explicit Cloud Image Fallback opt-in toggle)

---

## 4. Known Remaining Limitations

1. **Loopback desktop security model.** CineMatrix is a single-user local studio without multi-user auth. Never expose port 8000 beyond `127.0.0.1`.
2. **Frontend follow-up (Phase 13).** All seven navigation destinations and key project-backed workflows have passed 14 automated WCAG 2/2.1 A/AA axe scans. Further decomposition and checks for remaining modal/transient UI states remain; automated scans are not a formal conformance certification.
3. **Release verification (Phase 14).** The Windows/macOS/Linux matrix and keyless signature verification are configured in CI. Run `50533103866` failed before any job started due to GitHub's account billing lock; rerun the workflow after resolving that account issue.
4. **GPU scheduling.** Deferred; the current runtime has no local GPU inference workload to coordinate.
5. **RAR `.cbr` archives.** `.cbr` uploads return a clear `400` error requesting `.cbz` (ZIP) repackaging rather than bundling proprietary/unrar binaries.

---

## 5. Verification Commands

```powershell
# Backend — full regression suite
.\.venv\Scripts\python.exe -m pytest backend/tests/ -q

# Frontend — lint, types, unit/browser tests, production bundle
cd frontend
npm run lint:strict
npm run typecheck
npm run test
npm run test:browser
npm run build

# Reproducible unsigned desktop package + SHA-256 sidecar
$env:SOURCE_DATE_EPOCH = "315532800"
.\.venv\Scripts\python.exe build_desktop.py
```
