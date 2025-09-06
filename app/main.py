from __future__ import annotations

import asyncio
import logging
import time
from typing import List

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.responses import JSONResponse

from .core.config import get_settings
from .core.logging import setup_logging
from .core.request_id import RequestIdMiddleware
from .core.rate_limit import init_rate_limiter
from .core.otel import setup_otel
from .middleware.auth import AuthMiddleware
from .middleware.request_context import RequestContextMiddleware
from .api.errors import install_error_handlers
from .api.routers import auth_proxy, users_proxy, academic_proxy, grades_proxy, notifications_proxy, me_composite
from .services.http_client import get_http_client, close_http_client


def create_app() -> FastAPI:
    settings = get_settings()
    setup_logging()
    app = FastAPI(title="API Gateway", version="1.0.0")

    # CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list or ["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"] ,
        expose_headers=["x-request-id"],
    )

    # Observability and context
    app.add_middleware(RequestIdMiddleware)
    app.add_middleware(RequestContextMiddleware)

    # Security
    app.add_middleware(AuthMiddleware)

    # Error normalization
    install_error_handlers(app)

    # OTel
    setup_otel(app)

    # Rate limiter
    @app.on_event("startup")
    async def _startup():
        await init_rate_limiter(app)

    @app.on_event("shutdown")
    async def _shutdown():
        await close_http_client()

    # Simple request logging
    @app.middleware("http")
    async def _log_requests(request, call_next):
        start = time.time()
        response = await call_next(request)
        latency = int((time.time() - start) * 1000)
        logging.getLogger("access").info(
            "request completed",
            extra={
                "method": request.method,
                "path": request.url.path,
                "status": response.status_code,
                "latency_ms": latency,
                "request_id": getattr(request.state, "request_id", ""),
                "user_id": (getattr(request.state, "user", {}) or {}).get("id"),
            },
        )
        return response

    # Health endpoints
    @app.get("/healthz")
    async def healthz():
        return {"ok": True}

    @app.get("/readyz")
    async def readyz():
        client = get_http_client()
        settings = get_settings()
        urls = [
            str(settings.AUTH_AND_USER_URL),
            str(settings.ACADEMIC_URL),
            str(settings.GRADES_URL),
            str(settings.NOTIFICATIONS_URL),
        ]
        ok = True
        for u in urls:
            try:
                r = await client.get(u, timeout=3)
                ok = ok and (200 <= r.status_code < 500)
            except Exception:
                ok = False
        return JSONResponse(status_code=200 if ok else 503, content={"ready": ok})

    # Routers with optional rate limit dependency
    from .core.config import get_settings as _get_settings
    settings2 = _get_settings()
    rl_dep = []
    if settings2.REDIS_URL:
        try:
            from fastapi_limiter.depends import RateLimiter  # type: ignore
            rl_dep = [Depends(RateLimiter(times=settings2.RATE_LIMIT_POINTS, seconds=settings2.RATE_LIMIT_DURATION))]
        except Exception:
            rl_dep = []

    app.include_router(auth_proxy.router, dependencies=rl_dep)
    app.include_router(users_proxy.router, dependencies=rl_dep)
    app.include_router(academic_proxy.router, dependencies=rl_dep)
    app.include_router(grades_proxy.router, dependencies=rl_dep)
    app.include_router(notifications_proxy.router, dependencies=rl_dep)
    app.include_router(me_composite.router, dependencies=rl_dep)

    return app


app = create_app()
