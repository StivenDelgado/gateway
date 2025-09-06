from __future__ import annotations

import asyncio
import hashlib
import json
from typing import Dict
from fastapi import APIRouter, Depends, Request, Response
import httpx

from ...core.config import get_settings
from ...services.http_client import get_http_client
from ..deps import auth_guard

router = APIRouter(dependencies=[Depends(auth_guard)])

_cache: Dict[str, Dict] = {}
_cache_ttl: Dict[str, float] = {}


@router.get("/v1/me")
async def me(request: Request, response: Response):
    settings = get_settings()
    user = request.state.user
    uid = user["id"]
    key = f"me:{uid}"

    import time
    now = time.time()
    if key in _cache and now < _cache_ttl.get(key, 0):
        etag = _cache[key]["etag"]
        inm = request.headers.get("if-none-match")
        if inm and inm == etag:
            response.status_code = 304
            return
        response.headers["etag"] = etag
        response.headers["cache-control"] = "public, max-age=60"
        return _cache[key]["data"]

    client = get_http_client(timeout=settings.UPSTREAM_TIMEOUT_SECONDS)
    headers = {
        "x-request-id": getattr(request.state, "request_id", ""),
        "x-user-id": uid,
        "x-user-roles": ",".join(user.get("roles", [])),
    }
    if getattr(request.state, "traceparent", None):
        headers["traceparent"] = request.state.traceparent

    async def fetch(url: str):
        r = await client.get(url, headers=headers, timeout=settings.UPSTREAM_TIMEOUT_SECONDS)
        r.raise_for_status()
        return r.json()

    au_url = f"{settings.AUTH_AND_USER_URL}/v1/users/{uid}"
    ac_url = f"{settings.ACADEMIC_URL}/v1/academic/enrollments?userId={uid}"
    gr_url = f"{settings.GRADES_URL}/v1/grades?userId={uid}"

    user_data, enroll_data, grades_data = await asyncio.gather(
        fetch(au_url), fetch(ac_url), fetch(gr_url)
    )

    last_grades = (grades_data.get("items") or [])[:5] if isinstance(grades_data, dict) else []
    academic_count = len(enroll_data.get("items", [])) if isinstance(enroll_data, dict) else 0

    body = {"user": user_data, "academicSummary": {"count": academic_count}, "lastGrades": last_grades}

    etag = 'W/"' + hashlib.sha1(json.dumps(body, sort_keys=True).encode()).hexdigest() + '"'
    _cache[key] = {"etag": etag, "data": body}
    _cache_ttl[key] = now + 60

    response.headers["etag"] = etag
    response.headers["cache-control"] = "public, max-age=60"
    return body

