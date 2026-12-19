# CineMatrix Studio — Project Status

**Document owner:** Kirk LaSalle
**Last updated:** 2026-12-19
**Current version:** 3.4.0 (Phases 0–1 complete — Phase 2 in progress)
**Release channel:** Early Adopter Creator Desktop Release
**Overall state:** 🟡 **Phases 0–1 Remediated** — Phase 0 data-integrity, scored-reel, knowledge-base, and beat-evaluation fixes are shipped. Phase 1 host validation, mutation-token protection, bounded inputs, streamed exports, knowledge provenance, and dependency/licensing updates are verified. Phase 2 jobs, architecture, and reference consistency remain in progress; Phase 3 UI/UX work is queued.

> This is the single source of truth for "where is CineMatrix right now?".
> Latest evidence: [Due-Diligence Audit #3, 2026-12-19](./AUDIT_2026-12-19.md). Prior audits: [AUDIT_2026-11-25.md](./AUDIT_2026-11-25.md), [AUDIT_2026-10-16.md](./AUDIT_2026-10-16.md), [AUDIT_2026-10-14.md](./AUDIT_2026-10-14.md). Forward plan: [ROADMAP.md](./ROADMAP.md).

---

## 1. At a Glance

| | |
| --- | --- |
| **Version** | 3.4.0 |
| **Previous version** | 3.2.0 (2026-08-14) |
| **Repository** | [`kirklasalle/CineMatrix`](https://github.com/kirklasalle/CineMatrix) |
| **Backend** | FastAPI 0.139 · Python 3.14 (CI: 3.12) · 60 REST endpoints (65 total routes) |
| **Frontend** | React 18 · TypeScript 5.2 (strict) · Vite 5.4 · Tailwind 3 |
| **Tests** | **179 backend passing** (`pytest`, isolated temp DB + network-blocked) · **4 frontend passing** (`vitest` + React Testing Library) · 0 failing |
| **Build** | ✅ `tsc --noEmit` clean · ✅ Vite production build clean · ✅ `build_desktop.py` bundle with 27 examples |
| **Lint** | ✅ Exit 0 (`71 warnings` tracked for Phase 3 zero-warning gate) |
| **Licensing** | ✅ 100% permissive runtime dependencies (AGPL-3.0 `PyMuPDF` & unused `chromadb` removed) |
| **Audit Remediation** | **Phase 0–1 findings verified; Phase 2 findings remain open** (see [AUDIT_2026-12-19.md](./AUDIT_2026-12-19.md)) |

---

## 2. Health Dashboard

| Area | Status | Notes |
| --- | --- | --- |
| Install from clean checkout | 🟢 Healthy | Lean permissive dependency set (`pypdf`/`pdfplumber`, no `PyMuPDF`, no `chromadb`) |
| Backend boot & governance | 🟢 Healthy | Pinned SHA-256 governance integrity verification halts on tampering; rotating logs |
| Security & trust boundaries | 🟢 Hardened | Loopback-only binds, `TrustedHostMiddleware`, explicit CORS, mutation session tokens, bounded sensitive inputs, fail-closed `enc:v2:` crypto, `base_url` key-merge guard, SSRF/static-dir guards, ZIP/XML limits, opt-in cloud fallback |
| Backend test suite | 🟢 Healthy & Isolated | 179/179 passing in disposable temp dir with zero outbound sockets/HTTP |
| Frontend build & typecheck | 🟢 Healthy | Strict TypeScript, clean Vite production build, API keys redacted from App state/debug |
| Desktop release bundle | 🟢 Healthy | `dist_release/` now ships all 27 `docs/examples/` files; smoke test verifies `/examples` + preview |
| Cross-studio workflows | 🟢 Verified | Streaming persists `Scene` & `Character`; Table Read preserves dialogue cues; `.cbz` & Graphic Novel PDF embed images; batch master reel compiles cleanly without temp file leaks |
| Performance under load | 🟢 Improved | Blocking PDF/ZIP/CBZ/MP4/Audio/Upload endpoints offloaded via `asyncio.to_thread`; vectorized NumPy audio DSP; SQLite WAL mode |
| Frontend test coverage | 🟢 Active | Vitest + React Testing Library suite covering `ProductionPipelineRail`, `StoryDoctorView`, and `api.ts` |
| Cross-platform support | 🟢 Cross-Platform | `desktop_launcher.py` supports Windows, macOS, and Linux browser discovery + fallback |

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
2. **Frontend automated tests & lint cleanup (Phase 13).** `tsc` and `eslint` pass with 0 errors, ~84 warnings; Vitest/Playwright browser tests are not yet installed.
3. **Dev-toolchain npm advisories.** `npm audit fix` resolved all high-severity runtime/build advisories (16 → 8). The remaining dev-only advisories (`esbuild <=0.24.2` via Vite 5, `minimatch` via `@typescript-eslint@7`) require a major Vite/ESLint upgrade tracked for Phase 13.
4. **Production job restart recovery (Phase 2).** Job IDs, progress polling, and cancellation are available; safely resuming unfinished work after a server restart remains in progress.
5. **RAR `.cbr` archives.** `.cbr` uploads return a clear `400` error requesting `.cbz` (ZIP) repackaging rather than bundling proprietary/unrar binaries.
6. **Cross-platform launcher (Phase 14).** `desktop_launcher.py` browser discovery targets Windows Edge/Chrome paths first.

---

## 5. Verification Commands

```bash
# Backend — isolated test suite (155 passed, zero network, disposable temp DB/media)
.\.venv\Scripts\python.exe -m pytest backend/tests/ -q

# Frontend — lint, strict typecheck, production bundle
cd frontend
npm run lint
npm run typecheck
npm run build

# Desktop release bundle build + verification
python build_desktop.py
```
