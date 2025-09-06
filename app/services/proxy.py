from __future__ import annotations

from typing import Dict, Iterable, Optional
from urllib.parse import urljoin
import httpx
from fastapi import Request
from starlette.responses import StreamingResponse, Response

from ..core.config import get_settings
from .http_client import get_http_client
from .circuit_breaker import get_breaker
from .retry import with_get_retries


def _build_upstream_url(base_url: str, req: Request) -> str:
    # passthrough path and query as-is
    url = f"{base_url}{req.url.path}"
    if req.url.query:
        url = f"{url}?{req.url.query}"
    return url


def _collect_headers(req: Request) -> Dict[str, str]:
    headers = dict(req.headers)
    # inject/override gateway headers
    headers["x-request-id"] = getattr(req.state, "request_id", "")
    user = getattr(req.state, "user", None)
    if user:
        headers["x-user-id"] = user.get("id", "")
        headers["x-user-roles"] = ",".join(user.get("roles", []))
    traceparent = getattr(req.state, "traceparent", None)
    if traceparent:
        headers["traceparent"] = traceparent
    return headers


async def proxy(req: Request, base_url: str) -> Response:
    settings = get_settings()
    target_url = _build_upstream_url(base_url, req)
    method = req.method
    headers = _collect_headers(req)
    client = get_http_client(timeout=settings.UPSTREAM_TIMEOUT_SECONDS)

    async def do_request():
        stream = await req.body() if method not in ("GET", "HEAD") else None
        resp: httpx.Response = await client.request(
            method,
            target_url,
            headers=headers,
            content=stream,
            timeout=settings.UPSTREAM_TIMEOUT_SECONDS,
        )
        return resp

    breaker = get_breaker(base_url)

    async def run_once():
        # Call through breaker
        resp = await breaker.call_async(do_request)
        return resp

    if method == "GET":
        run = with_get_retries(run_once)
    else:
        run = run_once

    resp = await run()

    content_type = resp.headers.get("content-type", "")
    is_sse = "text/event-stream" in content_type

    def iter_bytes() -> Iterable[bytes]:
        try:
            for chunk in resp.iter_bytes():
                yield chunk
        finally:
            resp.close()

    headers_out = {k: v for k, v in resp.headers.items() if k.lower() in ("content-type", "cache-control", "etag")}
    headers_out["x-request-id"] = headers.get("x-request-id", "")

    return StreamingResponse(iter_bytes(), status_code=resp.status_code, headers=headers_out, media_type=content_type if is_sse else None)

