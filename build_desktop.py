#!/usr/bin/env python3
"""
CineMatrix Studio — Production Desktop Build & Distribution Pipeline
Packages CineMatrix Studio into a standalone desktop application release.
Author: Kirk LaSalle & Antigravity AI
"""

import sys
import os
import re
import subprocess
import shutil
import json
import time
import hashlib
import zipfile
from datetime import datetime, timezone

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIR = os.path.join(ROOT_DIR, "frontend")
FRONTEND_DIST = os.path.join(FRONTEND_DIR, "dist")
BACKEND_DIR = os.path.join(ROOT_DIR, "backend")
DIST_RELEASE_DIR = os.path.join(ROOT_DIR, "dist_release")
RELEASE_ARCHIVE = os.path.join(ROOT_DIR, "CineMatrix-Studio.zip")
SOURCE_DATE_EPOCH_DEFAULT = 315532800
EXCLUDED_BACKEND_DIRS = {"__pycache__", ".pytest_cache", "logs", "tests", "test_scripts"}
EXCLUDED_BACKEND_SUFFIXES = {".db", ".sqlite", ".sqlite3", ".log", ".pyc", ".key"}


def read_app_version() -> str:
    """Single-source the release version from backend/main.py's APP_VERSION."""
    main_py = os.path.join(BACKEND_DIR, "main.py")
    with open(main_py, "r", encoding="utf-8") as handle:
        match = re.search(r'^APP_VERSION\s*=\s*["\']([^"\']+)["\']', handle.read(), re.MULTILINE)
    if not match:
        raise RuntimeError("APP_VERSION not found in backend/main.py")
    return match.group(1)


def source_date_epoch() -> int:
    """Return the deterministic timestamp used in release metadata and ZIP entries."""
    raw_epoch = os.environ.get("SOURCE_DATE_EPOCH", str(SOURCE_DATE_EPOCH_DEFAULT))
    try:
        epoch = int(raw_epoch)
    except ValueError as exc:
        raise ValueError("SOURCE_DATE_EPOCH must be an integer Unix timestamp") from exc
    if epoch < 0:
        raise ValueError("SOURCE_DATE_EPOCH cannot be negative")
    try:
        timestamp = datetime.fromtimestamp(epoch, timezone.utc)
    except (OSError, OverflowError, ValueError) as exc:
        raise ValueError("SOURCE_DATE_EPOCH is outside the supported timestamp range") from exc
    if timestamp.year > 2107:
        raise ValueError("SOURCE_DATE_EPOCH cannot be later than 2107 for ZIP compatibility")
    return epoch


def create_reproducible_archive(source_dir: str, archive_path: str) -> str:
    """Create a stable ZIP from file contents, independent of filesystem order and mtimes."""
    if not os.path.isdir(source_dir):
        raise FileNotFoundError(f"Release directory not found: {source_dir}")

    timestamp = datetime.fromtimestamp(source_date_epoch(), timezone.utc)
    zip_datetime = (
        max(timestamp.year, 1980),
        timestamp.month if timestamp.year >= 1980 else 1,
        timestamp.day if timestamp.year >= 1980 else 1,
        timestamp.hour if timestamp.year >= 1980 else 0,
        timestamp.minute if timestamp.year >= 1980 else 0,
        timestamp.second - timestamp.second % 2 if timestamp.year >= 1980 else 0,
    )
    temporary_path = archive_path + ".tmp"
    try:
        with zipfile.ZipFile(
            temporary_path,
            "w",
            compression=zipfile.ZIP_DEFLATED,
            compresslevel=9,
        ) as archive:
            file_paths = []
            for directory, subdirectories, filenames in os.walk(source_dir):
                subdirectories.sort()
                for filename in sorted(filenames):
                    source_path = os.path.join(directory, filename)
                    if os.path.islink(source_path):
                        continue
                    file_paths.append(source_path)
            for source_path in sorted(
                file_paths,
                key=lambda path: os.path.relpath(path, source_dir).replace(os.sep, "/"),
            ):
                relative_path = os.path.relpath(source_path, source_dir).replace(os.sep, "/")
                entry = zipfile.ZipInfo(relative_path, date_time=zip_datetime)
                entry.create_system = 3
                entry.external_attr = (0o100644 & 0xFFFF) << 16
                entry.compress_type = zipfile.ZIP_DEFLATED
                with open(source_path, "rb") as source_file:
                    archive.writestr(entry, source_file.read(), compresslevel=9)
        os.replace(temporary_path, archive_path)
    finally:
        if os.path.exists(temporary_path):
            os.remove(temporary_path)
    return archive_path


def write_sha256_sidecar(archive_path: str) -> str:
    """Write a standard SHA-256 checksum file for a release archive."""
    digest = hashlib.sha256()
    with open(archive_path, "rb") as archive_file:
        for chunk in iter(lambda: archive_file.read(1024 * 1024), b""):
            digest.update(chunk)
    sidecar_path = archive_path + ".sha256"
    with open(sidecar_path, "w", encoding="ascii", newline="\n") as sidecar:
        sidecar.write(f"{digest.hexdigest()}  {os.path.basename(archive_path)}\n")
    return sidecar_path


def backend_copy_ignore(directory: str, entries: list[str]) -> set[str]:
    """Exclude development data and user-generated state from release bundles."""
    relative_dir = os.path.relpath(directory, BACKEND_DIR)
    relative_parts = set(relative_dir.split(os.sep))
    ignore = {
        entry
        for entry in entries
        if entry in EXCLUDED_BACKEND_DIRS
        or os.path.splitext(entry)[1].lower() in EXCLUDED_BACKEND_SUFFIXES
        or entry == ".env"
    }
    if "static" in relative_parts and relative_parts.intersection({"audio", "videos"}):
        ignore.update(entry for entry in entries if entry != ".gitkeep")
    return ignore


def log(step: str, msg: str):
    print(f"\n[BUILD {step}] {msg}")

def check_environment():
    log("1/4", "Checking build prerequisites...")
    # Check Python
    print(f"  • Python: {sys.version.split()[0]}")
    # Check Node / npm
    npm_cmd = shutil.which("npm.cmd") or shutil.which("npm")
    if not npm_cmd:
        print("  ✖ Error: npm not found in system PATH.")
        sys.exit(1)
    npm_ver = subprocess.check_output([npm_cmd, "--version"], text=True).strip()
    print(f"  • npm:    {npm_ver}")
    print("  ✔ Prerequisites satisfied.")

def build_frontend():
    log("2/4", "Compiling React 18 / Vite production bundle...")
    npm_cmd = shutil.which("npm.cmd") or shutil.which("npm")
    cmd = [npm_cmd, "run", "build"]
    p = subprocess.run(cmd, cwd=FRONTEND_DIR, text=True)
    if p.returncode != 0:
        print("  ✖ Error: Frontend build failed.")
        sys.exit(1)
    
    if not os.path.exists(os.path.join(FRONTEND_DIST, "index.html")):
        print("  ✖ Error: frontend/dist/index.html not found after build.")
        sys.exit(1)
    
    dist_size = sum(
        os.path.getsize(os.path.join(dirpath, filename))
        for dirpath, _, filenames in os.walk(FRONTEND_DIST)
        for filename in filenames
    )
    print(f"  ✔ Frontend production bundle compiled ({dist_size / 1024:.1f} KB).")

def verify_backend_integrity():
    log("3/4", "Verifying backend dependencies and schemas...")
    cmd = [sys.executable, "-c", "import fastapi, uvicorn, pydantic, sqlite3; print('  ✔ Backend core libraries verified.')"]
    p = subprocess.run(cmd, cwd=BACKEND_DIR)
    if p.returncode != 0:
        print("  ✖ Warning: Backend verification returned non-zero code.")

def assemble_release_package():
    log("4/4", "Assembling desktop distribution bundle in dist_release/...")
    if os.path.exists(DIST_RELEASE_DIR):
        shutil.rmtree(DIST_RELEASE_DIR)
    os.makedirs(DIST_RELEASE_DIR, exist_ok=True)

    # 1. Copy Frontend Dist
    target_frontend = os.path.join(DIST_RELEASE_DIR, "frontend_dist")
    shutil.copytree(FRONTEND_DIST, target_frontend)

    # 2. Copy Backend Core (excluding pycache and large logs)
    target_backend = os.path.join(DIST_RELEASE_DIR, "backend")
    shutil.copytree(
        BACKEND_DIR,
        target_backend,
        ignore=backend_copy_ignore,
    )

    # 2b. Copy Sample Scripts Library (docs/examples/) so all 27 catalog entries load offline
    source_examples = os.path.join(ROOT_DIR, "docs", "examples")
    target_examples = os.path.join(DIST_RELEASE_DIR, "docs", "examples")
    if not os.path.isdir(source_examples):
        raise RuntimeError(f"Required sample script library missing: {source_examples}")
    shutil.copytree(source_examples, target_examples)

    # 3. Copy Launchers and Documentation
    shutil.copy2(os.path.join(ROOT_DIR, "desktop_launcher.py"), DIST_RELEASE_DIR)
    shutil.copy2(os.path.join(ROOT_DIR, "start_cinematrix.bat"), DIST_RELEASE_DIR)
    shutil.copy2(os.path.join(ROOT_DIR, "start_cinematrix.sh"), DIST_RELEASE_DIR)
    if os.path.exists(os.path.join(ROOT_DIR, "SCREENWRITER_ONBOARDING_GUIDE.md")):
        shutil.copy2(os.path.join(ROOT_DIR, "SCREENWRITER_ONBOARDING_GUIDE.md"), DIST_RELEASE_DIR)

    # 4. Write manifest
    manifest = {
        "product_name": "CineMatrix Studio",
        "version": read_app_version(),
        "channel": "Early Adopter Creator Desktop Release",
        "source_date_epoch": source_date_epoch(),
        "founder": "Kirk LaSalle",
        "nle_standards": ["Avid Media Composer", "Adobe Premiere Pro", "DaVinci Resolve"],
        "governance": "Kirk LaSalle Permanent Active Directives"
    }
    with open(os.path.join(DIST_RELEASE_DIR, "version_manifest.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(manifest, f, indent=2, sort_keys=True)
        f.write("\n")

    print(f"  ✔ Release package assembled successfully at: {DIST_RELEASE_DIR}")


def main():
    print("=" * 70)
    print("       CINEMATRIX STUDIO — DESKTOP PRODUCTION BUNDLE BUILDER")
    print("=" * 70)
    start_time = time.time()
    check_environment()
    build_frontend()
    verify_backend_integrity()
    assemble_release_package()
    create_reproducible_archive(DIST_RELEASE_DIR, RELEASE_ARCHIVE)
    checksum_path = write_sha256_sidecar(RELEASE_ARCHIVE)
    duration = time.time() - start_time
    print()
    print("=" * 70)
    print(f"BUILD COMPLETE: CineMatrix Studio v{read_app_version()} packaged in {duration:.1f}s!")
    print(f"  Archive: {RELEASE_ARCHIVE}")
    print(f"  SHA-256: {checksum_path}")
    print("=" * 70)

if __name__ == "__main__":
    main()
