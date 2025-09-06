from __future__ import annotations

from typing import Optional
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware

from ..core.security import validate_jwt, extract_user, JWTValidationError


PUBLIC_PATHS = (
    "/healthz",
    "/readyz",
    "/docs",
    "/openapi.json",
    "/v1/auth/login",
    "/v1/auth/register",
    "/v1/auth/refresh",
)


class AuthMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        path = request.url.path
        if path in PUBLIC_PATHS or path.startswith("/docs/"):
            return await call_next(request)
        auth = request.headers.get("authorization", "")
        if not auth.startswith("Bearer "):
            return _unauthorized(request)
        token = auth[7:]
        try:
            claims = await validate_jwt(token)
        except JWTValidationError:
            return _unauthorized(request)
        request.state.user = extract_user(claims)
        return await call_next(request)


def _unauthorized(request: Request):
    rid = getattr(request.state, "request_id", "")
    from fastapi.responses import JSONResponse

    return JSONResponse(status_code=401, content={"error": {"code": "UNAUTHORIZED", "message": "Unauthorized", "requestId": rid}})

