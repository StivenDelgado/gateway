from __future__ import annotations

from fastapi import APIRouter, Request
from ...core.config import get_settings
from ...services.proxy import proxy

router = APIRouter()


@router.api_route("/v1/auth/{path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS", "HEAD"])
async def auth_passthrough(path: str, request: Request):
    settings = get_settings()
    return await proxy(request, settings.AUTH_AND_USER_URL)

