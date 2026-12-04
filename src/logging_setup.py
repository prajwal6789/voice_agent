"""Structured stdout and per-conversation JSONL logging."""

import logging
import json
import sys
from datetime import datetime, timezone

try:
    import structlog
except ImportError:  # pragma: no cover - used only in minimal/offline environments
    structlog = None

from config.settings import ROOT_DIR, get_settings


def setup_logging(level: str | None = None) -> None:
    log_level = (level or get_settings().log_level).upper()
    logging.basicConfig(format="%(message)s", stream=sys.stdout, level=log_level, force=True)
    if structlog is None:
        return
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.JSONRenderer(),
        ],
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )


def get_logger(conversation_id: str):
    """Return a logger bound to a conversation and its JSONL audit file."""
    log_dir = ROOT_DIR / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    audit_logger = logging.getLogger(f"voicebot.audit.{conversation_id}")
    audit_logger.handlers.clear()
    audit_logger.propagate = False
    audit_logger.setLevel(logging.INFO)
    handler = logging.FileHandler(log_dir / f"{conversation_id}.jsonl", encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(message)s"))
    audit_logger.addHandler(handler)
    if structlog is not None:
        return structlog.get_logger(f"voicebot.audit.{conversation_id}").bind(
            conversation_id=conversation_id
        )
    return _FallbackLogger(audit_logger, conversation_id)


class _FallbackLogger:
    """Small stdlib fallback so local tests work before optional dependencies are installed."""

    def __init__(self, logger: logging.Logger, conversation_id: str):
        self._logger = logger
        self._conversation_id = conversation_id

    def info(self, event: str, **fields: object) -> None:
        payload = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "conversation_id": self._conversation_id,
            "event": event,
            **fields,
        }
        self._logger.info(json.dumps(payload, default=str))

    def error(self, event: str, **fields: object) -> None:
        self.info(event, **fields)

