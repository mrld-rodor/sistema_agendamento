"""Smoke test — GET /public/filiais-ativas."""
import pytest
from flask import Flask
from routes.public_routes import public_bp
from utils.error_handlers import register_error_handlers


@pytest.fixture
def app():
    a = Flask(__name__)
    a.config['TESTING'] = True
    a.register_blueprint(public_bp, url_prefix='/public')
    register_error_handlers(a)
    return a


@pytest.fixture
def client(app):
    return app.test_client()


def test_filiais_ativas_retorna_lista(monkeypatch, client):
    """Retorna filiais ativas (id, nome, slug)."""
    class FakeCursor:
        def execute(self, *a, **k): pass
        def fetchall(self):
            return [
                {'id': 1, 'nome': 'Filial Principal', 'slug': 'principal'},
            ]
        def close(self): pass
    class FakeConn:
        def cursor(self, dictionary=False): return FakeCursor()
        def close(self): pass

    monkeypatch.setattr('database.connection.get_connection', lambda: FakeConn())

    r = client.get('/public/filiais-ativas')
    assert r.status_code == 200
    data = r.get_json()
    assert len(data) == 1
    assert data[0]['slug'] == 'principal'
    assert data[0]['nome'] == 'Filial Principal'


def test_filiais_ativas_multiplas(monkeypatch, client):
    """Suporta múltiplas filiais (prep para multi-filial real)."""
    class FakeCursor:
        def execute(self, *a, **k): pass
        def fetchall(self):
            return [
                {'id': 1, 'nome': 'Filial Principal', 'slug': 'principal'},
                {'id': 2, 'nome': 'Filial Lisboa', 'slug': 'lisboa'},
            ]
        def close(self): pass
    class FakeConn:
        def cursor(self, dictionary=False): return FakeCursor()
        def close(self): pass

    monkeypatch.setattr('database.connection.get_connection', lambda: FakeConn())

    r = client.get('/public/filiais-ativas')
    assert r.status_code == 200
    data = r.get_json()
    assert len(data) == 2
    assert data[1]['slug'] == 'lisboa'