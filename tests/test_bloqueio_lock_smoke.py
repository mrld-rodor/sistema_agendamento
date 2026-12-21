"""Smoke test C3.c — FOR UPDATE nas rotas de bloqueio."""
import pytest
from flask import Flask
from flask_jwt_extended import JWTManager, create_access_token

from routes.blocked_routes import bloqueios_bp
from routes.admin_routes import admin_bp
from utils.error_handlers import register_error_handlers


@pytest.fixture
def app():
    a = Flask(__name__)
    a.config['TESTING'] = True
    a.config['JWT_SECRET_KEY'] = 'test-secret-key-for-tests-only-32bytes-minimum'
    JWTManager(a)
    a.register_blueprint(bloqueios_bp, url_prefix='/bloqueios')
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


def _fake_conn(events, profissional_existe=True):
    class FakeCursor:
        lastrowid = 42
        def execute(self, sql, params=None):
            events.append(('execute', sql, params))
        def fetchone(self):
            return (1,) if profissional_existe else None
        def close(self): pass
    class FakeConn:
        def cursor(self, dictionary=False): return FakeCursor()
        def commit(self): events.append(('commit',))
        def rollback(self): events.append(('rollback',))
        def close(self): events.append(('close',))
    return FakeConn()


def _mock_admin(monkeypatch):
    from dao.user_dao import UsuarioDAO
    monkeypatch.setattr(UsuarioDAO, 'buscar_por_id', staticmethod(
        lambda uid: {'id': 1, 'tipo': 'admin', 'profissional_id': None,
                     'cliente_id': None, 'ativo': True}
    ))


@pytest.mark.parametrize("endpoint,payload,dao_method", [
    ('/bloqueios/bloquear-dia',
     {'profissional_id': 1, 'data': '2024-05-10'},
     'bloquear_dia'),
    ('/bloqueios/bloquear-horario',
     {'profissional_id': 1, 'data': '2024-05-10',
      'hora_inicio': '08:00', 'hora_fim': '12:00'},
     'bloquear_horario'),
    ('/bloqueios/bloquear-periodo',
     {'profissional_id': 1, 'data_inicio': '2024-05-10', 'data_fim': '2024-05-12'},
     'bloquear_periodo'),
    ('/bloqueios/recorrente',
     {'profissional_id': 1, 'dia_semana': 0,
      'hora_inicio': '08:00', 'hora_fim': '12:00'},
     'criar_bloqueio_recorrente'),
    ('/admin/bloquear-dia',
     {'profissional_id': 1, 'data': '2024-05-10'},
     'bloquear_dia'),
    ('/admin/bloquear-horario',
     {'profissional_id': 1, 'data': '2024-05-10',
      'hora_inicio': '08:00', 'hora_fim': '12:00'},
     'bloquear_horario'),
    ('/admin/bloquear-periodo',
     {'profissional_id': 1, 'data_inicio': '2024-05-10', 'data_fim': '2024-05-12'},
     'bloquear_periodo'),
    ('/admin/bloqueios/recorrente',
     {'profissional_id': 1, 'dia_semana': 0,
      'hora_inicio': '08:00', 'hora_fim': '12:00'},
     'criar_bloqueio_recorrente'),
])
def test_route_usa_for_update(monkeypatch, client, admin_token,
                              endpoint, payload, dao_method):
    """Cada rota de bloqueio executa SELECT FOR UPDATE e passa conn=conn ao DAO."""
    events = []
    fake_conn = _fake_conn(events, profissional_existe=True)
    monkeypatch.setattr('utils.db.get_connection', lambda: fake_conn)
    _mock_admin(monkeypatch)

    from dao.blocked_dao import BloqueioDAO
    captured = {}
    def fake_dao(*args, **kwargs):
        captured['conn'] = kwargs.get('conn')
        captured['args'] = args
        return 42
    monkeypatch.setattr(BloqueioDAO, dao_method, staticmethod(fake_dao))

    r = client.post(
        endpoint,
        json=payload,
        headers={'Authorization': f'Bearer {admin_token}'},
    )
    assert r.status_code in (200, 201), r.get_json()

    sqls = [e[1] for e in events if e[0] == 'execute']
    assert any('FOR UPDATE' in s for s in sqls), \
        f"FOR UPDATE não executado em {endpoint}. SQLs: {sqls}"
    assert captured['conn'] is fake_conn, \
        f"DAO não recebeu conn=conn em {endpoint}"


def test_profissional_inexistente_404(monkeypatch, client, admin_token):
    """C3.c: profissional inexistente → 404 (sem executar DAO)."""
    events = []
    fake_conn = _fake_conn(events, profissional_existe=False)
    monkeypatch.setattr('utils.db.get_connection', lambda: fake_conn)
    _mock_admin(monkeypatch)

    from dao.blocked_dao import BloqueioDAO
    monkeypatch.setattr(BloqueioDAO, 'bloquear_dia', staticmethod(
        lambda *a, **k: pytest.fail("DAO não deveria ser chamado")
    ))

    r = client.post(
        '/bloqueios/bloquear-dia',
        json={'profissional_id': 999, 'data': '2024-05-10'},
        headers={'Authorization': f'Bearer {admin_token}'},
    )
    assert r.status_code == 404
    assert 'profissional' in r.get_json()['erro'].lower()