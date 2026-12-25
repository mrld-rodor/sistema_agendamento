"""Smoke test C3.b — race condition em remarcar agendamento (admin)."""
import pytest
from flask import Flask
from flask_jwt_extended import JWTManager, create_access_token

from routes.admin_routes import admin_bp


@pytest.fixture
def app():
    a = Flask(__name__)
    a.config['TESTING'] = True
    a.config['JWT_SECRET_KEY'] = 'test-secret-key-with-at-least-32-bytes-for-sha256'
    JWTManager(a)
    a.register_blueprint(admin_bp, url_prefix='/admin')
    return a


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def admin_token(app):
    with app.app_context():
        return create_access_token(identity='1')


def _fake_conn_factory(events, profissional_existe=True):
    class FakeCursor:
        lastrowid = 99
        def execute(self, sql, params=None):
            events.append(('execute', sql))
        def fetchone(self):
            return {'id': 1, 'filial_id': 1} if profissional_existe else None
        def fetchall(self):
            return []
        def close(self):
            pass

    class FakeConn:
        def cursor(self, dictionary=False):
            return FakeCursor()
        def commit(self):
            events.append(('commit',))
        def rollback(self):
            events.append(('rollback',))
        def close(self):
            events.append(('close',))

    return FakeConn()


def _setup_mocks(monkeypatch, events, disponivel=True, profissional_existe=True):
    fake_conn = _fake_conn_factory(events, profissional_existe)
    import utils.db as db_module
    monkeypatch.setattr(db_module, 'get_connection', lambda: fake_conn)

    from dao.user_dao import UsuarioDAO
    from dao.scheduling_dao import AgendamentoDAO
    from services.horarios_livres_services import HorariosLivresService

    monkeypatch.setattr(UsuarioDAO, 'buscar_por_id', staticmethod(
        lambda uid: {'id': 1, 'tipo': 'admin', 'profissional_id': None,
                     'cliente_id': None, 'ativo': True, 'filial_id': 1}
    ))
    monkeypatch.setattr(AgendamentoDAO, 'buscar_por_id', staticmethod(
        lambda aid, filial_id=None: {'id': aid, 'profissional_id': 5, 'duracao_minutos': 30,
                                     'cliente_id': 10, 'servico_id': 1}
    ))
    monkeypatch.setattr(HorariosLivresService, 'verificar_disponibilidade', staticmethod(
        lambda **kw: disponivel
    ))
    return fake_conn


def test_remarcar_usa_for_update(monkeypatch, client, admin_token):
    """C3.b: FOR UPDATE executado; remarcar recebe conn=conn."""
    events = []
    fake_conn = _setup_mocks(monkeypatch, events, disponivel=True)

    from dao.scheduling_dao import AgendamentoDAO
    remarcar_calls = []
    def fake_remarcar(aid, nova_data, conn=None):
        remarcar_calls.append({'conn': conn, 'nova_data': nova_data})
        return True
    monkeypatch.setattr(AgendamentoDAO, 'remarcar', staticmethod(fake_remarcar))

    r = client.put(
        '/admin/agendamentos/99/remarcar',
        json={'data_hora': '2024-05-10T15:00:00'},
        headers={'Authorization': f'Bearer {admin_token}'},
    )
    assert r.status_code == 200, r.get_json()

    sqls = [e[1] for e in events if e[0] == 'execute']
    assert any('FOR UPDATE' in s for s in sqls)
    assert ('commit',) in events
    assert len(remarcar_calls) == 1
    assert remarcar_calls[0]['conn'] is fake_conn


def test_remarcar_horario_indisponivel_409(monkeypatch, client, admin_token):
    """Disponibilidade False → 409, sem chamar remarcar."""
    events = []
    _setup_mocks(monkeypatch, events, disponivel=False)

    from dao.scheduling_dao import AgendamentoDAO
    monkeypatch.setattr(AgendamentoDAO, 'remarcar', staticmethod(
        lambda *a, **k: pytest.fail("não deveria remarcar")
    ))

    r = client.put(
        '/admin/agendamentos/99/remarcar',
        json={'data_hora': '2024-05-10T15:00:00'},
        headers={'Authorization': f'Bearer {admin_token}'},
    )
    assert r.status_code == 409
    assert 'indisponível' in r.get_json()['erro'].lower()