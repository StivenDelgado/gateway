from __future__ import annotations

from typing import Dict, Optional
from fastapi import Depends, HTTPException, Request
from fastapi.security.http import HTTPAuthorizationCredentials, HTTPBearer

from ..core.security import validate_jwt, extract_user, JWTValidationError


bearer_scheme = HTTPBearer(auto_error=False)


async def auth_guard(request: Request, creds: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme)) -> Dict:
    if not creds or not creds.scheme.lower() == 'bearer':
        raise HTTPException(status_code=401, detail="Unauthorized")
    try:
        claims = await validate_jwt(creds.credentials)
    except JWTValidationError:
        raise HTTPException(status_code=401, detail="Unauthorized")
    user = extract_user(claims)
    request.state.user = user
    return user


def upstream_headers(request: Request) -> dict:
    headers = {
        'x-request-id': getattr(request.state, 'request_id', ''),
    }
    user = getattr(request.state, 'user', None)
    if user:
        headers['x-user-id'] = user.get('id', '')
        headers['x-user-roles'] = ','.join(user.get('roles', []))
    traceparent = getattr(request.state, 'traceparent', None)
    if traceparent:
        headers['traceparent'] = traceparent
    return headers

