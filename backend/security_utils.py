"""
CineMatrix Studio — Shared Security, Validation & Resource-Budget Utilities.

Centralizes input validation, SSRF protection, archive decompression limits,
XML entity-expansion guards, CSV formula neutralization, and safe filename/path
containment across API routes, parsers, and media exporters.
"""
from __future__ import annotations

import hashlib
import ipaddress
import math
import os
import re
import socket
import urllib.parse
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Any, Optional, Tuple

# ── Archive & Upload Limits ──────────────────────────────────────────────────
MAX_ZIP_ENTRIES = 500
MAX_ZIP_MEMBER_BYTES = 10 * 1024 * 1024   # 10 MB per member
MAX_ZIP_TOTAL_BYTES = 50 * 1024 * 1024    # 50 MB total uncompressed per archive
MAX_BATCH_FRAMES = max(1, int(os.environ.get("CINEMATRIX_MAX_BATCH_FRAMES", "120")))


def stable_seed(value: str, *, modulo: int = 997) -> int:
    """Return a process-independent integer seed derived from a string value."""
    if modulo < 1:
        raise ValueError("modulo must be greater than zero")
    digest = hashlib.sha256(value.encode("utf-8")).digest()
    return int.from_bytes(digest[:8], "big") % modulo


def wrap_untrusted_xml(tag: str, text: Optional[str], max_chars: int = 8000) -> str:
    """
    Wrap untrusted screenplay/user text in explicit XML delimiters for LLM prompts
    (mitigates indirect prompt injection, SEC-03) and neutralize closing tags.
    """
    safe_tag = re.sub(r"[^a-zA-Z0-9_-]", "", tag) or "untrusted_data"
    raw = (text or "")[:max_chars]
    # Neutralize any embedded closing tag of the same name
    sanitized = re.sub(rf"</\s*{re.escape(safe_tag)}\s*>", f"[/{safe_tag}]", raw, flags=re.IGNORECASE)
    return f"<{safe_tag}>\n{sanitized}\n</{safe_tag}>"

# ── Provider Default Hosts (for credential-merge safety) ─────────────────────
DEFAULT_PROVIDER_HOSTS = {
    "openai": {"api.openai.com"},
    "anthropic": {"api.anthropic.com"},
    "google": {"generativelanguage.googleapis.com"},
    "openrouter": {"openrouter.ai"},
    "groq": {"api.groq.com"},
    "local": {"localhost", "127.0.0.1", "::1"},
}

_XML_FORBIDDEN_RE = re.compile(rb"<!\s*(DOCTYPE|ENTITY)\b", re.IGNORECASE)
_CSV_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def sanitize_filename_slug(name: Optional[str], fallback: str = "project", max_len: int = 64) -> str:
    """Return a strict header-safe slug ([a-z0-9_-]) for Content-Disposition filenames."""
    raw = (name or "").strip().lower()
    slug = re.sub(r"[^a-z0-9_-]+", "-", raw).strip("-_")
    if not slug:
        slug = re.sub(r"[^a-z0-9_-]+", "-", fallback.lower()).strip("-_") or "project"
    return slug[:max_len]


def sanitize_csv_cell(value: Any) -> Any:
    """Neutralize spreadsheet formula injection (CWE-1236) in exported CSV cells."""
    if not isinstance(value, str):
        return value
    stripped = value.lstrip(" ")
    if stripped and stripped[0] in _CSV_FORMULA_PREFIXES:
        return "'" + value
    return value


def clamp_duration(value: Any, *, min_s: float, max_s: float, default: float) -> float:
    """Parse a finite float duration and clamp it within [min_s, max_s]."""
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        return default
    if not math.isfinite(parsed):
        raise ValueError("Duration must be a finite number.")
    return max(min_s, min(max_s, parsed))


def _normalize_url_host(url: Optional[str]) -> str:
    if not url:
        return ""
    parsed = urllib.parse.urlparse(url.strip())
    return (parsed.hostname or "").lower()


def is_safe_persisted_key_target(
    provider_type: Optional[str],
    submitted_base_url: Optional[str],
    saved_base_url: Optional[str],
) -> bool:
    """
    Determine whether a persisted API key may be merged with a submitted request.

    Prevents credential exfiltration (SEC-01): if a caller overrides `base_url` to
    a host that differs from the already-persisted `base_url` and is not the
    provider's canonical default API host, refuse to attach the persisted key.
    """
    submitted = (submitted_base_url or "").strip()
    if not submitted:
        return True

    submitted_host = _normalize_url_host(submitted)
    if not submitted_host:
        return False

    saved_host = _normalize_url_host(saved_base_url)
    if saved_host and submitted_host == saved_host:
        return True

    ptype = (provider_type or "").lower()
    return submitted_host in DEFAULT_PROVIDER_HOSTS.get(ptype, set())


def validate_loopback_url(url: str) -> str:
    """Validate that a local-provider URL targets only http(s) on loopback."""
    cleaned = (url or "").strip().rstrip("/")
    parsed = urllib.parse.urlparse(cleaned)
    if parsed.scheme not in ("http", "https"):
        raise ValueError("Local provider URL must use http or https.")
    host = (parsed.hostname or "").lower()
    if host not in ("localhost", "127.0.0.1", "::1"):
        raise ValueError("Local provider URL must target loopback (localhost or 127.0.0.1).")
    return cleaned


def _is_public_ip(ip_str: str) -> bool:
    ip = ipaddress.ip_address(ip_str.strip("[]"))
    return not (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
    )


def validate_external_image_url(url: str) -> str:
    """
    Validate an external HTTP(S) image URL against SSRF targets (loopback, RFC1918,
    link-local / cloud metadata IPs).
    """
    cleaned = (url or "").strip()
    parsed = urllib.parse.urlparse(cleaned)
    if parsed.scheme not in ("http", "https"):
        raise ValueError("Only http and https image URLs are allowed.")
    host = (parsed.hostname or "").lower()
    if not host or host in ("localhost", "127.0.0.1", "::1", "0.0.0.0"):
        raise ValueError("Loopback image URLs are blocked.")

    try:
        if not _is_public_ip(host):
            raise ValueError(f"Non-public IP address blocked: {host}")
        return cleaned
    except ValueError as exc:
        if "blocked" in str(exc):
            raise

    # Resolve hostname and verify every returned IP is public
    try:
        infos = socket.getaddrinfo(host, parsed.port or (443 if parsed.scheme == "https" else 80), type=socket.SOCK_STREAM)
    except OSError as exc:
        raise ValueError(f"Could not resolve image host {host!r}: {exc}") from exc

    for info in infos:
        addr = info[4][0]
        if not _is_public_ip(addr):
            raise ValueError(f"Image host {host!r} resolved to non-public IP {addr}")

    return cleaned


def validate_static_file_path(path: str, static_dir: str | Path) -> Optional[Path]:
    """
    Resolve a local file reference strictly within `static_dir`.
    Supports `/static/...` web paths and relative/absolute paths inside `static_dir`.
    Returns None if outside `static_dir` or nonexistent.
    """
    if not path or not isinstance(path, str):
        return None
    raw = path.strip()
    base = Path(static_dir).resolve()

    if raw.startswith("/static/"):
        rel = raw[len("/static/"):].lstrip("/\\")
        candidate = (base / rel).resolve()
    else:
        candidate = Path(raw).resolve()

    try:
        if not candidate.is_relative_to(base):
            return None
    except AttributeError:  # pragma: no cover
        if not str(candidate).startswith(str(base) + os.sep):
            return None

    return candidate if candidate.is_file() else None


def safe_xml_fromstring(data: bytes | str) -> ET.Element:
    """Parse XML after rejecting DOCTYPE/ENTITY declarations (blocks XXE & Billion Laughs)."""
    raw_bytes = data.encode("utf-8") if isinstance(data, str) else data
    if _XML_FORBIDDEN_RE.search(raw_bytes):
        raise ValueError("XML DOCTYPE and ENTITY declarations are not permitted.")
    return ET.fromstring(raw_bytes)


def validate_zip_archive(
    zf: zipfile.ZipFile,
    *,
    max_entries: int = MAX_ZIP_ENTRIES,
    max_total_bytes: int = MAX_ZIP_TOTAL_BYTES,
) -> None:
    """Check archive entry count and declared uncompressed total size before extraction."""
    infos = zf.infolist()
    if len(infos) > max_entries:
        raise ValueError(f"Archive contains too many entries ({len(infos)} > {max_entries}).")
    declared_total = sum(max(0, info.file_size) for info in infos)
    if declared_total > max_total_bytes:
        raise ValueError(
            f"Archive uncompressed size ({declared_total} bytes) exceeds {max_total_bytes} byte limit."
        )


def safe_read_zip_member(
    zf: zipfile.ZipFile,
    member: str,
    *,
    remaining_budget: int = MAX_ZIP_TOTAL_BYTES,
    max_member_bytes: int = MAX_ZIP_MEMBER_BYTES,
) -> Tuple[bytes, int]:
    """
    Stream-read a ZIP member with hard uncompressed byte limits to prevent ZIP bombs
    (even when ZIP headers lie about `file_size`).
    """
    cap = min(max_member_bytes, remaining_budget)
    if cap <= 0:
        raise ValueError("Archive decompression budget exceeded.")

    chunks = []
    total = 0
    with zf.open(member, "r") as stream:
        while True:
            chunk = stream.read(65536)
            if not chunk:
                break
            total += len(chunk)
            if total > cap:
                raise ValueError(f"ZIP member {member!r} exceeds uncompressed size limit ({cap} bytes).")
            chunks.append(chunk)

    return b"".join(chunks), remaining_budget - total
