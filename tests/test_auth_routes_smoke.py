"""Smoke test C4 — transação em registro. Rodar: pytest tests/test_auth_routes_smoke.py -v"""
import pytest
from flask import Flask
from flask_jwt_extended import JWTManager, create_access_token

from routes.auth_routes import auth_bp


@pytest.fixture
def app():
    a = Flask(__name__)
    a.config['TESTING'] = True
    a.config['JWT_SECRET_KEY'] = 'test-secret-key-with-at-least-32-bytes-for-sha256'
    JWTManager(a)
    a.register_blueprint(auth_bp, url_prefix='/auth')
    return a


@pytest.fixture
def client(app):
    return app.test_client()


def _make_fakes(events=None):
    """Fakes de cursor/conn. Se events não for None, registra commit/rollback."""
    events = events if events is not None else []

    class FakeCursor:
        lastrowid = 1
        def execute(self, *a, **k): pass
        def close(self): pass

    class FakeConn:
        def cursor(self, dictionary=False): return FakeCursor()
        def commit(self): events.append('commit')
        def rollback(self): events.append('rollback')
        def close(self): pass

    return FakeConn(), events


def test_registro_profissional_rollback_se_jornada_falhar(monkeypatch, client, app):
    """C4: rollback se criar jornada falha após criar profissional+usuário."""
    from dao.professional_dao import ProfissionalDAO
    from dao.user_dao import UsuarioDAO
    from dao.worktime_dao import HorariosTrabalhoDAO
    import utils.db as db_module

    fake_conn, events = _make_fakes()
    monkeypatch.setattr(db_module, 'get_connection', lambda: fake_conn)

    monkeypatch.setattr(UsuarioDAO, 'buscar_por_email', staticmethod(lambda e: None))
    monkeypatch.setattr(ProfissionalDAO, 'criar', staticmethod(lambda *a, **k: 1))
    monkeypatch.setattr(UsuarioDAO, 'criar', staticmethod(lambda *a, **k: 2))
    def raising(*a, **k):
        raise RuntimeError("jornada fail")
    monkeypatch.setattr(HorariosTrabalhoDAO, 'criar', staticmethod(raising))

    # admin_required consulta UsuarioDAO.buscar_por_id — mockamos admin
    monkeypatch.setattr(
    UsuarioDAO, 'buscar_por_id',
    staticmethod(lambda uid: {
        'id': 1,
        'tipo': 'admin',
        'profissional_id': None,
        'cliente_id': None,
        'ativo': True,
        'filial_id': 1,
        'email': 'admin@test.local',
        'senha_hash': 'x',
    }),
    )

    with app.app_context():
        token = create_access_token(identity='1')

    r = client.post(
        '/auth/registro/profissional',
        json={
            'nome': 'P', 'especialidade': 'Dentista',
            'email': 'p@p.com', 'senha': 'pw',
            'jornada': [{'dia_semana': 0, 'hora_inicio': '08:00', 'hora_fim': '12:00'}],
        },
        headers={'Authorization': f'Bearer {token}'},
    )
    assert r.status_code == 500
    assert 'commit' not in events
    assert 'rollback' in events