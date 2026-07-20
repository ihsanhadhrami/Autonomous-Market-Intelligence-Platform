import logging
import sys

from pythonjsonlogger import jsonlogger

from app.core.config import settings

_configured = False


def configure_logging() -> None:
    """Install a JSON log formatter on the root logger. Idempotent.

    Structured logging is a deliberate project requirement: scrape,
    extraction, and LLM-call boundaries all emit machine-parseable logs so
    the observability story holds up. Call once at process startup (API,
    Celery worker, Celery beat).
    """
    global _configured
    if _configured:
        return

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(
        jsonlogger.JsonFormatter(
            "%(asctime)s %(levelname)s %(name)s %(message)s",
            rename_fields={"asctime": "timestamp", "levelname": "level"},
        )
    )

    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(settings.log_level.upper())

    _configured = True


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)
