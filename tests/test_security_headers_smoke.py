"""Smoke test C8 — security headers."""
import pytest
from flask import Flask

from utils.security_headers import register_security_headers, CSP


@pytest.fixture
def app():
    a = Flask(__name__)
    a.config['TESTING'] = True
    register_security_headers(a)

    @a.route('/ping')
    def ping():
        return 'pong'

    return a


@pytest.fixture
def client(app):
    return app.test_client()


def test_x_content_type_options(client):
    r = client.get('/ping')
    assert r.headers['X-Content-Type-Options'] == 'nosniff'


def test_x_frame_options(client):
    r = client.get('/ping')
    assert r.headers['X-Frame-Options'] == 'DENY'


def test_referrer_policy(client):
    r = client.get('/ping')
    assert r.headers['Referrer-Policy'] == 'strict-origin-when-cross-origin'


def test_permissions_policy(client):
    r = client.get('/ping')
    pp = r.headers['Permissions-Policy']
    assert 'camera=()' in pp
    assert 'microphone=()' in pp
    assert 'geolocation=()' in pp


def test_csp_present(client):
    r = client.get('/ping')
    assert 'Content-Security-Policy' in r.headers
    assert r.headers['Content-Security-Policy'] == CSP


def test_csp_contains_key_directives(client):
    r = client.get('/ping')
    csp = r.headers['Content-Security-Policy']
    assert "default-src 'self'" in csp
    assert "frame-ancestors 'none'" in csp
    assert "object-src 'none'" in csp
    assert "base-uri 'self'" in csp
    assert "form-action 'self'" in csp
    assert "https://cdn.tailwindcss.com" in csp


def test_hsts_not_set_in_http(client):
    r = client.get('/ping')
    assert 'Strict-Transport-Security' not in r.headers


def test_hsts_set_in_https(app):
    client = app.test_client()
    r = client.get('/ping', base_url='https://localhost')
    assert 'Strict-Transport-Security' in r.headers
    assert 'max-age=31536000' in r.headers['Strict-Transport-Security']


def test_404_also_has_headers(client):
    """404 (via handler) também recebe security headers — after_request roda."""
    r = client.get('/nao-existe')
    assert r.status_code == 404
    assert r.headers['X-Content-Type-Options'] == 'nosniff'
    assert 'Content-Security-Policy' in r.headers