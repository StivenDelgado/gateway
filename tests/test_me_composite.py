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


@respx.mock
def test_me_composite_and_etag(monkeypatch):
    setup_env(monkeypatch)
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.hazmat.primitives import serialization
    from jose.utils import base64url_encode
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    pem = key.private_bytes(encoding=serialization.Encoding.PEM, format=serialization.PrivateFormat.TraditionalOpenSSL, encryption_algorithm=serialization.NoEncryption()).decode()
    numbers = key.public_key().public_numbers()
    e = base64url_encode(numbers.e.to_bytes((numbers.e.bit_length() + 7) // 8, 'big')).decode()
    n = base64url_encode(numbers.n.to_bytes((numbers.n.bit_length() + 7) // 8, 'big')).decode()
    respx.get('http://auth-and-user:8080/.well-known/jwks.json').mock(return_value=httpx.Response(200, json={'keys': [{'kty':'RSA','e':e,'n':n,'alg':'RS256','use':'sig','kid':'test'}]}))

    # Upstreams
    respx.get('http://auth-and-user:8080/v1/users/u1').mock(return_value=httpx.Response(200, json={'id': 'u1'}))
    respx.get('http://academic:8080/v1/academic/enrollments', params={'userId':'u1'}).mock(return_value=httpx.Response(200, json={'items':[1,2,3]}))
    respx.get('http://grades:8080/v1/grades', params={'userId':'u1'}).mock(return_value=httpx.Response(200, json={'items':[{'g':1},{'g':2},{'g':3},{'g':4},{'g':5},{'g':6}]}))

    app = create_app()
    client = TestClient(app)
    now = int(time.time())
    token = jwt.encode({'sub': 'u1', 'roles': ['student'], 'iss': 'https://auth.local', 'aud': 'api-gateway', 'exp': now + 600}, pem, algorithm='RS256', headers={'kid':'test'})

    r1 = client.get('/v1/me', headers={'Authorization': f'Bearer {token}'})
    assert r1.status_code == 200
    etag = r1.headers.get('etag')
    assert etag
    body = r1.json()
    assert body['user']['id'] == 'u1'
    assert body['academicSummary']['count'] == 3
    assert len(body['lastGrades']) == 5

    r2 = client.get('/v1/me', headers={'Authorization': f'Bearer {token}', 'If-None-Match': etag})
    assert r2.status_code == 304

