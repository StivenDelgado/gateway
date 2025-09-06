from __future__ import annotations

import logging
from fastapi import FastAPI
from fastapi_limiter import FastAPILimiter
from redis.asyncio import Redis
from ..core.config import get_settings


async def init_rate_limiter(app: FastAPI) -> None:
    settings = get_settings()
    if not settings.REDIS_URL:
        logging.getLogger(__name__).warning("Rate limiter disabled: REDIS_URL not set")
        return
    try:
        redis = Redis.from_url(settings.REDIS_URL, encoding="utf-8", decode_responses=True)
        await FastAPILimiter.init(redis)
        app.state.rate_limit_enabled = True
    except Exception as e:  # pragma: no cover
        logging.getLogger(__name__).warning(f"Rate limiter disabled: {e}")
        app.state.rate_limit_enabled = False

