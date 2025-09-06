from __future__ import annotations

from typing import Callable, TypeVar
import backoff

T = TypeVar("T")


def is_retryable(exc: Exception) -> bool:
    # Retry on timeouts, connection issues
    retryable = (
        isinstance(getattr(exc, "__cause__", None), TimeoutError)
        or isinstance(exc, TimeoutError)
        or getattr(exc, "errno", None) in (110, 111)
    )
    return retryable


def with_get_retries(fn: Callable[..., T]) -> Callable[..., T]:
    # Up to 2 retries with exponential backoff capped at 1.5s
    return backoff.on_exception(
        backoff.expo,
        Exception,
        max_tries=3,
        giveup=lambda e: not is_retryable(e),
        max_value=1.5,
        factor=0.2,
    )(fn)

