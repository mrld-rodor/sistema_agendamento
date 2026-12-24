"""
Smoke test Problema #1 — DELETE com FK retorna 409 amigável (não 500 críptico).
"""
import pytest
from flask import Flask
from flask_jwt_extended import JWTManager, create_access_token
from mysql.connector import IntegrityError

from routes.clients_routes import clientes_bp
from routes.professionals_routes import profissionais_bp
from routes.services_routes import servicos_bp
from utils.error_handlers import register_error_handlers


def _make_app(bp, prefix):
    a = Flask(__name__)
    a.config['TESTING'] = True
    a.config['JWT_SECRET_KEY'] = 'test-secret-key-for-tests-only-32bytes-minimum'
    JWTManager(a)
    a.register_blueprint(bp, url_prefix=prefix)
    register_error_handlers(a)

    from dao.user_dao import UsuarioDAO
    # Mock global de admin para todas as chamadas
    UsuarioDAO.buscar_por_id = staticmethod(
        lambda uid: {'id': 1, 'tipo': 'admin', 'profissional_id': None,
                     'cliente_id': None, 'ativo': True}
    )
    return a


def _integrity_fk_error():
    """Simula o IntegrityError 1451 que o MySQL REAL levanta via mysql-connector.

    Usa get_mysql_exception (o helper interno que mysql-connector usa em produção)
    em vez de IntegrityError(1451, ...) — evita o pitfall do construtor
    (msg, errno, ...) que colocaria errno como string.
    """
    from mysql.connector.errors import get_mysql_exception
    return get_mysql_exception(
        1451,
        "Cannot delete or update a parent row: a foreign key constraint fails "
        "(`sistema_agendamento`.`agendamentos`, CONSTRAINT `agendamentos_ibfk_2` "
        "FOREIGN KEY (`cliente_id`) REFERENCES `clientes` (`id`))",
        sqlstate="23000",
    )


def _token(app):
    with app.app_context():
        return create_access_token(identity='1')


# ---------- DELETE /clientes/<id> ----------

def test_delete_cliente_com_fk_retorna_409(monkeypatch):
    from dao.client_dao import ClienteDAO
    monkeypatch.setattr(ClienteDAO, 'deletar', staticmethod(lambda id: (_ for _ in ()).throw(_integrity_fk_error())))

    a = _make_app(clientes_bp, '/clientes')
    r = a.test_client().delete(
        '/clientes/16',
        headers={'Authorization': f'Bearer {_token(a)}'},
    )
    assert r.status_code == 409
    data = r.get_json()
    assert 'agendamentos' in data['erro'].lower()
    # Não vaza nome do schema/constraint
    assert 'sistema_agendamento' not in data['erro']
    assert 'agendamentos_ibfk' not in data['erro']


# ---------- DELETE /profissionais/<id> ----------

def test_delete_profissional_com_fk_retorna_409(monkeypatch):
    from dao.professional_dao import ProfissionalDAO
    monkeypatch.setattr(ProfissionalDAO, 'deletar', staticmethod(lambda id: (_ for _ in ()).throw(_integrity_fk_error())))

    a = _make_app(profissionais_bp, '/profissionais')
    r = a.test_client().delete(
        '/profissionais/1',
        headers={'Authorization': f'Bearer {_token(a)}'},
    )
    assert r.status_code == 409
    assert 'agendamentos' in r.get_json()['erro'].lower()


# ---------- DELETE /servicos/<id> ----------

def test_delete_servico_com_fk_retorna_409(monkeypatch):
    from dao.service_dao import ServicoDAO
    monkeypatch.setattr(ServicoDAO, 'deletar', staticmethod(lambda id: (_ for _ in ()).throw(_integrity_fk_error())))

    a = _make_app(servicos_bp, '/servicos')
    r = a.test_client().delete(
        '/servicos/1',
        headers={'Authorization': f'Bearer {_token(a)}'},
    )
    assert r.status_code == 409
    assert 'agendamentos' in r.get_json()['erro'].lower()


# ---------- Outro IntegrityError (não-FK) sobe pro handler global ----------

def test_delete_cliente_outro_integrity_error_500(monkeypatch):
    """Erro de integridade que NÃO é 1451 (ex: 1062 UNIQUE) cai no handler global → 500."""
    from dao.client_dao import ClienteDAO

    def boom(id):
        raise IntegrityError(1062, "23000", "Duplicate entry ...")

    monkeypatch.setattr(ClienteDAO, 'deletar', staticmethod(boom))

    a = _make_app(clientes_bp, '/clientes')
    r = a.test_client().delete(
        '/clientes/16',
        headers={'Authorization': f'Bearer {_token(a)}'},
    )
    # Cai no except Exception genérico → 500 com mensagem
    assert r.status_code == 500