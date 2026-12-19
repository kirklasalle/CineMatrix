"""
Cryptographic utilities for CineMatrix Studio.

Provides symmetric encryption for API keys stored in the database.
Keys are encrypted at rest using Fernet (AES-128-CBC + HMAC-SHA256) with
keys derived via PBKDF2-HMAC-SHA256 (600,000 iterations).

Key Material Resolution (Fail-Closed):
  1. ``STORYBOARD_SECRET_KEY`` environment variable (recommended for explicit control).
  2. Auto-generated per-install 32-byte random secret stored in a local keyfile
     alongside the SQLite database (``.cinematrix.key``) with restricted permissions.
  3. Legacy ``enc:`` tokens encrypted with the pre-3.4 development default can still
     be decrypted for transparent migration, but new encryptions NEVER use the legacy
     hardcoded secret and NEVER fail open to plaintext.
"""
from functools import lru_cache
import base64
import logging
import os
import secrets
from pathlib import Path
from typing import Optional

logger = logging.getLogger("storyboard.crypto")

# ── Key derivation parameters ────────────────────────────────────────────────
_SALT = b"storyboard_ai_v1_salt"
_V2_SALT = b"cinematrix_studio_v2_kdf_salt"
_LEGACY_ITERATIONS = 100_000
_V2_ITERATIONS = 600_000
_LEGACY_DEV_SECRET = "storyboard-ai-dev-key-insecure-change-before-deploy"


def _default_keyfile_path() -> Path:
    explicit = os.environ.get("CINEMATRIX_KEY_FILE")
    if explicit:
        return Path(explicit)
    db_path = os.environ.get("CINEMATRIX_DB_PATH")
    if db_path:
        return Path(db_path).resolve().parent / ".cinematrix.key"
    return Path(__file__).resolve().parent / "database" / ".cinematrix.key"


def _load_or_create_install_secret() -> str:
    """Return a persistent per-install random secret stored in the local keyfile."""
    keyfile = _default_keyfile_path()
    try:
        if keyfile.is_file():
            existing = keyfile.read_text(encoding="utf-8").strip()
            if len(existing) >= 32:
                return existing
        keyfile.parent.mkdir(parents=True, exist_ok=True)
        generated = secrets.token_urlsafe(48)
        keyfile.write_text(generated, encoding="utf-8")
        try:
            os.chmod(keyfile, 0o600)
        except OSError:
            pass
        logger.info("CRYPTO: Generated per-install encryption keyfile at %s", keyfile)
        return generated
    except Exception as exc:
        raise RuntimeError(f"Unable to initialize local encryption keyfile ({keyfile}): {exc}") from exc


def _resolve_active_secret() -> str:
    env_secret = os.environ.get("STORYBOARD_SECRET_KEY", "").strip()
    if env_secret:
        return env_secret
    return _load_or_create_install_secret()


@lru_cache(maxsize=8)
def _build_fernet(secret: str, salt: bytes, iterations: int):
    from cryptography.fernet import Fernet
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=iterations,
    )
    key = base64.urlsafe_b64encode(kdf.derive(secret.encode("utf-8")))
    return Fernet(key)


def _get_fernet():
    """Return the active Fernet cipher using 600k PBKDF2 iterations."""
    return _build_fernet(_resolve_active_secret(), _V2_SALT, _V2_ITERATIONS)


# ── Encryption / Decryption ──────────────────────────────────────────────────
def encrypt_api_key(plaintext: Optional[str]) -> str:
    """
    Encrypt an API key for storage in the database (fail-closed).
    Returns empty string for None/empty input.
    Already-encrypted values ('enc:' or 'enc2:' prefix) are returned unchanged.
    """
    if not plaintext:
        return ""
    if plaintext.startswith(("enc:", "enc2:")):
        return plaintext
    try:
        cipher = _get_fernet()
        token = cipher.encrypt(plaintext.encode("utf-8")).decode("utf-8")
        return f"enc:v2:{token}"
    except Exception as exc:
        logger.error("CRYPTO: Failed to encrypt API key (failing closed): %s", exc)
        raise RuntimeError(f"Failed to encrypt API key: {exc}") from exc


def decrypt_api_key(stored: Optional[str]) -> str:
    """
    Decrypt an API key retrieved from the database.

    Supports:
      - ``enc:v2:<token>`` (600k PBKDF2 + active secret/keyfile)
      - ``enc:<token>``    (legacy 100k PBKDF2 with active secret or legacy dev secret)
      - Legacy unprefixed plaintext (read-only backwards compatibility)
    """
    if not stored:
        return ""
    if not stored.startswith("enc:"):
        logger.debug("CRYPTO: Reading legacy plaintext API key (not yet encrypted)")
        return stored

    # Current v2 format
    if stored.startswith("enc:v2:"):
        token = stored[7:]
        try:
            return _get_fernet().decrypt(token.encode("utf-8")).decode("utf-8")
        except Exception as exc:
            logger.error("CRYPTO: Failed to decrypt v2 API key: %s", exc)
            return ""

    # Legacy v1 format (`enc:<token>`) — try active secret first, then legacy dev secret
    token = stored[4:]
    active_secret = _resolve_active_secret()
    for candidate_secret, label in (
        (active_secret, "active-v1"),
        (_LEGACY_DEV_SECRET, "legacy-dev-v1"),
    ):
        try:
            cipher = _build_fernet(candidate_secret, _SALT, _LEGACY_ITERATIONS)
            plaintext = cipher.decrypt(token.encode("utf-8")).decode("utf-8")
            if label == "legacy-dev-v1":
                logger.warning(
                    "CRYPTO: Decrypted legacy key encrypted with deprecated dev secret; "
                    "re-save provider configuration to upgrade encryption."
                )
            return plaintext
        except Exception:
            continue

    logger.error("CRYPTO: Failed to decrypt API key")
    return ""
