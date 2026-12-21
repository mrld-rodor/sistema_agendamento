"""Smoke test A7 — validação de input nas rotas de bloqueio."""
from datetime import date, time
import pytest
from flask import Flask
from flask_jwt_extended import JWTManager, create_access_token

from routes.blocked_routes import bloqueios_bp
from routes.admin_routes import admin_bp
from utils.error_handlers import register_error_handlers


def _make_app(bp, prefix, monkeypatch):
    a = Flask(__name__)
    a.config['TESTING'] = True
    a.config['JWT_SECRET_KEY'] = 'test-secret-key-for-tests-only-32bytes-minimum'
    JWTManager(a)
    a.register_blueprint(bp, url_prefix=prefix)
    register_error_handlers(a)

    from dao.user_dao import UsuarioDAO
    monkeypatch.setattr(UsuarioDAO, 'buscar_por_id', staticmethod(
        lambda uid: {'id': 1, 'tipo': 'admin', 'profissional_id': None,
                     'cliente_id': None, 'ativo': True}
    ))

    # NEW (C3.c): mock DB para db_cursor usar; retorna profissional "existe"
    class FakeCursor:
        lastrowid = 42
        def execute(self, *a, **k): pass
        def fetchone(self): return (1,)
        def close(self): pass
    class FakeConn:
        def cursor(self, dictionary=False): return FakeCursor()
        def commit(self): pass
        def rollback(self): pass
        def close(self): pass
    monkeypatch.setattr('utils.db.get_connection', lambda: FakeConn())

    return a


@pytest.fixture
def blocked_client(monkeypatch):
    return _make_app(bloqueios_bp, '/bloqueios', monkeypatch).test_client()


@pytest.fixture
def blocked_token(monkeypatch):
    a = _make_app(bloqueios_bp, '/bloqueios', monkeypatch)
    with a.app_context():
        return create_access_token(identity='1')


@pytest.fixture
def admin_client(monkeypatch):
    return _make_app(admin_bp, '/admin', monkeypatch).test_client()


@pytest.fixture
def admin_token(monkeypatch):
    a = _make_app(admin_bp, '/admin', monkeypatch)
    with a.app_context():
        return create_access_token(identity='1')


# ---------- blocked_routes.py ----------

def test_bloquear_dia_data_invalida_400(blocked_client, blocked_token):
    r = blocked_client.post(
        '/bloqueios/bloquear-dia',
        json={'profissional_id': 1, 'data': 'abc'},
        headers={'Authorization': f'Bearer {blocked_token}'},
    )
    assert r.status_code == 400
    assert 'data' in r.get_json()['erro'].lower()


def test_bloquear_dia_valido_201(blocked_client, blocked_token, monkeypatch):
    from dao.blocked_dao import BloqueioDAO
    chamadas = []
    def fake(*args, **kwargs):
        chamadas.append(args)
        return 42
    monkeypatch.setattr(BloqueioDAO, 'bloquear_dia', staticmethod(fake))

    r = blocked_client.post(
        '/bloqueios/bloquear-dia',
        json={'profissional_id': 1, 'data': '2024-05-10', 'motivo': 'feriado'},
        headers={'Authorization': f'Bearer {blocked_token}'},
    )
    assert r.status_code == 201
    assert len(chamadas) == 1
    pid, dt, motivo = chamadas[0]
    assert pid == 1
    assert dt == date(2024, 5, 10)
    assert motivo == 'feriado'


def test_bloquear_horario_hora_invalida_400(blocked_client, blocked_token):
    r = blocked_client.post(
        '/bloqueios/bloquear-horario',
        json={'profissional_id': 1, 'data': '2024-05-10',
              'hora_inicio': '25:99', 'hora_fim': '12:00'},
        headers={'Authorization': f'Bearer {blocked_token}'},
    )
    assert r.status_code == 400


def test_bloquear_horario_ordem_invertida_400(blocked_client, blocked_token):
    r = blocked_client.post(
        '/bloqueios/bloquear-horario',
        json={'profissional_id': 1, 'data': '2024-05-10',
              'hora_inicio': '14:00', 'hora_fim': '12:00'},
        headers={'Authorization': f'Bearer {blocked_token}'},
    )
    assert r.status_code == 400
    assert 'anterior' in r.get_json()['erro'].lower()


def test_bloquear_periodo_ordem_invertida_400(blocked_client, blocked_token):
    r = blocked_client.post(
        '/bloqueios/bloquear-periodo',
        json={'profissional_id': 1,
              'data_inicio': '2024-05-12', 'data_fim': '2024-05-10'},
        headers={'Authorization': f'Bearer {blocked_token}'},
    )
    assert r.status_code == 400
    assert 'posterior' in r.get_json()['erro'].lower()


def test_bloquear_periodo_valido_201(blocked_client, blocked_token, monkeypatch):
    from dao.blocked_dao import BloqueioDAO
    chamadas = []
    def fake(pid, ini, fim, motivo, conn=None):
        chamadas.append((pid, ini, fim, motivo))
    monkeypatch.setattr(BloqueioDAO, 'bloquear_periodo', staticmethod(fake))

    r = blocked_client.post(
        '/bloqueios/bloquear-periodo',
        json={'profissional_id': 1,
              'data_inicio': '2024-05-10', 'data_fim': '2024-05-12',
              'motivo': 'férias'},
        headers={'Authorization': f'Bearer {blocked_token}'},
    )
    assert r.status_code == 201
    assert len(chamadas) == 1
    pid, ini, fim, motivo = chamadas[0]
    assert ini == date(2024, 5, 10)
    assert fim == date(2024, 5, 12)


def test_recorrente_dia_semana_invalido_400(blocked_client, blocked_token):
    r = blocked_client.post(
        '/bloqueios/recorrente',
        json={'profissional_id': 1, 'dia_semana': 99,
              'hora_inicio': '08:00', 'hora_fim': '12:00'},
        headers={'Authorization': f'Bearer {blocked_token}'},
    )
    assert r.status_code == 400


def test_recorrente_valido_201(blocked_client, blocked_token, monkeypatch):
    from dao.blocked_dao import BloqueioDAO
    chamadas = []
    def fake(**kwargs):
        chamadas.append(kwargs)
        return 77
    monkeypatch.setattr(BloqueioDAO, 'criar_bloqueio_recorrente', staticmethod(fake))

    r = blocked_client.post(
        '/bloqueios/recorrente',
        json={'profissional_id': 1, 'dia_semana': 3,
              'hora_inicio': '12:00', 'hora_fim': '13:00'},
        headers={'Authorization': f'Bearer {blocked_token}'},
    )
    assert r.status_code == 201
    assert chamadas[0]['dia_semana'] == 3
    assert chamadas[0]['hora_inicio'] == time(12, 0)
    assert chamadas[0]['hora_fim'] == time(13, 0)


# ---------- admin_routes.py (duplicatas) ----------

def test_admin_bloquear_dia_data_invalida_400(admin_client, admin_token):
    r = admin_client.post(
        '/admin/bloquear-dia',
        json={'profissional_id': 1, 'data': 'abc'},
        headers={'Authorization': f'Bearer {admin_token}'},
    )
    assert r.status_code == 400


def test_admin_bloquear_horario_ordem_invertida_400(admin_client, admin_token):
    r = admin_client.post(
        '/admin/bloquear-horario',
        json={'profissional_id': 1, 'data': '2024-05-10',
              'hora_inicio': '14:00', 'hora_fim': '12:00'},
        headers={'Authorization': f'Bearer {admin_token}'},
    )
    assert r.status_code == 400
    assert 'anterior' in r.get_json()['erro'].lower()


def test_admin_bloquear_periodo_ordem_invertida_400(admin_client, admin_token):
    r = admin_client.post(
        '/admin/bloquear-periodo',
        json={'profissional_id': 1,
              'data_inicio': '2024-05-12', 'data_fim': '2024-05-10'},
        headers={'Authorization': f'Bearer {admin_token}'},
    )
    assert r.status_code == 400


def test_admin_recorrente_dia_semana_invalido_400(admin_client, admin_token):
    r = admin_client.post(
        '/admin/bloqueios/recorrente',
        json={'profissional_id': 1, 'dia_semana': -1,
              'hora_inicio': '08:00', 'hora_fim': '12:00'},
        headers={'Authorization': f'Bearer {admin_token}'},
    )
    assert r.status_code == 400


# ---------- DAO bloquear_periodo aceita date e string ----------

def test_dao_bloquear_periodo_aceita_date(monkeypatch):
    from dao.blocked_dao import BloqueioDAO

    class FakeCursor:
        def execute(self, *a, **k): pass
        def close(self): pass
    class FakeConn:
        def cursor(self, dictionary=False): return FakeCursor()
        def commit(self): pass
        def close(self): pass

    monkeypatch.setattr('dao.blocked_dao.get_connection', lambda: FakeConn())
    BloqueioDAO.bloquear_periodo(1, date(2024, 5, 10), date(2024, 5, 12))


def test_dao_bloquear_periodo_aceita_string(monkeypatch):
    from dao.blocked_dao import BloqueioDAO

    class FakeCursor:
        def execute(self, *a, **k): pass
        def close(self): pass
    class FakeConn:
        def cursor(self, dictionary=False): return FakeCursor()
        def commit(self): pass
        def close(self): pass

    monkeypatch.setattr('dao.blocked_dao.get_connection', lambda: FakeConn())
    BloqueioDAO.bloquear_periodo(1, '2024-05-10', '2024-05-12')