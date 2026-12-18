"""Structured logging configuration that never leaks secrets."""

import logging
import re
import sys

_SECRET_PATTERNS = [
    re.compile(r"(gsk_[A-Za-z0-9_-]{10,})"),
    re.compile(r"(hsk_[A-Za-z0-9_-]{10,})"),
    re.compile(r"(Bearer\s+[A-Za-z0-9._-]+)", re.IGNORECASE),
    re.compile(r"(mongodb(?:\+srv)?://[^:\s]+:)([^@\s]+)(@)"),
]


class SecretRedactingFilter(logging.Filter):
    """Redacts known API key and connection string patterns from log records."""

    def filter(self, record: logging.LogRecord) -> bool:
        msg = record.getMessage()
        for pattern in _SECRET_PATTERNS:
            if pattern.groups == 3:
                msg = pattern.sub(r"\1***REDACTED***\3", msg)
            else:
                msg = pattern.sub("***REDACTED***", msg)
        record.msg = msg
        record.args = ()
        return True


def configure_logging(level: str = "INFO") -> None:
    """Configure root application logger with secret redaction."""
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(
        logging.Formatter(
            "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
        )
    )
    handler.addFilter(SecretRedactingFilter())

    root = logging.getLogger()
    root.setLevel(getattr(logging, level.upper(), logging.INFO))
    root.handlers.clear()
    root.addHandler(handler)
