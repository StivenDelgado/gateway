from __future__ import annotations

from typing import Any, Dict
import time
import httpx

_cache: Dict[str, Dict[str, Any]] = {}
_ttl: Dict[str, float] = {}
DEFAULT_TTL = 300.0


async def get_cached_jwks(jwks_uri: str) -> Dict[str, Any]:
    now = time.time()
    if jwks_uri in _cache and now < _ttl.get(jwks_uri, 0):
        return _cache[jwks_uri]
    async with httpx.AsyncClient() as client:
        resp = await client.get(jwks_uri, timeout=5)
        resp.raise_for_status()
        data = resp.json()
        _cache[jwks_uri] = data
        _ttl[jwks_uri] = now + DEFAULT_TTL
        return data

