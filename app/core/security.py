from __future__ import annotations

import time
from typing import Any, Dict, List, Optional
import httpx
from jose import jwk, jwt
from jose.utils import base64url_decode

from ..core.config import get_settings
from ..utils.jwks_cache import get_cached_jwks


class JWTValidationError(Exception):
    pass


def _get_kid(headers: Dict[str, Any]) -> Optional[str]:
    return headers.get("kid")


async def validate_jwt(token: str) -> Dict[str, Any]:
    settings = get_settings()
    try:
        headers = jwt.get_unverified_header(token)
        kid = _get_kid(headers)
        jwks = await get_cached_jwks(settings.JWKS_URI)
        key = None
        for k in jwks.get("keys", []):
            if not kid or k.get("kid") == kid:
                key = k
                break
        if not key:
            raise JWTValidationError("No matching JWK")

        message, encoded_sig = token.rsplit(".", 1)
        decoded_sig = base64url_decode(encoded_sig.encode())
        public_key = jwk.construct(key)
        if not public_key.verify(message.encode(), decoded_sig):
            raise JWTValidationError("Invalid signature")

        claims = jwt.get_unverified_claims(token)
        now = int(time.time())
        if claims.get("exp") and now > int(claims["exp"]):
            raise JWTValidationError("Token expired")
        if settings.JWT_ISSUER and claims.get("iss") != settings.JWT_ISSUER:
            raise JWTValidationError("Invalid issuer")
        aud = claims.get("aud")
        if settings.JWT_AUDIENCE and aud != settings.JWT_AUDIENCE:
            raise JWTValidationError("Invalid audience")
        return claims
    except JWTValidationError:
        raise
    except Exception as e:  # pragma: no cover - unexpected
        raise JWTValidationError(str(e))


def extract_user(claims: Dict[str, Any]) -> Dict[str, Any]:
    sub = str(claims.get("sub")) if claims.get("sub") else ""
    roles = []  # type: List[str]
    raw_roles = claims.get("roles")
    if isinstance(raw_roles, list):
        roles = [str(r) for r in raw_roles]
    elif isinstance(raw_roles, str):
        roles = [r.strip() for r in raw_roles.split(",") if r.strip()]
    return {"id": sub, "roles": roles}

