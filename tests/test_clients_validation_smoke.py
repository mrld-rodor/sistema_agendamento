"""Smoke test A7.2d — validação em clients_routes."""
import pytest
from flask import Flask
from flask_jwt_extended import JWTManager, create_access_token

from routes.clients_routes import clientes_bp
from utils.error_handlers import register_error_handlers


@pytest.fixture
def app():
    a = Flask(__name__)
    a.config['TESTING'] = True
    a.config['JWT_SECRET_KEY'] = 'test-secret-key-for-tests-only-32bytes-minimum'
    JWTManager(a)
    a.register_blueprint(clientes_bp, url_prefix='/clientes')
    register_error_handlers(a)
    return a


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def admin_token(app):
    with app.app_context():
        return create_access_token(identity='1')


def _mock_admin(monkeypatch):
    from dao.user_dao import UsuarioDAO
    monkeypatch.setattr(UsuarioDAO, 'buscar_por_id', staticmethod(
        lambda uid: {'id': 1, 'tipo': 'admin', 'profissional_id': None,
                     'cliente_id': None, 'ativo': True, 'filial_id': 1}
    ))


def test_criar_cliente_nome_vazio_400(monkeypatch, client, admin_token):
    _mock_admin(monkeypatch)
    r = client.post(
        '/clientes',
        json={'nome': ''},
        headers={'Authorization': f'Bearer {admin_token}'},
    )
    assert r.status_code == 400


def test_criar_cliente_sem_nome_400(monkeypatch, client, admin_token):
    _mock_admin(monkeypatch)
    r = client.post(
        '/clientes',
        json={'email': 'x@x.com'},
        headers={'Authorization': f'Bearer {admin_token}'},
    )
    assert r.status_code == 400


def test_criar_cliente_sem_body_400(monkeypatch, client, admin_token):
    _mock_admin(monkeypatch)
    r = client.post(
        '/clientes',
        json={},
        headers={'Authorization': f'Bearer {admin_token}'},
    )
    assert r.status_code == 400


def test_put_cliente_nome_vazio_400(monkeypatch, client, admin_token):
    _mock_admin(monkeypatch)
    from dao.client_dao import ClienteDAO
    monkeypatch.setattr(ClienteDAO, 'buscar_por_id', staticmethod(
        lambda id, filial_id: {'id': id, 'filial_id': filial_id}
    ))

    r = client.put(
        '/clientes/1',
        json={'nome': ''},
        headers={'Authorization': f'Bearer {admin_token}'},
    )
    assert r.status_code == 400


def test_put_cliente_email_vazio_ok(monkeypatch, client, admin_token):
    """Email vazio é válido (allow_empty=True)."""
    _mock_admin(monkeypatch)
    from dao.client_dao import ClienteDAO
    monkeypatch.setattr(ClienteDAO, 'buscar_por_id', staticmethod(
        lambda id, filial_id: {'id': id, 'filial_id': filial_id}
    ))
    monkeypatch.setattr(ClienteDAO, 'atualizar', staticmethod(
        lambda id, d, filial_id=None, **k: True
    ))

    r = client.put(
        '/clientes/1',
        json={'email': ''},
        headers={'Authorization': f'Bearer {admin_token}'},
    )
    assert r.status_code == 200