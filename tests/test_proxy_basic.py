from fastapi.testclient import TestClient
import respx
import httpx
from jose import jwt
import time

from app.main import create_app


def setup_env(monkeypatch):
    monkeypatch.setenv('AUTH_AND_USER_URL', 'http://auth-and-user:8080')
    monkeypatch.setenv('ACADEMIC_URL', 'http://academic:8080')
    monkeypatch.setenv('GRADES_URL', 'http://grades:8080')
    monkeypatch.setenv('NOTIFICATIONS_URL', 'http://notifications:8080')
    monkeypatch.setenv('JWKS_URI', 'http://auth-and-user:8080/.well-known/jwks.json')
    monkeypatch.setenv('JWT_ISSUER', 'https://auth.local')
    monkeypatch.setenv('JWT_AUDIENCE', 'api-gateway')


def build_token(pem):
    now = int(time.time())
    return jwt.encode({'sub': 'u1', 'roles': ['r1'], 'iss': 'https://auth.local', 'aud': 'api-gateway', 'exp': now + 600}, pem, algorithm='RS256', headers={'kid': 'test'})


@respx.mock
def test_get_retries_on_timeout(monkeypatch):
    setup_env(monkeypatch)
    # JWKS
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.hazmat.primitives import serialization
    from jose.utils import base64url_encode
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    pem = key.private_bytes(encoding=serialization.Encoding.PEM, format=serialization.PrivateFormat.TraditionalOpenSSL, encryption_algorithm=serialization.NoEncryption()).decode()
    numbers = key.public_key().public_numbers()
    e = base64url_encode(numbers.e.to_bytes((numbers.e.bit_length() + 7) // 8, 'big')).decode()
    n = base64url_encode(numbers.n.to_bytes((numbers.n.bit_length() + 7) // 8, 'big')).decode()
    respx.get('http://auth-and-user:8080/.well-known/jwks.json').mock(return_value=httpx.Response(200, json={'keys': [{'kty':'RSA','e':e,'n':n,'alg':'RS256','use':'sig','kid':'test'}]}))

    calls = {'n': 0}
    def side_effect(request):
        if calls['n'] == 0:
            calls['n'] += 1
            raise httpx.ConnectTimeout("timeout")
        return httpx.Response(200, json={'ok': True})

    respx.get('http://academic:8080/v1/academic/test').mock(side_effect=side_effect)
    app = create_app()
    client = TestClient(app)
    token = build_token(pem)
    r = client.get('/v1/academic/test', headers={'Authorization': f'Bearer {token}'})
    assert r.status_code == 200
    assert calls['n'] == 1

