# CineMatrix — Screenplay Pre-Visualization & Directing Studio

<div align="center">

![CineMatrix Studio Workspace](docs/images/storyboard_hero_banner.jpg)

[![FastAPI](https://img.shields.io/badge/Backend-FastAPI%200.111-009688.svg?style=for-the-badge&logo=fastapi)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/Frontend-React%2018%20%7C%20TypeScript-61DAFB.svg?style=for-the-badge&logo=react)](https://react.dev)
[![Vite](https://img.shields.io/badge/Bundler-Vite%205-646CFF.svg?style=for-the-badge&logo=vite)](https://vitejs.dev)
[![OpenCV](https://img.shields.io/badge/Video%20Engine-OpenCV%2024%20FPS-5C3EE8.svg?style=for-the-badge&logo=opencv)](https://opencv.org)
[![Tests](https://img.shields.io/badge/Unit%20Tests-155%20Passed-brightgreen.svg?style=for-the-badge&logo=pytest)](run_tests.bat)
[![Status](https://img.shields.io/badge/Status-v3.3.0%20Hardened%20Beta-blue.svg?style=for-the-badge)](docs/STATUS.md)

<p align="center">
  <b>An open-source desktop studio for screenwriters, directors, and artists.</b><br/>
  <i>Convert standard screenplays into visual storyboards, 24 FPS animatics, structural beat sheets, and multi-voice table reads.</i>
</p>

[Quick Start](#-quick-start) • [Studio Modules](#-the-8-studio-modules) • [System Architecture](#-system-architecture) • [Sample Scripts](#-the-27-sample-script-library) • [Styles & Genres](#-styles--genre-presets) • [Testing](#-testing--verification) • [Status](docs/STATUS.md)

</div>

---

## 📖 Overview

**CineMatrix** is a local-first pre-visualization and storytelling studio. It reads standard screenplays, stage plays, and literary documents across multiple formats (`.fdx`, `.fountain`, `.docx`, `.pdf`, `.epub`, `.cbz`), breaking scenes down into:

- **16:9 Storyboard Frames** with cinematography camera and lighting notes.
- **24 FPS Camera Motion Animatics** with camera moves (dolly, pan, handheld, slow-mo drift).
- **Blake Snyder 15-Beat Screenplay Coverage** with scene-by-scene narrative tension pacing.
- **Synchronized Virtual Table Reads** with multi-character teleprompter highlighting.
- **Graphic Novel & Comic Book Layouts** with geometric speech balloon placement and 300 DPI print export.
- **Procedural Cinematic Scoring & Foley** generating mood audio stems.
- **Production Export Decks** (16:9 PDF Keynote Decks, Shot List CSVs, ZIPs, Fountain, and Master MP4 Reels).

---

## 📐 System Architecture

CineMatrix is built with a FastAPI Python backend and a React/TypeScript frontend.

<div align="center">

![CineMatrix Architecture Overview](docs/images/storyboard_architecture_flow.jpg)

</div>

### How It Works

1. **Script Ingestion**: Ingests screenplay files and extracts scenes, headings, actions, character dialogue, and emotional tone.
2. **Analysis & Framing**: Evaluates scene intensity, recommends camera focal lengths, shot types, and lighting styles based on the genre.
3. **Visual & Motion Synthesis**: Synthesizes 16:9 visual frames and applies 24 FPS sub-pixel camera motion transforms locally via OpenCV.
4. **Export Engine**: Packages everything into PDF presentation decks, production shot lists, and stitched MP4 video reels.

---

## 🎬 The 8 Studio Modules

<div align="center">

![CineMatrix 8 Studio Modules](docs/images/storyboard_engines_suite.jpg)

</div>

> These are the eight **capability modules**. In the running app they are reached through **nine navigable destinations** — six creative studios plus the Projects Hub, Example Scripts Hub, and Provider Configuration — switchable with the `1`–`9` NLE keyboard shortcuts (see [docs/USER_GUIDE.md](docs/USER_GUIDE.md) §2). Audio Scoring and the Master Export Suite are surfaced inside the Storyboard Gallery rather than as separate destinations.

### 1. Storyboard Gallery

- **Auto Image Generation**: Visual frames are generated and displayed during script analysis.
- **Camera & Lighting Specifications**: Clear, non-overlapping indicators for **Shot Type** (Close-up, Wide Shot, Over-the-Shoulder), **Camera Motion** (Dolly, Pan, Handheld), **Lens** (35mm Anamorphic, 50mm Prime), **Lighting**, and **Director's Notes**.
- **Batch Actions**: One-click actions to render all frames or animate all scenes.
- **Lightbox**: Fullscreen image inspection for examining shot details.

### 2. 24 FPS Video Animatics

- **Local Motion Engine**: Uses OpenCV to create smooth 24 FPS video clips (`.mp4`) directly on your machine.
- **6 Camera Presets**: *Dolly In*, *Dolly Out*, *Pan Left*, *Pan Right*, *Handheld Shake*, and *Slow-Mo Drift*.
- **Master Reel Compiler**: Stitches all scene animatics into a single master video reel.

### 3. Story Doctor (15-Beat Sheet)

- **Beat Classification**: Maps scenes against Blake Snyder's 15 story milestones (*Opening Image, Catalyst, Break into Two, Midpoint, All is Lost, Climax, Final Image*).
- **Tension Curve**: Visual graph tracking narrative pacing and dramatic intensity across acts.
- **Coverage Summary**: Summary breakdown of logline, act summaries, and pacing observations.

### 4. Character Consistency Library

- **Character Taxonomy**: Profiles characters by archetype, visual traits, and wardrobe.
- **Prompt Injection**: Automatically maintains character appearance details across generated frames.
- **Model Sheets**: Prompts for 4-angle character turnarounds and 6-expression facial matrices.

### 5. Virtual Table Read

- **Synchronized Teleprompter**: Auto-scrolling prompter that tracks dialogue line by line.
- **Voice Profiles**: Audition dialogue lines across 6 text-to-speech voice profiles.
- **Natural Cadence**: Speech timing model with realistic conversational pauses.

### 6. Graphic Novel Studio

- **Panel Layouts**: Supports 1-Splash, 2-Cinematic, 3-Strip, 4-Quadrant, 6-Grid Manga, 9-Panel, and Webtoon scroll layouts.
- **Balloon Placement**: Dynamic speech balloon and caption box positioning.
- **Print Ready**: Exports 300 DPI CMYK-ready print PDF files and `.cbz` comic packages.

### 7. Audio Scoring & Foley

- **Procedural Synthesizer**: Generates 16-bit 44.1kHz stereo audio stems for background atmosphere.
- **Mood Presets**: *Cinematic Epic*, *Noir Melancholy*, *Synthwave*, *Orchestral Drama*, *Horror Drone*, *Tactical Action*.
- **Foley SFX**: Ambient generators for thunderstorm, footsteps, gunshots, and dramatic impacts.

### 8. Master Export Suite

- **16:9 PDF Deck**: Presentation slide deck with camera framing and director notes.
- **Shot List CSV**: Direct export for production planning and shot tracking.
- **Full ZIP Archive**: High-resolution image package with manifest.
- **Fountain Screenplay**: Industry-standard script export.

---

## 📚 The 27 Sample Script Library

CineMatrix includes **27 sample screenplays** in [`docs/examples/`](docs/examples/), accessible in the **Example Scripts Hub** in the UI.

| Category | Scripts Included | Formats / Topics Covered |
| --- | --- | --- |
| **Universal Formats** (9) | 01–09 | `.fdx` (Final Draft), `.fountain`, `.docx`, `.pdf`, `.cbz`, `.epub`, AV `.txt`, Stage Play `.txt`, Standard `.txt` |
| **Engine Showcases** (6) | 10–15 | 15-Beat Sheet, Multi-Voice Table Read, Chase Animatic, Manga Layouts, Audio Score, Character Look-Book |
| **Genres & Styles** (9) | 16–24 | Cyberpunk Neo-Noir, Historical Drama, Psychological Horror, Action, Comedy, Romance, Doc, Anime, Western |
| **Duration Tiers** (3) | 25–27 | 1-Minute Micro Scene, 5-Minute Short Film, 15-Minute Feature Act One |

---

## 🎨 Styles & Genre Presets

### 16 Visual Art Styles

- **Oscar-Level Prestige**: Lubezki natural light, Deakins master control, 35mm film craft.
- **Classic Pencil & Charcoal**: Loose gestural pencil work, cross-hatching, traditional boards.
- **Film Noir Expressionist**: High-contrast B&W, chiaroscuro, venetian blind shadows.
- **Comic Book Ink**: Bold ink lines, Ben-Day dots, dynamic graphic novel energy.
- **Anime Cinematic**: Miyazaki painterly warmth meets Kon psychological depth.
- **European Graphic Novel**: Moebius *ligne claire* architectural precision.
- **Neo-Noir / Cyberpunk Neon**: Blade Runner wet streets, volumetric neon lighting.
- **Manga / Kinetic Ink**: Speed lines, impact frames, Otomo precision.
- *Also includes: Pixar / DreamWorks Pre-vis, Concept Art / Syd Mead, Golden Age Painted Realism, Wes Anderson Symmetry, Dogme / Naturalist, Expressionist Horror, Golden Age Hollywood, and Wong Kar-wai Impressionist.*

---

## 🚀 Quick Start

### Requirements

- **Python 3.12–3.14** (verified on 3.14)
- **Node.js 18+** & **npm** (development checkouts only; standalone `dist_release/` bundles need Python only)
- **Git**

### 1-Click Desktop Launch (Windows)

Double-click [`start_cinematrix.bat`](start_cinematrix.bat) or run in PowerShell:

```powershell
.\start_cinematrix.bat
```

This creates/updates a private `.venv`, launches the FastAPI backend on `http://127.0.0.1:8000`, serves the interface on `http://127.0.0.1:5173` (or Vite dev server on `http://localhost:5173` in a source checkout), and opens CineMatrix Studio in standalone desktop app mode.

### Manual Launch

**Backend:**

```bash
cd backend
python -m pip install -r requirements.txt
python main.py
```

**Frontend:**

```bash
cd frontend
npm install
npm run dev
```

> ⚠️ **Local-first by design.** CineMatrix ships with no authentication and must only be reached over the loopback interface. See [SECURITY.md](SECURITY.md) before changing the bind address.

---

## 🧪 Testing & Verification

Run the test suite:

```bash
run_tests.bat
```

Or run directly:

```bash
# Install runtime + test dependencies
python -m pip install -r backend/requirements-dev.txt

# Run backend test suite (isolated temp DB/media + network-blocked)
python -m pytest backend/tests/ -v

# Validate the frontend
cd frontend
npm run lint        # ESLint
npm run typecheck   # tsc --noEmit (strict)
npm run build       # Vite production bundle
```

---

## 📊 Project Status & Documentation

| Document | Purpose |
| --- | --- |
| [docs/STATUS.md](docs/STATUS.md) | Current health, what works today, known limitations |
| [docs/AUDIT_2026-11-25.md](docs/AUDIT_2026-11-25.md) | Principal-Engineer due-diligence audit & remediation ledger |
| [docs/AUDIT_2026-10-16.md](docs/AUDIT_2026-10-16.md) | Earlier continued-development audit |
| [docs/AUDIT_2026-10-14.md](docs/AUDIT_2026-10-14.md) | Initial v3.3.0 audit |
| [docs/ROADMAP.md](docs/ROADMAP.md) | Remediation phases and the forward product plan |
| [docs/CHANGELOG.md](docs/CHANGELOG.md) | Release history |
| [docs/API_REFERENCE.md](docs/API_REFERENCE.md) | All 60 REST endpoints |
| [docs/USER_GUIDE.md](docs/USER_GUIDE.md) | End-user walkthrough |
| [docs/DEVELOPER_GUIDE.md](docs/DEVELOPER_GUIDE.md) | Architecture and contributor setup |

---

## 📄 License & Credits

Created by **Kirk LaSalle**. Released under the [MIT License](LICENSE).
Built for screenwriters, filmmakers, animators, and visual storytellers.
