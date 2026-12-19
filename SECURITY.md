# Security Policy

## Supported Versions

| Version | Supported          |
| ------- | ------------------ |
| 3.4.x   | :white_check_mark: |
| 3.3.x   | :white_check_mark: |
| 3.2.x   | :warning: Contains a known arbitrary file read (fixed in 3.3.0) — upgrade immediately |
| < 3.2.0 | :x:                |

## Deployment Security Model

CineMatrix is a **local-first desktop studio**. It ships with no multi-user authentication layer and is designed to be reached only over the loopback interface (`127.0.0.1`).

- **Loopback-only binding.** All supported entry points (`desktop_launcher.py`, `start_cinematrix.bat`, `start_production.bat`, `run_app.bat`, and `python backend/main.py`) bind exclusively to `127.0.0.1:8000`. Never expose the unauthenticated API to a LAN or public interface; `POST /system/shutdown` terminates the server for any caller that can reach it.
- **Host and mutation protection.** `TrustedHostMiddleware` validates Host headers (configurable with `CINEMATRIX_ALLOWED_HOSTS`). Mutating requests with a browser origin/referer require the per-process `X-CineMatrix-Token`; the frontend obtains and refreshes this token through `apiFetch`.
- **Explicit loopback CORS.** CORS is restricted strictly to the explicit local frontend origins (`http://localhost:5173`, `http://127.0.0.1:5173`, `5174`, `3000`) — wildcard loopback ports are disallowed.
- **Fail-closed credential encryption & isolation.** Provider API keys are encrypted at rest using Fernet (`AES-128-CBC + HMAC-SHA256`) with 600,000-iteration PBKDF2-HMAC-SHA256 (`enc:v2:`). When `STORYBOARD_SECRET_KEY` is unset, CineMatrix automatically generates a per-install 48-byte random secret stored in a local keyfile (`.cinematrix.key`). Encryption failures fail closed (never falling back to plaintext). Persisted keys are never attached when a request overrides `base_url` to a different host, are cleared on provider switch, and are never stored in root React state or copied to the clipboard.
- **Privacy-first local image fallback.** Cloud image fallback (`Pollinations.ai`) is **off by default** and requires explicit opt-in (`allow_cloud_image_fallback`) in Provider Configuration. When disabled, image failures render an offline local placeholder PNG/SVG so no scene text leaves the machine.
- **Upload, XML, SSRF & path-containment hardening.** Script uploads are capped at 20 MB; ZIP-based archives (`.cbz`, `.epub`, `.docx`) enforce entry-count (500) and uncompressed-size (50 MB total / 10 MB per member) budgets; XML parsers reject `<!DOCTYPE` and `<!ENTITY` declarations; `/providers/local/models` requires loopback URLs; media exporters confine local file reads strictly to `STATIC_DIR` and block private/loopback/metadata SSRF URLs; animatic motion presets are allow-listed and output paths are confined to `VIDEO_DIR`.
- **Bounded requests and knowledge provenance.** Story Doctor chat and rewrite instructions have explicit size limits; knowledge submissions are token-protected, labeled `User Submitted`, and capped at confidence 0.7. Greenlight ZIP exports are written to a temporary file and streamed with cleanup rather than buffered entirely in memory.
- **Sanitized error responses.** Unhandled server exceptions return a generic error envelope with a correlation `error_id`; full stack traces are written to local logs only.
- **Permissive licensing.** All runtime backend dependencies are permissively licensed (MIT, Apache-2.0, BSD); AGPL-3.0 `PyMuPDF` was removed in favor of `pypdf` and `pdfplumber`.

Current security audit evidence and remaining items are tracked in [docs/AUDIT_2026-11-25.md](docs/AUDIT_2026-11-25.md) and [docs/STATUS.md](docs/STATUS.md).

## Reporting a Vulnerability

We take the security of CineMatrix seriously. If you discover a security vulnerability, please do NOT create a public issue.

Instead, please report security issues responsibly:
1. Open a **Private Security Advisory** directly on GitHub under the repository's [Security Advisories tab](https://github.com/kirklasalle/CineMatrix/security/advisories/new).
2. Include a detailed description of the vulnerability, affected components, and steps to reproduce.

### Our Commitment
- We will acknowledge receipt of your vulnerability report within 48 hours.
- We will provide a regular status update until the vulnerability is resolved and patched in a new release.

## Video Codec & FFmpeg Licensing Note (SEC-06)
CineMatrix uses `imageio-ffmpeg==0.8.2` installed directly by the user via `pip` for browser-universal H.264 (`libx264`) encoding and AAC audio muxing. The bundled FFmpeg binary includes GPL-licensed `libx264`; CineMatrix does **not** redistribute FFmpeg binaries inside its source repository or release bundles. If you package a standalone virtualenv containing `imageio-ffmpeg`, ensure compliance with the GPL terms for `libx264`.
