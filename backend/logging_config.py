"""
CineMatrix Studio — Verbose Trace Logging Configuration.

Writes structured logs to /logs with bounded size/time rotation and idempotent
handler setup so repeated calls to ``configure_logging()`` never duplicate lines
or leak file descriptors.
"""
import logging
import logging.handlers
import os
import sys
from pathlib import Path

# ── Path resolution ──────────────────────────────────────────────────────────
_BACKEND_DIR = Path(__file__).parent
_PROJECT_ROOT = _BACKEND_DIR.parent
LOGS_DIR = Path(os.environ.get("CINEMATRIX_LOGS_DIR") or (_PROJECT_ROOT / "logs"))
LOGS_DIR.mkdir(parents=True, exist_ok=True)

# ── Log format ───────────────────────────────────────────────────────────────
TRACE_FORMAT = (
    "%(asctime)s.%(msecs)03d | %(levelname)-8s | %(name)-28s | "
    "%(filename)s:%(lineno)d | %(message)s"
)
DATE_FORMAT = "%Y-%m-%d %H:%M:%S"

# ── Custom TRACE level (below DEBUG) ─────────────────────────────────────────
TRACE_LEVEL = 5
logging.addLevelName(TRACE_LEVEL, "TRACE")


def trace(self, message, *args, **kwargs):
    if self.isEnabledFor(TRACE_LEVEL):
        self._log(TRACE_LEVEL, message, args, **kwargs)


logging.Logger.trace = trace  # type: ignore[attr-defined]

_CONFIGURED_KEYS: set[tuple[str, str]] = set()


def configure_logging(app_name: str = "storyboard") -> logging.Logger:
    """
    Configure the global logging system (idempotent per app_name + LOGS_DIR).

    Outputs:
    - Console: INFO and above
    - logs/<app_name>.log: DEBUG and above, daily rotation (7 days)
    - logs/<app_name>_trace.log: TRACE and above, 10 MB rotation (5 backups)
    - logs/governance_audit.log: governance audit stream, 10 MB rotation (5 backups)
    - logs/knowledge_base.log: knowledge base stream, 5 MB rotation (3 backups)
    """
    logs_dir = Path(os.environ.get("CINEMATRIX_LOGS_DIR") or LOGS_DIR)
    logs_dir.mkdir(parents=True, exist_ok=True)

    config_key = (app_name, str(logs_dir.resolve()))
    if config_key in _CONFIGURED_KEYS:
        return logging.getLogger(app_name)
    _CONFIGURED_KEYS.add(config_key)

    root_logger = logging.getLogger()
    root_logger.setLevel(TRACE_LEVEL)

    formatter = logging.Formatter(TRACE_FORMAT, datefmt=DATE_FORMAT)

    # ── Console handler ───────────────────────────────────────────────────────
    if not any(isinstance(h, logging.StreamHandler) and not isinstance(h, logging.FileHandler) for h in root_logger.handlers):
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(logging.INFO)
        console_formatter = logging.Formatter(
            "%(asctime)s | %(levelname)-8s | %(name)-20s | %(message)s",
            datefmt="%H:%M:%S",
        )
        console_handler.setFormatter(console_formatter)
        root_logger.addHandler(console_handler)

    # ── Main application log (daily rotation) ────────────────────────────────
    app_log_path = logs_dir / f"{app_name}.log"
    app_handler = logging.handlers.TimedRotatingFileHandler(
        app_log_path, when="midnight", interval=1, backupCount=7, encoding="utf-8"
    )
    app_handler.setLevel(logging.DEBUG)
    app_handler.setFormatter(formatter)
    root_logger.addHandler(app_handler)

    # ── Verbose trace log (size rotation) ────────────────────────────────────
    trace_log_path = logs_dir / f"{app_name}_trace.log"
    trace_handler = logging.handlers.RotatingFileHandler(
        trace_log_path, maxBytes=10 * 1024 * 1024, backupCount=5, encoding="utf-8"
    )
    trace_handler.setLevel(TRACE_LEVEL)
    trace_handler.setFormatter(formatter)
    root_logger.addHandler(trace_handler)

    # ── Governance audit log (bounded size rotation) ─────────────────────────
    gov_log_path = logs_dir / "governance_audit.log"
    gov_handler = logging.handlers.RotatingFileHandler(
        gov_log_path, maxBytes=10 * 1024 * 1024, backupCount=5, encoding="utf-8"
    )
    gov_handler.setLevel(logging.DEBUG)
    gov_handler.setFormatter(formatter)
    gov_logger = logging.getLogger("governance")
    gov_logger.addHandler(gov_handler)
    gov_logger.propagate = True

    # ── Knowledge base log ───────────────────────────────────────────────────
    kb_log_path = logs_dir / "knowledge_base.log"
    kb_handler = logging.handlers.RotatingFileHandler(
        kb_log_path, maxBytes=5 * 1024 * 1024, backupCount=3, encoding="utf-8"
    )
    kb_handler.setLevel(logging.DEBUG)
    kb_handler.setFormatter(formatter)
    kb_logger = logging.getLogger("knowledge_base")
    kb_logger.addHandler(kb_handler)
    kb_logger.propagate = True

    root_logger.info("Logging system initialized. Log directory: %s", logs_dir)
    return logging.getLogger(app_name)
