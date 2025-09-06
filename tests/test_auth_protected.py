from fastapi.testclient import TestClient
import respx
import httpx
from jose import jwk
from jose.utils import base64url_encode
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import serialization
from jose import jwt
import time

from app.main import create_app


def generate_rsa_jwk():
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    private_pem = key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.TraditionalOpenSSL,
        encryption_algorithm=serialization.NoEncryption(),
    )
    public = key.public_key()
    numbers = public.public_numbers()
    e = base64url_encode(numbers.e.to_bytes((numbers.e.bit_length() + 7) // 8, 'big'))
    n = base64url_encode(numbers.n.to_bytes((numbers.n.bit_length() + 7) // 8, 'big'))
    jwk_pub = {"kty": "RSA", "e": e.decode(), "n": n.decode(), "alg": "RS256", "use": "sig", "kid": "test"}
    return key, private_pem.decode(), jwk_pub


def setup_env(monkeypatch):
    monkeypatch.setenv('AUTH_AND_USER_URL', 'http://auth-and-user:8080')
    monkeypatch.setenv('ACADEMIC_URL', 'http://academic:8080')
    monkeypatch.setenv('GRADES_URL', 'http://grades:8080')
    monkeypatch.setenv('NOTIFICATIONS_URL', 'http://notifications:8080')
    monkeypatch.setenv('JWKS_URI', 'http://auth-and-user:8080/.well-known/jwks.json')
    monkeypatch.setenv('JWT_ISSUER', 'https://auth.local')
    monkeypatch.setenv('JWT_AUDIENCE', 'api-gateway')


@respx.mock
def test_protected_requires_token(monkeypatch):
    setup_env(monkeypatch)
    app = create_app()
    client = TestClient(app)
    r = client.get('/v1/users/abc')
    assert r.status_code == 401


@respx.mock
def test_accepts_valid_token_and_injects_headers(monkeypatch):
    setup_env(monkeypatch)
    key, pem, jwk_pub = generate_rsa_jwk()
    respx.get('http://auth-and-user:8080/.well-known/jwks.json').mock(return_value=httpx.Response(200, json={'keys': [jwk_pub]}))
    # Mock upstream echo
    cap = {}
    def capture_request(request):
        cap['headers'] = dict(request.headers)
        return httpx.Response(200, json={'id': 'user-123'})
    respx.get('http://auth-and-user:8080/v1/users/user-123').mock(side_effect=capture_request)

    app = create_app()
    client = TestClient(app)
    now = int(time.time())
    token = jwt.encode({'sub': 'user-123', 'roles': ['student'], 'iss': 'https://auth.local', 'aud': 'api-gateway', 'exp': now + 600}, pem, algorithm='RS256', headers={'kid': 'test'})

    r = client.get('/v1/users/user-123', headers={'Authorization': f'Bearer {token}'})
    assert r.status_code == 200
    assert cap['headers'].get('x-user-id') == 'user-123'
    assert cap['headers'].get('x-user-roles') == 'student'
    assert cap['headers'].get('x-request-id')

