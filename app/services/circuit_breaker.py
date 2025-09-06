from __future__ import annotations

from typing import Dict
import pybreaker

_breakers: Dict[str, pybreaker.CircuitBreaker] = {}


def get_breaker(name: str) -> pybreaker.CircuitBreaker:
    if name not in _breakers:
        _breakers[name] = pybreaker.CircuitBreaker(
            fail_max=5, reset_timeout=15
        )
    return _breakers[name]

