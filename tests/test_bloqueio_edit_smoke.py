"""Smoke test — PUT /bloqueios/{dia,horario,recorrente}/<id>."""
import pytest
from flask import Flask
from flask_jwt_extended import JWTManager, create_access_token
from mysql.connector.errors import get_mysql_exception

from routes.blocked_routes import bloqueios_bp
from utils.error_handlers import register_error_handlers


@pytest.fixture
def app():
    a = Flask(__name__)
    a.config['TESTING'] = True
    a.config['JWT_SECRET_KEY'] = 'test-secret-key-for-tests-only-32bytes-minimum'
    JWTManager(a)
    a.register_blueprint(bloqueios_bp, url_prefix='/bloqueios')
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


def _mock_profissional(monkeypatch, prof_id):
    from dao.user_dao import UsuarioDAO
    monkeypatch.setattr(UsuarioDAO, 'buscar_por_id', staticmethod(
        lambda uid: {'id': 10, 'tipo': 'profissional', 'profissional_id': prof_id,
                     'cliente_id': None, 'ativo': True}
    ))


def _mock_bloqueio_dia(monkeypatch, prof_id=1):
    from dao.blocked_dao import BloqueioDAO
    monkeypatch.setattr(BloqueioDAO, 'buscar_bloqueio_dia_por_id', staticmethod(
        lambda id: {'id': id, 'profissional_id': prof_id, 'data': '2026-05-01', 'motivo': 'Antigo'}
    ))


def _mock_bloqueio_horario(monkeypatch, prof_id=1):
    from dao.blocked_dao import BloqueioDAO
    monkeypatch.setattr(BloqueioDAO, 'buscar_bloqueio_horario_por_id', staticmethod(
        lambda id: {'id': id, 'profissional_id': prof_id, 'data': '2026-05-01',
                    'hora_inicio': '12:00:00', 'hora_fim': '13:00:00', 'motivo': 'Antigo'}
    ))


def _mock_bloqueio_recorrente(monkeypatch, prof_id=1):
    from dao.blocked_dao import BloqueioDAO
    monkeypatch.setattr(BloqueioDAO, 'buscar_bloqueio_recorrente_por_id', staticmethod(
        lambda id: {'id': id, 'profissional_id': prof_id, 'dia_semana': 0,
                    'hora_inicio': '12:00:00', 'hora_fim': '13:00:00',
                    'data_inicio': None, 'data_fim': None, 'motivo': 'Antigo'}
    ))


# ---------- PUT /bloqueios/dia/<id> ----------

def test_admin_edita_dia(monkeypatch, client, admin_token):
    _mock_admin(monkeypatch)
    _mock_bloqueio_dia(monkeypatch, prof_id=1)

    from dao.blocked_dao import BloqueioDAO
    chamadas = []
    def fake(bloqueio_id, data, motivo=None):
        chamadas.append((bloqueio_id, data, motivo))
    monkeypatch.setattr(BloqueioDAO, 'atualizar_dia', staticmethod(fake))

    r = client.put(
        '/bloqueios/dia/5',
        json={'data': '2026-06-15', 'motivo': 'Novo motivo'},
        headers={'Authorization': f'Bearer {admin_token}'},
    )
    assert r.status_code == 200
    assert len(chamadas) == 1
    bid, dt, mt = chamadas[0]
    assert bid == 5
    assert str(dt) == '2026-06-15'
    assert mt == 'Novo motivo'


def test_profissional_edita_proprio_dia(monkeypatch, client, app):
    _mock_profissional(monkeypatch, prof_id=7)
    _mock_bloqueio_dia(monkeypatch, prof_id=7)

    from dao.blocked_dao import BloqueioDAO
    monkeypatch.setattr(BloqueioDAO, 'atualizar_dia', staticmethod(lambda *a, **k: None))

    with app.app_context():
        token = create_access_token(identity='10')

    r = client.put(
        '/bloqueios/dia/5',
        json={'data': '2026-06-15'},
        headers={'Authorization': f'Bearer {token}'},
    )
    assert r.status_code == 200


def test_profissional_nao_edita_bloqueio_alheio(monkeypatch, client, app):
    _mock_profissional(monkeypatch, prof_id=7)
    _mock_bloqueio_dia(monkeypatch, prof_id=99)  # bloqueio de outro profissional

    with app.app_context():
        token = create_access_token(identity='10')

    r = client.put(
        '/bloqueios/dia/5',
        json={'data': '2026-06-15'},
        headers={'Authorization': f'Bearer {token}'},
    )
    assert r.status_code == 403


def test_edit_dia_data_invalida_400(monkeypatch, client, admin_token):
    _mock_admin(monkeypatch)
    _mock_bloqueio_dia(monkeypatch, prof_id=1)

    r = client.put(
        '/bloqueios/dia/5',
        json={'data': 'abc'},
        headers={'Authorization': f'Bearer {admin_token}'},
    )
    assert r.status_code == 400


def test_edit_dia_inexistente_404(monkeypatch, client, admin_token):
    _mock_admin(monkeypatch)
    from dao.blocked_dao import BloqueioDAO
    monkeypatch.setattr(BloqueioDAO, 'buscar_bloqueio_dia_por_id', staticmethod(lambda id: None))

    r = client.put(
        '/bloqueios/dia/999',
        json={'data': '2026-06-15'},
        headers={'Authorization': f'Bearer {admin_token}'},
    )
    assert r.status_code == 404


def test_edit_dia_conflito_unique_409(monkeypatch, client, admin_token):
    _mock_admin(monkeypatch)
    _mock_bloqueio_dia(monkeypatch, prof_id=1)

    from dao.blocked_dao import BloqueioDAO
    def boom(*a, **k):
        raise get_mysql_exception(
            1062, "Duplicate entry for key 'profissional_id'", sqlstate="23000"
        )
    monkeypatch.setattr(BloqueioDAO, 'atualizar_dia', staticmethod(boom))

    r = client.put(
        '/bloqueios/dia/5',
        json={'data': '2026-06-15'},
        headers={'Authorization': f'Bearer {admin_token}'},
    )
    assert r.status_code == 409
    assert 'bloqueio' in r.get_json()['erro'].lower()


# ---------- PUT /bloqueios/horario/<id> ----------

def test_admin_edita_horario(monkeypatch, client, admin_token):
    _mock_admin(monkeypatch)
    _mock_bloqueio_horario(monkeypatch, prof_id=1)

    from dao.blocked_dao import BloqueioDAO
    chamadas = []
    def fake(bloqueio_id, data, hora_inicio, hora_fim, motivo=None):
        chamadas.append((bloqueio_id, data, hora_inicio, hora_fim, motivo))
    monkeypatch.setattr(BloqueioDAO, 'atualizar_horario', staticmethod(fake))

    r = client.put(
        '/bloqueios/horario/5',
        json={'data': '2026-06-15', 'hora_inicio': '14:00',
              'hora_fim': '16:00', 'motivo': 'Reunião'},
        headers={'Authorization': f'Bearer {admin_token}'},
    )
    assert r.status_code == 200
    assert chamadas[0][2].strftime('%H:%M') == '14:00'
    assert chamadas[0][3].strftime('%H:%M') == '16:00'


def test_edit_horario_ordem_invertida_400(monkeypatch, client, admin_token):
    _mock_admin(monkeypatch)
    _mock_bloqueio_horario(monkeypatch, prof_id=1)

    r = client.put(
        '/bloqueios/horario/5',
        json={'data': '2026-06-15', 'hora_inicio': '16:00', 'hora_fim': '14:00'},
        headers={'Authorization': f'Bearer {admin_token}'},
    )
    assert r.status_code == 400


# ---------- PUT /bloqueios/recorrente/<id> ----------

def test_admin_edita_recorrente(monkeypatch, client, admin_token):
    _mock_admin(monkeypatch)
    _mock_bloqueio_recorrente(monkeypatch, prof_id=1)

    from dao.blocked_dao import BloqueioDAO
    chamadas = []
    def fake(*args, **kwargs):
        chamadas.append((args, kwargs))
    monkeypatch.setattr(BloqueioDAO, 'atualizar_recorrente', staticmethod(fake))

    r = client.put(
        '/bloqueios/recorrente/5',
        json={'dia_semana': 3, 'hora_inicio': '15:00', 'hora_fim': '17:00'},
        headers={'Authorization': f'Bearer {admin_token}'},
    )
    assert r.status_code == 200
    assert chamadas[0][0][1] == 3  # dia_semana


def test_edit_recorrente_dia_semana_invalido_400(monkeypatch, client, admin_token):
    _mock_admin(monkeypatch)
    _mock_bloqueio_recorrente(monkeypatch, prof_id=1)

    r = client.put(
        '/bloqueios/recorrente/5',
        json={'dia_semana': 99, 'hora_inicio': '08:00', 'hora_fim': '10:00'},
        headers={'Authorization': f'Bearer {admin_token}'},
    )
    assert r.status_code == 400