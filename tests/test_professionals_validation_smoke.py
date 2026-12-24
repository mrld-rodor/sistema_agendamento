"""Smoke test A7.2c — validação em professionals_routes."""
import pytest
from flask import Flask
from flask_jwt_extended import JWTManager, create_access_token

from routes.professionals_routes import profissionais_bp
from utils.error_handlers import register_error_handlers


@pytest.fixture
def app():
    a = Flask(__name__)
    a.config['TESTING'] = True
    a.config['JWT_SECRET_KEY'] = 'test-secret-key-for-tests-only-32bytes-minimum'
    JWTManager(a)
    a.register_blueprint(profissionais_bp, url_prefix='/profissionais')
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


def test_criar_profissional_nome_vazio_400(monkeypatch, client, admin_token):
    _mock_admin(monkeypatch)
    r = client.post(
        '/profissionais',
        json={'nome': '', 'especialidade': 'Dentista'},
        headers={'Authorization': f'Bearer {admin_token}'},
    )
    assert r.status_code == 400


def test_criar_profissional_intervalo_negativo_400(monkeypatch, client, admin_token):
    _mock_admin(monkeypatch)
    r = client.post(
        '/profissionais',
        json={'nome': 'X', 'especialidade': 'Dentista', 'intervalo_minutos': -1},
        headers={'Authorization': f'Bearer {admin_token}'},
    )
    assert r.status_code == 400


def test_criar_profissional_intervalo_acima_120_400(monkeypatch, client, admin_token):
    _mock_admin(monkeypatch)
    r = client.post(
        '/profissionais',
        json={'nome': 'X', 'especialidade': 'Dentista', 'intervalo_minutos': 500},
        headers={'Authorization': f'Bearer {admin_token}'},
    )
    assert r.status_code == 400


def test_criar_profissional_sem_body_400(monkeypatch, client, admin_token):
    _mock_admin(monkeypatch)
    r = client.post(
        '/profissionais',
        json={},
        headers={'Authorization': f'Bearer {admin_token}'},
    )
    assert r.status_code == 400


def test_put_profissional_ativo_string_400(monkeypatch, client, admin_token):
    _mock_admin(monkeypatch)
    from dao.professional_dao import ProfissionalDAO
    monkeypatch.setattr(ProfissionalDAO, 'buscar_por_id', staticmethod(
        lambda id, filial_id=None: {'id': id, 'filial_id': filial_id}
    ))

    r = client.put(
        '/profissionais/1',
        json={'ativo': 'true'},
        headers={'Authorization': f'Bearer {admin_token}'},
    )
    assert r.status_code == 400
    assert 'booleano' in r.get_json()['erro'].lower()


def test_put_profissional_nome_vazio_400(monkeypatch, client, admin_token):
    _mock_admin(monkeypatch)
    from dao.professional_dao import ProfissionalDAO
    monkeypatch.setattr(ProfissionalDAO, 'buscar_por_id', staticmethod(
        lambda id, filial_id=None: {'id': id, 'filial_id': filial_id}
    ))

    r = client.put(
        '/profissionais/1',
        json={'nome': ''},
        headers={'Authorization': f'Bearer {admin_token}'},
    )
    assert r.status_code == 400