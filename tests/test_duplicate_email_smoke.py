"""Smoke test #4+#5 — UNIQUE em clientes.email e profissionais.email."""
import pytest
from flask import Flask
from flask_jwt_extended import JWTManager, create_access_token
from mysql.connector.errors import get_mysql_exception

from routes.clients_routes import clientes_bp
from routes.professionals_routes import profissionais_bp
from routes.auth_routes import auth_bp
from utils.error_handlers import register_error_handlers


def _make_app(bp, prefix):
    a = Flask(__name__)
    a.config['TESTING'] = True
    a.config['JWT_SECRET_KEY'] = 'test-secret-key-for-tests-only-32bytes-minimum'
    JWTManager(a)
    a.register_blueprint(bp, url_prefix=prefix)
    register_error_handlers(a)

    from dao.user_dao import UsuarioDAO
    UsuarioDAO.buscar_por_id = staticmethod(
        lambda uid: {'id': 1, 'tipo': 'admin', 'profissional_id': None,
                     'cliente_id': None, 'ativo': True, 'filial_id': 1}
    )
    return a


def _token(app):
    with app.app_context():
        return create_access_token(identity='1')


def _dup_email_error():
    """Simula IntegrityError 1062 (UNIQUE) como MariaDB real levanta."""
    return get_mysql_exception(
        1062,
        "Duplicate entry 'ana@example.com' for key 'uk_clientes_filial_email'",
        sqlstate="23000",
    )


# ---------- clients_routes ----------

def test_criar_cliente_email_duplicado_409(monkeypatch):
    from dao.client_dao import ClienteDAO
    monkeypatch.setattr(ClienteDAO, 'criar', staticmethod(
        lambda *a, **k: (_ for _ in ()).throw(_dup_email_error())
    ))

    a = _make_app(clientes_bp, '/clientes')
    r = a.test_client().post(
        '/clientes',
        json={'nome': 'Duplicado', 'email': 'ana@example.com'},
        headers={'Authorization': f'Bearer {_token(a)}'},
    )
    assert r.status_code == 409
    assert 'email' in r.get_json()['erro'].lower()


def test_atualizar_cliente_email_duplicado_409(monkeypatch):
    from dao.client_dao import ClienteDAO
    monkeypatch.setattr(ClienteDAO, 'buscar_por_id', staticmethod(
        lambda id, filial_id: {'id': id, 'filial_id': filial_id}
    ))
    monkeypatch.setattr(ClienteDAO, 'atualizar', staticmethod(
        lambda *a, **k: (_ for _ in ()).throw(_dup_email_error())
    ))

    a = _make_app(clientes_bp, '/clientes')
    r = a.test_client().put(
        '/clientes/1',
        json={'email': 'ana@example.com'},
        headers={'Authorization': f'Bearer {_token(a)}'},
    )
    assert r.status_code == 409
    assert 'email' in r.get_json()['erro'].lower()


# ---------- professionals_routes ----------

def test_criar_profissional_email_duplicado_409(monkeypatch):
    from dao.professional_dao import ProfissionalDAO
    monkeypatch.setattr(ProfissionalDAO, 'criar', staticmethod(
        lambda *a, **k: (_ for _ in ()).throw(_dup_email_error())
    ))

    a = _make_app(profissionais_bp, '/profissionais')
    r = a.test_client().post(
        '/profissionais',
        json={'nome': 'Duplicado', 'especialidade': 'Teste',
              'email': 'joao@example.com'},
        headers={'Authorization': f'Bearer {_token(a)}'},
    )
    assert r.status_code == 409
    assert 'email' in r.get_json()['erro'].lower()


def test_atualizar_profissional_email_duplicado_409(monkeypatch):
    from dao.professional_dao import ProfissionalDAO
    monkeypatch.setattr(ProfissionalDAO, 'atualizar', staticmethod(
        lambda *a, **k: (_ for _ in ()).throw(_dup_email_error())
    ))

    a = _make_app(profissionais_bp, '/profissionais')
    r = a.test_client().put(
        '/profissionais/1',
        json={'email': 'joao@example.com'},
        headers={'Authorization': f'Bearer {_token(a)}'},
    )
    assert r.status_code == 409
    assert 'email' in r.get_json()['erro'].lower()


# ---------- auth_routes (registros) ----------

def test_registro_cliente_email_duplicado_409(monkeypatch):
    from dao.user_dao import UsuarioDAO
    from dao.client_dao import ClienteDAO
    import utils.db as db_module

    monkeypatch.setattr(UsuarioDAO, 'buscar_por_email', staticmethod(lambda e: None))
    monkeypatch.setattr(ClienteDAO, 'criar', staticmethod(
        lambda *a, **k: (_ for _ in ()).throw(_dup_email_error())
    ))

    class FakeCursor:
        def execute(self, *a, **k): pass
        def close(self): pass
    class FakeConn:
        def cursor(self, dictionary=False): return FakeCursor()
        def commit(self): pass
        def rollback(self): pass
        def close(self): pass
    monkeypatch.setattr(db_module, 'get_connection', lambda: FakeConn())

    a = _make_app(auth_bp, '/auth')
    r = a.test_client().post(
        '/auth/registro/cliente',
        json={'nome': 'X', 'email': 'ana@example.com', 'senha': 'pw'},
    )
    assert r.status_code == 409
    assert 'email' in r.get_json()['erro'].lower()


def test_registro_profissional_email_duplicado_409(monkeypatch):
    from dao.user_dao import UsuarioDAO
    from dao.professional_dao import ProfissionalDAO
    import utils.db as db_module

    monkeypatch.setattr(UsuarioDAO, 'buscar_por_email', staticmethod(lambda e: None))
    monkeypatch.setattr(ProfissionalDAO, 'criar', staticmethod(
        lambda *a, **k: (_ for _ in ()).throw(_dup_email_error())
    ))

    class FakeCursor:
        def execute(self, *a, **k): pass
        def close(self): pass
    class FakeConn:
        def cursor(self, dictionary=False): return FakeCursor()
        def commit(self): pass
        def rollback(self): pass
        def close(self): pass
    monkeypatch.setattr(db_module, 'get_connection', lambda: FakeConn())

    a = _make_app(auth_bp, '/auth')
    r = a.test_client().post(
        '/auth/registro/profissional',
        json={'nome': 'X', 'especialidade': 'Teste',
              'email': 'joao@example.com', 'senha': 'pw'},
        headers={'Authorization': f'Bearer {_token(a)}'},
    )
    assert r.status_code == 409
    assert 'email' in r.get_json()['erro'].lower()