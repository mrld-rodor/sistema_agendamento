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


def test_registro_cliente_usa_mesma_conexao(monkeypatch, client):
    """C4: cliente e usuário devem usar a mesma conn (mesma transação)."""
    from dao.client_dao import ClienteDAO
    from dao.user_dao import UsuarioDAO
    import utils.db as db_module

    fake_conn, _ = _make_fakes()
    monkeypatch.setattr(db_module, 'get_connection', lambda: fake_conn)

    conns_seen = []
    def fake_cliente(nome, email, telefone, conn=None):
        conns_seen.append(conn); return 1
    def fake_usuario(email, senha, tipo, profissional_id=None, cliente_id=None, conn=None):
        conns_seen.append(conn); return 2

    monkeypatch.setattr(ClienteDAO, 'criar', staticmethod(fake_cliente))
    monkeypatch.setattr(UsuarioDAO, 'criar', staticmethod(fake_usuario))
    monkeypatch.setattr(UsuarioDAO, 'buscar_por_email', staticmethod(lambda e: None))

    r = client.post('/auth/registro/cliente', json={'nome': 'X', 'email': 'x@x.com', 'senha': 'pw'})
    assert r.status_code == 201
    assert len(conns_seen) == 2
    assert conns_seen[0] is fake_conn
    assert conns_seen[1] is fake_conn


def test_registro_cliente_rollback_se_usuario_falhar(monkeypatch, client):
    """C4: rollback se criar usuário falha após criar cliente."""
    from dao.client_dao import ClienteDAO
    from dao.user_dao import UsuarioDAO
    import utils.db as db_module

    fake_conn, events = _make_fakes()
    monkeypatch.setattr(db_module, 'get_connection', lambda: fake_conn)

    monkeypatch.setattr(ClienteDAO, 'criar', staticmethod(lambda *a, **k: 1))
    def raising(*a, **k):
        raise RuntimeError("simulated failure")
    monkeypatch.setattr(UsuarioDAO, 'criar', staticmethod(raising))
    monkeypatch.setattr(UsuarioDAO, 'buscar_por_email', staticmethod(lambda e: None))

    r = client.post('/auth/registro/cliente', json={'nome': 'X', 'email': 'x@x.com', 'senha': 'pw'})
    assert r.status_code == 500
    assert 'commit' not in events, "commit não deveria rodar em caso de erro"
    assert 'rollback' in events, "rollback deveria rodar em caso de erro"


def test_registro_cliente_email_duplicado_409(monkeypatch, client):
    """Pré-check de email continua funcionando."""
    from dao.user_dao import UsuarioDAO
    monkeypatch.setattr(UsuarioDAO, 'buscar_por_email', staticmethod(lambda e: {'id': 1}))
    r = client.post('/auth/registro/cliente', json={'nome': 'X', 'email': 'x@x.com', 'senha': 'pw'})
    assert r.status_code == 409
    assert 'já cadastrado' in r.get_json()['erro'].lower()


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