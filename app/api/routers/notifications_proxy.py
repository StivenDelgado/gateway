from __future__ import annotations

from fastapi import APIRouter, Depends, Request, WebSocket
from ...core.config import get_settings
from ...services.proxy import proxy
from ..deps import auth_guard
from ...utils.sse_ws import websocket_proxy

router = APIRouter(dependencies=[Depends(auth_guard)])


@router.api_route("/v1/notifications/{path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS", "HEAD"])
async def notifications_passthrough(path: str, request: Request):
    settings = get_settings()
    return await proxy(request, settings.NOTIFICATIONS_URL)


@router.websocket("/v1/notifications/ws")
async def notifications_ws(ws: WebSocket):
    settings = get_settings()
    # Handshake: rely on AuthMiddleware for JWT on initial HTTP request (not available here), so check headers
    auth = ws.headers.get('authorization') or ''
    if not auth.startswith('Bearer '):
        await ws.close(code=4401)
        return
    # Forward headers including JWT
    headers = {k.decode() if isinstance(k, bytes) else k: v.decode() if isinstance(v, bytes) else v for k, v in ws.headers.raw}
    upstream_url = f"{settings.NOTIFICATIONS_URL}/v1/notifications/ws"
    await websocket_proxy(ws, upstream_url, headers)

