import logging
import os
import sys
from typing import Optional


_DEFAULT_FORMAT = "%(asctime)s %(levelname)s %(name)s: %(message)s"
_DEFAULT_DATEFMT = "%Y-%m-%dT%H:%M:%S%z"


def _parse_level(value: Optional[str]) -> int:
    if not value:
        return logging.INFO
    value_upper = value.strip().upper()
    return getattr(logging, value_upper, logging.INFO)


def setup_logging() -> None:
    """
    - stdout
    - Уровень через env `LOG_LEVEL` (по умолчанию INFO).
    """
    raw_level = os.getenv("LOG_LEVEL")
    level = _parse_level(raw_level) if raw_level else None

    root = logging.getLogger()
    had_handlers = bool(root.handlers)

    if not had_handlers:
        handler = logging.StreamHandler(sys.stdout)
        handler.setFormatter(
            logging.Formatter(_DEFAULT_FORMAT, datefmt=_DEFAULT_DATEFMT)
            )
        root.addHandler(handler)

    # Если уровень задан явно — применяем его даже под uvicorn.
    if level is not None:
        root.setLevel(level)
        logging.getLogger("urllib3").setLevel(max(level, logging.WARNING))

    if level is None and not had_handlers:
        root.setLevel(logging.INFO)
        logging.getLogger("urllib3").setLevel(logging.WARNING)
