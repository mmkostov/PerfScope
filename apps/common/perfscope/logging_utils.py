from __future__ import annotations

import logging
import sys
from typing import Any

from pythonjsonlogger import jsonlogger


class StaticFieldsFilter(logging.Filter):
    def __init__(self, **fields: Any) -> None:
        super().__init__()
        self.fields = fields

    def filter(self, record: logging.LogRecord) -> bool:
        for key, value in self.fields.items():
            setattr(record, key, value)
        return True


def setup_logging(level: str = "INFO", service: str = "unknown") -> None:
    root = logging.getLogger()
    root.handlers.clear()
    root.setLevel(level.upper())

    handler = logging.StreamHandler(sys.stdout)
    formatter = jsonlogger.JsonFormatter(
        "%(asctime)s %(levelname)s %(name)s %(message)s %(service)s %(module)s %(funcName)s"
    )
    handler.setFormatter(formatter)
    handler.addFilter(StaticFieldsFilter(service=service))

    root.addHandler(handler)

    # Keep noisy dependencies manageable in production logs.
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("urllib3").setLevel(logging.WARNING)
