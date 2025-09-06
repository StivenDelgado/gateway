import json
from fastapi.testclient import TestClient
import respx
import httpx

from app.main import create_app


def setup_env(monkeypatch):
    monkeypatch.setenv('AUTH_AND_USER_URL', 'http://auth-and-user:8080')
    monkeypatch.setenv('ACADEMIC_URL', 'http://academic:8080')
    monkeypatch.setenv('GRADES_URL', 'http://grades:8080')
    monkeypatch.setenv('NOTIFICATIONS_URL', 'http://notifications:8080')
    monkeypatch.setenv('JWKS_URI', 'http://auth-and-user:8080/.well-known/jwks.json')
    monkeypatch.setenv('JWT_ISSUER', 'https://auth.local')
    monkeypatch.setenv('JWT_AUDIENCE', 'api-gateway')


@respx.mock
def test_public_auth_routes_do_not_require_token(monkeypatch):
    setup_env(monkeypatch)
    # Mock upstream responses
    respx.get('http://auth-and-user:8080/v1/auth/login').mock(return_value=httpx.Response(200, json={'ok': True}))
    app = create_app()
    client = TestClient(app)
    r = client.get('/v1/auth/login')
    assert r.status_code == 200
    assert r.json() == {'ok': True}

