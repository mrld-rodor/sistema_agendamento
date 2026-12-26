"""Smoke test — POST /public/agendar (booking sem login)."""
import pytest
from contextlib import contextmanager
from flask import Flask

from routes.public_routes import public_bp
from utils.error_handlers import register_error_handlers


@pytest.fixture
def app():
    a = Flask(__name__)
    a.config['TESTING'] = True
    a.config['FILIAL_ID'] = 1
    a.register_blueprint(public_bp, url_prefix='/public')
    register_error_handlers(a)
    return a


@pytest.fixture
def client(app):
    return app.test_client()


def _fake_cursor(cliente_existe=False):
    """Fake cursor que responde às queries do endpoint."""
    class FakeCursor:
        def __init__(self):
            self.lastrowid = None
            self._last_sql = ''
        def execute(self, sql, params=None):
            self._last_sql = sql
            if 'INSERT INTO clientes' in sql:
                self.lastrowid = 100
        def fetchone(self):
            if 'FROM profissionais' in self._last_sql:
                return (1, 1)  # (id, filial_id) — precisa bater com app.config['FILIAL_ID']
            if 'FROM clientes' in self._last_sql:
                return (5,) if cliente_existe else None
            return None
        def close(self): pass
    return FakeCursor()


def _patch_db(monkeypatch, cliente_existe=False):
    """Mocka db_cursor com um cursor falso."""
    from contextlib import contextmanager

    @contextmanager
    def fake_db_cursor(dictionary=False):
        cur = _fake_cursor(cliente_existe)
        class FakeConn:
            def cursor(self, dictionary=False): return cur
            def commit(self): pass
            def rollback(self): pass
            def close(self): pass
        yield FakeConn(), cur

    monkeypatch.setattr('routes.public_routes.db_cursor', fake_db_cursor)


def _patch_service_and_disponibilidade(monkeypatch, disponivel=True):
    from dao.service_dao import ServicoDAO
    from dao.scheduling_dao import AgendamentoDAO
    from services.horarios_livres_services import HorariosLivresService

    monkeypatch.setattr(ServicoDAO, 'buscar_por_id', staticmethod(
        lambda sid, filial_id=None: {'id': sid, 'duracao_minutos': 30, 'nome': 'Corte', 'preco': 20.0, 'ativo': 1}
    ))
    monkeypatch.setattr(HorariosLivresService, 'verificar_disponibilidade', staticmethod(
        lambda **kw: disponivel
    ))
    monkeypatch.setattr(AgendamentoDAO, 'criar', staticmethod(
        lambda **kw: 99
    ))


# ---------- Validation (400) ----------

def test_public_booking_sem_body(client):
    r = client.post('/public/agendar', json={})
    assert r.status_code == 400


def test_public_booking_sem_nome(client):
    r = client.post('/public/agendar', json={
        'email': 'a@b.com', 'telefone': '123',
        'profissional_id': 1, 'servico_id': 1,
        'data_hora': '2026-05-01 10:00:00'
    })
    assert r.status_code == 400
    assert 'nome' in r.get_json()['erro'].lower()


def test_public_booking_email_invalido(client):
    r = client.post('/public/agendar', json={
        'nome': 'X', 'email': 'not-an-email', 'telefone': '123',
        'profissional_id': 1, 'servico_id': 1,
        'data_hora': '2026-05-01 10:00:00'
    })
    assert r.status_code == 400
    assert 'email' in r.get_json()['erro'].lower()


def test_public_booking_data_hora_invalida(client):
    r = client.post('/public/agendar', json={
        'nome': 'X', 'email': 'a@b.com', 'telefone': '123',
        'profissional_id': 1, 'servico_id': 1,
        'data_hora': 'invalido'
    })
    assert r.status_code == 400


# ---------- 404 ----------

def test_public_booking_servico_inexistente(monkeypatch, client):
    from dao.service_dao import ServicoDAO
    monkeypatch.setattr(ServicoDAO, 'buscar_por_id', staticmethod(lambda sid, filial_id=None: None))

    r = client.post('/public/agendar', json={
        'nome': 'X', 'email': 'a@b.com', 'telefone': '123',
        'profissional_id': 1, 'servico_id': 999,
        'data_hora': '2026-05-01 10:00:00'
    })
    assert r.status_code == 404
    assert 'serviço' in r.get_json()['erro'].lower()


def test_public_booking_profissional_inexistente(monkeypatch, client):
    _patch_service_and_disponibilidade(monkeypatch, disponivel=True)
    # Cursor onde profissional não existe
    @contextmanager
    def fake_cursor(dictionary=False):
        cur = _fake_cursor()
        cur.execute = lambda sql, params=None: setattr(cur, '_last_sql', sql)
        cur.fetchone = lambda: None  # nenhum resultado
        class FakeConn:
            def cursor(self, dictionary=False): return cur
            def commit(self): pass
            def rollback(self): pass
            def close(self): pass
        yield FakeConn(), cur
    monkeypatch.setattr('routes.public_routes.db_cursor', fake_cursor)

    r = client.post('/public/agendar', json={
        'nome': 'X', 'email': 'a@b.com', 'telefone': '123',
        'profissional_id': 999, 'servico_id': 1,
        'data_hora': '2026-05-01 10:00:00'
    })
    assert r.status_code == 404


# ---------- 409 ----------

def test_public_booking_horario_indisponivel(monkeypatch, client):
    _patch_service_and_disponibilidade(monkeypatch, disponivel=False)
    _patch_db(monkeypatch)

    r = client.post('/public/agendar', json={
        'nome': 'X', 'email': 'a@b.com', 'telefone': '123',
        'profissional_id': 1, 'servico_id': 1,
        'data_hora': '2026-05-01 10:00:00'
    })
    assert r.status_code == 409
    assert 'indisponível' in r.get_json()['erro'].lower()


# ---------- Happy path ----------

def test_public_booking_cliente_novo_201(monkeypatch, client):
    _patch_service_and_disponibilidade(monkeypatch, disponivel=True)
    _patch_db(monkeypatch, cliente_existe=False)

    r = client.post('/public/agendar', json={
        'nome': 'João Novo',
        'email': 'joao.novo@ex.com',
        'telefone': '912345678',
        'profissional_id': 1,
        'servico_id': 1,
        'data_hora': '2026-04-15 10:00:00'
    })
    assert r.status_code == 201
    data = r.get_json()
    assert data['agendamento_id'] == 99
    assert data['cliente_id'] == 100  # lastrowid do INSERT cliente


def test_public_booking_cliente_existente_201(monkeypatch, client):
    _patch_service_and_disponibilidade(monkeypatch, disponivel=True)
    _patch_db(monkeypatch, cliente_existe=True)

    r = client.post('/public/agendar', json={
        'nome': 'Ana Qualquer',
        'email': 'ana@example.com',  # já existe
        'telefone': '912345678',
        'profissional_id': 1,
        'servico_id': 1,
        'data_hora': '2026-04-15 10:00:00'
    })
    assert r.status_code == 201
    data = r.get_json()
    assert data['cliente_id'] == 5  # ID do cliente existente