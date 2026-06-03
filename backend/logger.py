"""
Structured logging cho PoseFit (Giai đoạn 2).

Sử dụng:
    from backend.logger import get_logger
    log = get_logger(__name__)
    log.info("Server started", extra={"port": 8000})

Format:
    - Production (POSEFIT_ENV=production): JSON line, tiện ingest qua ELK/Loki
    - Dev/Test:                            human-readable plain

Level từ env POSEFIT_LOG_LEVEL (DEBUG | INFO | WARN | ERROR), default INFO.
"""
from __future__ import annotations

import json
import logging
import os
import sys
from datetime import datetime, timezone


# ---------------------------------------------------------------------------
# Formatters
# ---------------------------------------------------------------------------
class _PlainFormatter(logging.Formatter):
    """Format: 2026-01-15 14:32:11.123 | INFO  | backend.routers.auth | message"""
    def format(self, record: logging.LogRecord) -> str:
        ts = datetime.fromtimestamp(record.created, tz=timezone.utc).strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
        msg = record.getMessage()
        prefix = f"{ts} | {record.levelname:5s} | {record.name:32s} |"
        if record.exc_info:
            return f"{prefix} {msg}\n{self.formatException(record.exc_info)}"
        # Extra fields
        extras = {
            k: v for k, v in record.__dict__.items()
            if k not in _STD_LOG_ATTRS and not k.startswith("_")
        }
        if extras:
            return f"{prefix} {msg} {json.dumps(extras, ensure_ascii=False, default=str)}"
        return f"{prefix} {msg}"


class _JsonFormatter(logging.Formatter):
    """JSON line per log record — dùng cho prod (Loki/ELK)."""
    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "ts": datetime.fromtimestamp(record.created, tz=timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "msg": record.getMessage(),
        }
        if record.exc_info:
            payload["exc"] = self.formatException(record.exc_info)
        # Extra structured fields (qua extra={...})
        for k, v in record.__dict__.items():
            if k not in _STD_LOG_ATTRS and not k.startswith("_"):
                payload[k] = v
        return json.dumps(payload, ensure_ascii=False, default=str)


_STD_LOG_ATTRS = {
    "name", "msg", "args", "levelname", "levelno", "pathname", "filename",
    "module", "exc_info", "exc_text", "stack_info", "lineno", "funcName",
    "created", "msecs", "relativeCreated", "thread", "threadName",
    "processName", "process", "message", "asctime", "taskName",
}


# ---------------------------------------------------------------------------
# Setup root logger ONCE
# ---------------------------------------------------------------------------
_CONFIGURED = False


def _configure_root() -> None:
    global _CONFIGURED
    if _CONFIGURED:
        return

    level_name = os.getenv("POSEFIT_LOG_LEVEL", "INFO").upper()
    level = getattr(logging, level_name, logging.INFO)
    is_prod = os.getenv("POSEFIT_ENV", "dev").lower() == "production"

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(_JsonFormatter() if is_prod else _PlainFormatter())

    root = logging.getLogger("posefit")
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(level)
    root.propagate = False  # tránh log 2 lần qua root logger Python

    # Tắt verbose của thư viện ngoài
    for noisy in ("urllib3", "asyncio", "uvicorn.access"):
        logging.getLogger(noisy).setLevel(logging.WARNING)

    _CONFIGURED = True


def get_logger(name: str) -> logging.Logger:
    """
    Get logger theo module name. Auto-prefix `posefit.` để gom mọi log của app
    vào 1 hierarchy, dễ filter.
    """
    _configure_root()
    if not name.startswith("posefit"):
        name = f"posefit.{name.split('.', 1)[-1] if name.startswith('backend.') else name}"
    return logging.getLogger(name)
