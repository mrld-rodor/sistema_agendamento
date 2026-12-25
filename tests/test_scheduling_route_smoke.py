"""Smoke test C3 — race condition em criação de agendamento."""
import pytest
from flask import Flask
from flask_jwt_extended import JWTManager, create_access_token

from routes.scheduling_routes import agendamentos_bp


@pytest.fixture
def app():
    a = Flask(__name__)
    a.config['TESTING'] = True
    a.config['JWT_SECRET_KEY'] = 'test-secret-key-with-at-least-32-bytes-for-sha256'
    JWTManager(a)
    a.register_blueprint(agendamentos_bp, url_prefix='/agendamentos')
    return a


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def cliente_token(app):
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


def test_criar_agendamento_usa_for_update(monkeypatch, client, cliente_token):
    """C3: FOR UPDATE no profissional antes do INSERT; DAO recebe conn=conn."""
    events = []
    fake_conn = _fake_conn_factory(events)

    import utils.db as db_module
    monkeypatch.setattr(db_module, 'get_connection', lambda: fake_conn)

    from dao.user_dao import UsuarioDAO
    from dao.service_dao import ServicoDAO
    from dao.scheduling_dao import AgendamentoDAO
    from services.horarios_livres_services import HorariosLivresService

    monkeypatch.setattr(UsuarioDAO, 'buscar_por_id', staticmethod(
        lambda uid: {'id': 1, 'tipo': 'cliente', 'cliente_id': 10,
                     'profissional_id': None, 'ativo': True, 'filial_id': 1}
    ))
    monkeypatch.setattr(ServicoDAO, 'buscar_por_id', staticmethod(
        lambda sid, filial_id=None: {'id': 1, 'duracao_minutos': 30}
    ))
    monkeypatch.setattr(HorariosLivresService, 'verificar_disponibilidade', staticmethod(
        lambda **kw: True
    ))

    criar_calls = []
    def fake_criar(cliente_id, profissional_id, servico_id, data_hora, filial_id, conn=None):
        criar_calls.append({'conn': conn, 'filial_id': filial_id})
        return 99
    monkeypatch.setattr(AgendamentoDAO, 'criar', staticmethod(fake_criar))

    r = client.post(
        '/agendamentos',
        json={
            'cliente_id': 10,
            'profissional_id': 5,
            'servico_id': 1,
            'data_hora': '2024-05-10T14:30:00',
        },
        headers={'Authorization': f'Bearer {cliente_token}'},
    )
    assert r.status_code == 201, r.get_json()

    sqls = [e[1] for e in events if e[0] == 'execute']
    assert any('FOR UPDATE' in s for s in sqls), f"FOR UPDATE não executado: {sqls}"
    assert ('commit',) in events
    assert len(criar_calls) == 1
    assert criar_calls[0]['conn'] is fake_conn, "DAO deveria receber a conn da transação"
    assert criar_calls[0]['filial_id'] == 1, "DAO deveria receber filial_id do user"


def test_criar_agendamento_profissional_inexistente_404(monkeypatch, client, cliente_token):
    """C3: profissional inexistente retorna 404."""
    events = []
    fake_conn = _fake_conn_factory(events, profissional_existe=False)

    import utils.db as db_module
    monkeypatch.setattr(db_module, 'get_connection', lambda: fake_conn)

    from dao.user_dao import UsuarioDAO
    from dao.service_dao import ServicoDAO

    monkeypatch.setattr(UsuarioDAO, 'buscar_por_id', staticmethod(
        lambda uid: {'id': 1, 'tipo': 'cliente', 'cliente_id': 10,
                     'profissional_id': None, 'ativo': True, 'filial_id': 1}
    ))
    monkeypatch.setattr(ServicoDAO, 'buscar_por_id', staticmethod(
        lambda sid, filial_id=None: {'id': 1, 'duracao_minutos': 30}
    ))

    r = client.post(
        '/agendamentos',
        json={
            'cliente_id': 10,
            'profissional_id': 999,
            'servico_id': 1,
            'data_hora': '2024-05-10T14:30:00',
        },
        headers={'Authorization': f'Bearer {cliente_token}'},
    )
    assert r.status_code == 404
    assert 'não encontrado' in r.get_json()['erro'].lower()


def test_criar_agendamento_horario_indisponivel_409(monkeypatch, client, cliente_token):
    """Se verificar_disponibilidade retorna False, deve ser 409 e rollback."""
    events = []
    fake_conn = _fake_conn_factory(events, profissional_existe=True)

    import utils.db as db_module
    monkeypatch.setattr(db_module, 'get_connection', lambda: fake_conn)

    from dao.user_dao import UsuarioDAO
    from dao.service_dao import ServicoDAO
    from dao.scheduling_dao import AgendamentoDAO
    from services.horarios_livres_services import HorariosLivresService

    monkeypatch.setattr(UsuarioDAO, 'buscar_por_id', staticmethod(
        lambda uid: {'id': 1, 'tipo': 'cliente', 'cliente_id': 10,
                     'profissional_id': None, 'ativo': True, 'filial_id': 1}
    ))
    monkeypatch.setattr(ServicoDAO, 'buscar_por_id', staticmethod(
        lambda sid, filial_id=None: {'id': 1, 'duracao_minutos': 30}
    ))
    monkeypatch.setattr(HorariosLivresService, 'verificar_disponibilidade', staticmethod(
        lambda **kw: False
    ))
    monkeypatch.setattr(AgendamentoDAO, 'criar', staticmethod(
        lambda *a, **k: pytest.fail("não deveria criar agendamento")
    ))

    r = client.post(
        '/agendamentos',
        json={
            'cliente_id': 10,
            'profissional_id': 5,
            'servico_id': 1,
            'data_hora': '2024-05-10T14:30:00',
        },
        headers={'Authorization': f'Bearer {cliente_token}'},
    )
    assert r.status_code == 409
    assert ('commit',) in events
    assert 'Erro interno' not in r.get_json().get('erro', '')