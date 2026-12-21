"""Smoke test C9 — rate limiting."""
import pytest
from flask import Flask
from flask_jwt_extended import JWTManager, create_access_token

from routes.auth_routes import auth_bp
from utils.error_handlers import register_error_handlers
from utils.rate_limit import limiter, init_limiter


@pytest.fixture
def app_enabled(monkeypatch):
    """App com rate limit ATIVO (TESTING=True mas RATELIMIT_ENABLED=true)."""
    monkeypatch.setenv('RATELIMIT_ENABLED', 'true')
    monkeypatch.setenv('RATELIMIT_STORAGE_URI', 'memory://')

    a = Flask(__name__)
    a.config['TESTING'] = True
    a.config['JWT_SECRET_KEY'] = 'test-secret-key-for-tests-only-32bytes-minimum'
    JWTManager(a)
    a.register_blueprint(auth_bp, url_prefix='/auth')
    register_error_handlers(a)
    init_limiter(a)
    limiter.reset()
    yield a
    limiter.reset()


@pytest.fixture
def client_enabled(app_enabled):
    return app_enabled.test_client()


def test_login_rate_limit_5_per_minute(client_enabled, monkeypatch):
    """6 POSTs em /auth/login → 6º é 429."""
    from dao.user_dao import UsuarioDAO
    monkeypatch.setattr(UsuarioDAO, 'autenticar', staticmethod(lambda e, s: None))

    for i in range(5):
        r = client_enabled.post(
            '/auth/login',
            json={'email': 'x@x.com', 'senha': 'wrong'},
        )
        assert r.status_code == 401, \
            f"chamada {i+1}: esperado 401, veio {r.status_code}"

    r = client_enabled.post(
        '/auth/login',
        json={'email': 'x@x.com', 'senha': 'wrong'},
    )
    assert r.status_code == 429
    data = r.get_json()
    assert 'erro' in data
    assert 'muitas' in data['erro'].lower() or 'muitas requisições' in data['erro'].lower()


def test_login_diferentes_ips_contadores_independentes(app_enabled, monkeypatch):
    """Dois IPs diferentes têm contadores separados — 5 para cada."""
    from dao.user_dao import UsuarioDAO
    monkeypatch.setattr(UsuarioDAO, 'autenticar', staticmethod(lambda e, s: None))

    # IP 1: 5 requests
    for _ in range(5):
        r = app_enabled.test_client().post(
            '/auth/login',
            json={'email': 'x@x.com', 'senha': 'wrong'},
            environ_base={'REMOTE_ADDR': '1.1.1.1'},
        )
        assert r.status_code == 401

    # IP 2: ainda tem crédito
    r = app_enabled.test_client().post(
        '/auth/login',
        json={'email': 'x@x.com', 'senha': 'wrong'},
        environ_base={'REMOTE_ADDR': '2.2.2.2'},
    )
    assert r.status_code == 401  # não é 429


def test_registro_cliente_rate_limit(client_enabled, monkeypatch):
    """11 POSTs em /auth/registro/cliente → 11º é 429."""
    from dao.user_dao import UsuarioDAO
    from dao.client_dao import ClienteDAO
    monkeypatch.setattr(UsuarioDAO, 'buscar_por_email', staticmethod(lambda e: None))
    monkeypatch.setattr(ClienteDAO, 'criar', staticmethod(lambda *a, **k: 1))
    monkeypatch.setattr(UsuarioDAO, 'criar', staticmethod(lambda **k: 2))

    class FakeCursor:
        def execute(self, *a, **k): pass
        def close(self): pass
    class FakeConn:
        def cursor(self, dictionary=False): return FakeCursor()
        def commit(self): pass
        def rollback(self): pass
        def close(self): pass
    monkeypatch.setattr('utils.db.get_connection', lambda: FakeConn())

    for i in range(10):
        r = client_enabled.post(
            '/auth/registro/cliente',
            json={'nome': 'X', 'email': f'x{i}@x.com', 'senha': 'pw'},
        )
        assert r.status_code == 201, \
            f"chamada {i+1}: esperado 201, veio {r.status_code}"

    r = client_enabled.post(
        '/auth/registro/cliente',
        json={'nome': 'X', 'email': 'x11@x.com', 'senha': 'pw'},
    )
    assert r.status_code == 429


def test_rate_limit_desabilitado_em_testing(monkeypatch):
    """Com TESTING=True e sem RATELIMIT_ENABLED, rate limit fica off."""
    monkeypatch.delenv('RATELIMIT_ENABLED', raising=False)
    monkeypatch.delenv('RATELIMIT_STORAGE_URI', raising=False)

    a = Flask(__name__)
    a.config['TESTING'] = True
    a.config['JWT_SECRET_KEY'] = 'test-secret-key-for-tests-only-32bytes-minimum'
    JWTManager(a)
    a.register_blueprint(auth_bp, url_prefix='/auth')
    register_error_handlers(a)
    init_limiter(a)
    limiter.reset()

    from dao.user_dao import UsuarioDAO
    monkeypatch.setattr(UsuarioDAO, 'autenticar', staticmethod(lambda e, s: None))

    client = a.test_client()
    for i in range(10):
        r = client.post(
            '/auth/login',
            json={'email': 'x@x.com', 'senha': 'wrong'},
        )
        # Sem rate limit, todas as 10 chegam ao handler (401)
        assert r.status_code == 401, \
            f"chamada {i+1} bloqueada com {r.status_code} — rate limit deveria estar off"


def test_rate_limit_headers_presentes_em_429(client_enabled, monkeypatch):
    """Resposta 429 deve conter headers X-RateLimit-*."""
    from dao.user_dao import UsuarioDAO
    monkeypatch.setattr(UsuarioDAO, 'autenticar', staticmethod(lambda e, s: None))

    for _ in range(5):
        client_enabled.post(
            '/auth/login',
            json={'email': 'x@x.com', 'senha': 'wrong'},
        )
    r = client_enabled.post(
        '/auth/login',
        json={'email': 'x@x.com', 'senha': 'wrong'},
    )
    assert r.status_code == 429
    # Pelo menos algum header de rate limit deve estar presente
    has_rl_header = any(
        h.lower().startswith('x-ratelimit') for h in r.headers.keys()
    )
    assert has_rl_header, \
        f"Nenhum header X-RateLimit-* encontrado: {list(r.headers.keys())}"