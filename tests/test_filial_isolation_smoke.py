"""Smoke test — isolamento de filial em Option C (deploy único por filial)."""
import pytest
from flask import Flask
from flask_jwt_extended import JWTManager

from routes.services_routes import servicos_bp
from routes.professionals_routes import profissionais_bp
from routes.scheduling_routes import agendamentos_bp
from routes.auth_routes import auth_bp
from utils.error_handlers import register_error_handlers


def _make_app(bp, prefix, filial_id=1):
    a = Flask(__name__)
    a.config['TESTING'] = True
    a.config['FILIAL_ID'] = filial_id
    a.config['JWT_SECRET_KEY'] = 'test-secret-key-for-tests-only-32bytes-minimum'
    JWTManager(a)
    a.register_blueprint(bp, url_prefix=prefix)
    register_error_handlers(a)
    return a


# ---------- Mismatch de filial_id nos public endpoints ----------

def test_listar_servicos_filial_id_mismatch_400():
    a = _make_app(servicos_bp, '/servicos', filial_id=1)
    r = a.test_client().get('/servicos?filial_id=99')
    assert r.status_code == 400
    assert 'filial' in r.get_json()['erro'].lower()


def test_listar_profissionais_filial_id_mismatch_400():
    a = _make_app(profissionais_bp, '/profissionais', filial_id=1)
    r = a.test_client().get('/profissionais?filial_id=99')
    assert r.status_code == 400
    assert 'filial' in r.get_json()['erro'].lower()


# ---------- Cross-filial em buscas públicas ----------

def test_buscar_servico_cross_filial_404(monkeypatch):
    from dao.service_dao import ServicoDAO
    monkeypatch.setattr(ServicoDAO, 'buscar_por_id', staticmethod(
        lambda sid, filial_id=None: None  # não pertence a esta filial
    ))
    a = _make_app(servicos_bp, '/servicos', filial_id=1)
    r = a.test_client().get('/servicos/99')
    assert r.status_code == 404


def test_buscar_profissional_cross_filial_404(monkeypatch):
    from dao.professional_dao import ProfissionalDAO
    monkeypatch.setattr(ProfissionalDAO, 'buscar_por_id', staticmethod(
        lambda pid, filial_id=None: None
    ))
    a = _make_app(profissionais_bp, '/profissionais', filial_id=1)
    r = a.test_client().get('/profissionais/99')
    assert r.status_code == 404


# ---------- Login de user de outra filial ----------

def test_login_cross_filial_403(monkeypatch):
    """User de outra filial tenta login → 403."""
    from dao.user_dao import UsuarioDAO
    monkeypatch.setattr(UsuarioDAO, 'autenticar', staticmethod(
        lambda e, s: {'id': 1, 'email': 'x@x.com', 'tipo': 'admin',
                      'ativo': 1, 'filial_id': 2}
    ))

    a = _make_app(auth_bp, '/auth', filial_id=1)
    r = a.test_client().post(
        '/auth/login',
        json={'email': 'x@x.com', 'senha': 'pw'},
    )
    assert r.status_code == 403
    assert 'filial' in r.get_json()['erro'].lower() or 'instância' in r.get_json()['erro'].lower()