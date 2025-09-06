import json
import logging
import sys
from time import time


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        log = {
            "level": record.levelname.lower(),
            "time": int(time() * 1000),
            "msg": record.getMessage(),
        }
        if record.exc_info:
            log["exc_info"] = self.formatException(record.exc_info)
        # Extra attributes commonly used
        for attr in ("method", "path", "status", "latency_ms", "upstream", "request_id", "user_id"):
            if hasattr(record, attr):
                log[attr] = getattr(record, attr)
        return json.dumps(log)


def setup_logging(level: str = "INFO") -> None:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    root = logging.getLogger()
    root.handlers.clear()
    root.setLevel(level)
    root.addHandler(handler)

