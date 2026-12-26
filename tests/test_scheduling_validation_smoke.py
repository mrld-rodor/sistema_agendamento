"""Smoke test A7.2a — validação em scheduling_routes."""
import pytest
from flask import Flask
from flask_jwt_extended import JWTManager, create_access_token

from routes.scheduling_routes import agendamentos_bp
from utils.error_handlers import register_error_handlers


@pytest.fixture
def app():
    a = Flask(__name__)
    a.config['TESTING'] = True
    a.config['JWT_SECRET_KEY'] = 'test-secret-key-for-tests-only-32bytes-minimum'
    a.config['FILIAL_ID'] = 1
    JWTManager(a)
    a.register_blueprint(agendamentos_bp, url_prefix='/agendamentos')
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


# ---------- POST /agendamentos ----------

def test_criar_agendamento_data_invalida_400(monkeypatch, client, admin_token):
    _mock_admin(monkeypatch)
    r = client.post(
        '/agendamentos',
        json={'cliente_id': 1, 'profissional_id': 1, 'servico_id': 1, 'data_hora': 'abc'},
        headers={'Authorization': f'Bearer {admin_token}'},
    )
    assert r.status_code == 400


def test_criar_agendamento_cliente_id_invalido_400(monkeypatch, client, admin_token):
    _mock_admin(monkeypatch)
    r = client.post(
        '/agendamentos',
        json={'cliente_id': 'abc', 'profissional_id': 1, 'servico_id': 1,
              'data_hora': '2026-05-10T10:00:00'},
        headers={'Authorization': f'Bearer {admin_token}'},
    )
    assert r.status_code == 400


def test_criar_agendamento_sem_body_400(monkeypatch, client, admin_token):
    _mock_admin(monkeypatch)
    r = client.post(
        '/agendamentos',
        json={},
        headers={'Authorization': f'Bearer {admin_token}'},
    )
    assert r.status_code == 400


def test_criar_agendamento_campos_faltando_400(monkeypatch, client, admin_token):
    _mock_admin(monkeypatch)
    r = client.post(
        '/agendamentos',
        json={'cliente_id': 1},
        headers={'Authorization': f'Bearer {admin_token}'},
    )
    assert r.status_code == 400
    assert 'profissional_id' in r.get_json()['erro']


# ---------- GET /agendamentos ----------

def test_listar_agendamentos_data_invalida_400(monkeypatch, client, admin_token):
    _mock_admin(monkeypatch)
    r = client.get(
        '/agendamentos?profissional_id=1&data=abc',
        headers={'Authorization': f'Bearer {admin_token}'},
    )
    assert r.status_code == 400


def test_listar_agendamentos_sem_params_400(monkeypatch, client, admin_token):
    _mock_admin(monkeypatch)
    r = client.get(
        '/agendamentos',
        headers={'Authorization': f'Bearer {admin_token}'},
    )
    assert r.status_code == 400


# ---------- GET /agendamentos/semana ----------

def test_agenda_semanal_data_invalida_400(monkeypatch, client, admin_token):
    _mock_admin(monkeypatch)
    r = client.get(
        '/agendamentos/semana?profissional_id=1&data_inicio=xyz',
        headers={'Authorization': f'Bearer {admin_token}'},
    )
    assert r.status_code == 400


# ---------- GET /agendamentos/mes ----------

def test_calendario_mes_invalido_400(monkeypatch, client, admin_token):
    _mock_admin(monkeypatch)
    r = client.get(
        '/agendamentos/mes?profissional_id=1&ano=2026&mes=99',
        headers={'Authorization': f'Bearer {admin_token}'},
    )
    assert r.status_code == 400


def test_calendario_mes_ano_invalido_400(monkeypatch, client, admin_token):
    _mock_admin(monkeypatch)
    r = client.get(
        '/agendamentos/mes?profissional_id=1&ano=abc&mes=5',
        headers={'Authorization': f'Bearer {admin_token}'},
    )
    assert r.status_code == 400


# ---------- GET /agendamentos/horarios-livres ----------

def test_horarios_livres_data_invalida_400(client):
    r = client.get('/agendamentos/horarios-livres?profissional_id=1&data=xyz')
    assert r.status_code == 400


def test_horarios_livres_sem_params_400(client):
    r = client.get('/agendamentos/horarios-livres')
    assert r.status_code == 400


def test_horarios_livres_duracao_negativa_400(client):
    r = client.get('/agendamentos/horarios-livres?profissional_id=1&data=2026-05-10&duracao=-5')
    assert r.status_code == 400