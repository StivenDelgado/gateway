from __future__ import annotations

from typing import Any, Dict, Tuple
import pybreaker


def map_exception(exc: Exception) -> Tuple[int, Dict[str, Any]]:
    code = "BAD_GATEWAY"
    status = 502
    msg = str(exc)
    err_name = getattr(exc, "__class__", type(exc)).__name__
    if isinstance(exc, pybreaker.CircuitBreakerError):
        return 503, {"error": {"code": "CIRCUIT_OPEN", "message": "Service temporarily unavailable"}}
    if err_name in ("ConnectTimeout", "ReadTimeout"):
        code = "UPSTREAM_TIMEOUT"
        status = 504
    if getattr(exc, "errno", None) in (111,):
        code = "UPSTREAM_UNREACHABLE"
        status = 503
    return status, {"error": {"code": code, "message": msg}}
