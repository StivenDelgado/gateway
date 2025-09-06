from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from ...core.config import get_settings
from ...services.proxy import proxy
from ..deps import auth_guard

router = APIRouter(dependencies=[Depends(auth_guard)])


@router.api_route("/v1/academic/{path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS", "HEAD"])
async def academic_passthrough(path: str, request: Request):
    settings = get_settings()
    return await proxy(request, settings.ACADEMIC_URL)

