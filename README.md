# FastAPI API Gateway

Gateway ASGI (FastAPI) que expone rutas de entrada únicas para 4 microservicios y agrega un BFF `/v1/me`. Incluye autenticación JWT (JWKS), rate limiting (Redis), circuit breaker, reintentos GET, SSE y WebSocket pass-through, trazas OpenTelemetry, CORS, logging JSON y normalización de errores.

## Requisitos
- Python 3.11
- Redis (para rate limiting)

## Instalación
```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

## Ejecutar
```bash
uvicorn app.main:app --host 0.0.0.0 --port 8080
```

## Docker
```bash
docker compose up --build
```

## Variables de entorno
- AUTH_AND_USER_URL, ACADEMIC_URL, GRADES_URL, NOTIFICATIONS_URL
- JWKS_URI, JWT_ISSUER, JWT_AUDIENCE
- CORS_ORIGINS (CSV)
- RATE_LIMIT_POINTS, RATE_LIMIT_DURATION, REDIS_URL
- OTLP_ENDPOINT (opcional), PORT

## Endpoints
- Proxy (passthrough):
  - /v1/auth/* (públicas: /login, /register, /refresh)
  - /v1/users/* (protegidas)
  - /v1/academic/* (protegidas)
  - /v1/grades/* (protegidas)
  - /v1/notifications/* (protegidas; SSE y WS pass-through)
- BFF: GET /v1/me (cache ETag 60s)
- Salud: /healthz, /readyz
- Docs: /docs y /openapi.json

## Tests
```bash
pytest -q
```

Nota: Los tests usan `respx` para mockear las llamadas httpx (incluyendo JWKS y upstreams).

