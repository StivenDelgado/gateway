from __future__ import annotations

from functools import lru_cache
from typing import List, Optional
from pydantic import AnyUrl, Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Server
    PORT: int = 8080
    CORS_ORIGINS: str = ''  # CSV

    # Upstreams
    AUTH_AND_USER_URL: AnyUrl
    ACADEMIC_URL: AnyUrl
    GRADES_URL: AnyUrl
    NOTIFICATIONS_URL: AnyUrl

    # Auth
    JWKS_URI: AnyUrl
    JWT_ISSUER: str
    JWT_AUDIENCE: str

    # Rate limit
    RATE_LIMIT_POINTS: int = 600
    RATE_LIMIT_DURATION: int = 60
    REDIS_URL: Optional[str] = None

    # OTEL
    OTLP_ENDPOINT: Optional[str] = None

    # Timeouts
    UPSTREAM_TIMEOUT_SECONDS: float = 10.0

    class Config:
        env_file = '.env'
        case_sensitive = False

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(',') if o.strip()]


@lru_cache()
def get_settings() -> Settings:
    return Settings()  # type: ignore[arg-type]

