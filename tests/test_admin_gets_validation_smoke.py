"""Smoke test A7.2e — validação em admin_routes (GETs)."""
import pytest
from flask import Flask
from flask_jwt_extended import JWTManager, create_access_token

from routes.admin_routes import admin_bp
from utils.error_handlers import register_error_handlers


@pytest.fixture
def app():
    a = Flask(__name__)
    a.config['TESTING'] = True
    a.config['JWT_SECRET_KEY'] = 'test-secret-key-for-tests-only-32bytes-minimum'
    JWTManager(a)
    a.register_blueprint(admin_bp, url_prefix='/admin')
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
                     'cliente_id': None, 'ativo': True}
    ))


def test_admin_agendamentos_profissional_id_invalido_400(monkeypatch, client, admin_token):
    _mock_admin(monkeypatch)
    r = client.get(
        '/admin/agendamentos?profissional_id=abc',
        headers={'Authorization': f'Bearer {admin_token}'},
    )
    assert r.status_code == 400


def test_admin_agendamentos_data_invalida_400(monkeypatch, client, admin_token):
    _mock_admin(monkeypatch)
    r = client.get(
        '/admin/agendamentos?data=xyz',
        headers={'Authorization': f'Bearer {admin_token}'},
    )
    assert r.status_code == 400


def test_admin_agenda_sem_params_400(monkeypatch, client, admin_token):
    _mock_admin(monkeypatch)
    r = client.get(
        '/admin/agenda',
        headers={'Authorization': f'Bearer {admin_token}'},
    )
    assert r.status_code == 400


def test_admin_agenda_data_invalida_400(monkeypatch, client, admin_token):
    _mock_admin(monkeypatch)
    r = client.get(
        '/admin/agenda?profissional_id=1&data=xyz',
        headers={'Authorization': f'Bearer {admin_token}'},
    )
    assert r.status_code == 400


def test_admin_bloqueios_sem_profissional_id_400(monkeypatch, client, admin_token):
    _mock_admin(monkeypatch)
    r = client.get(
        '/admin/bloqueios',
        headers={'Authorization': f'Bearer {admin_token}'},
    )
    assert r.status_code == 400


def test_admin_bloqueios_profissional_id_invalido_400(monkeypatch, client, admin_token):
    _mock_admin(monkeypatch)
    r = client.get(
        '/admin/bloqueios?profissional_id=abc',
        headers={'Authorization': f'Bearer {admin_token}'},
    )
    assert r.status_code == 400