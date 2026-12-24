"""Smoke test dos fixes de rota de profissionais. Rodar: pytest tests/test_professionals_route_smoke.py -v"""
import pytest
from flask import Flask
from flask_jwt_extended import JWTManager, create_access_token

from routes.professionals_routes import profissionais_bp


@pytest.fixture
def app():
    a = Flask(__name__)
    a.config['TESTING'] = True
    a.config['JWT_SECRET_KEY'] = 'test-secret-key-for-tests-only-32bytes-minimum'
    JWTManager(a)
    a.register_blueprint(profissionais_bp, url_prefix='/profissionais')
    return a


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def admin_token(app):
    with app.app_context():
        return create_access_token(identity='1')


def _mock_usuario_admin(monkeypatch):
    """Mocka UsuarioDAO.buscar_por_id para retornar um admin."""
    from dao.user_dao import UsuarioDAO
    monkeypatch.setattr(
        UsuarioDAO,
        'buscar_por_id',
        staticmethod(lambda uid: {'id': 1, 'tipo': 'admin', 'profissional_id': None,
                                   'cliente_id': None, 'ativo': True, 'filial_id': 1}),
    )


def test_put_profissional_aceita_especialidade(monkeypatch, client, admin_token):
    """C2: PUT com 'especialidade' deve chegar ao DAO e retornar 200."""
    _mock_usuario_admin(monkeypatch)

    from dao.professional_dao import ProfissionalDAO
    monkeypatch.setattr(ProfissionalDAO, 'buscar_por_id', staticmethod(
        lambda id, filial_id=None: {'id': id, 'filial_id': filial_id}
    ))

    chamadas = []
    def fake_atualizar(prof_id, dados, filial_id=None, **k):
        chamadas.append((prof_id, dados))
        return True
    monkeypatch.setattr(ProfissionalDAO, 'atualizar', staticmethod(fake_atualizar))

    r = client.put(
        '/profissionais/1',
        json={'especialidade': 'Dentista'},
        headers={'Authorization': f'Bearer {admin_token}'},
    )
    assert r.status_code == 200
    assert chamadas == [(1, {'especialidade': 'Dentista'})]


def test_put_profissional_ignora_profissao(monkeypatch, client, admin_token):
    """C2: campo 'profissao' (legado/errado) não deve mais ser aceito como válido."""
    _mock_usuario_admin(monkeypatch)

    from dao.professional_dao import ProfissionalDAO
    monkeypatch.setattr(ProfissionalDAO, 'buscar_por_id', staticmethod(
        lambda id, filial_id=None: {'id': id, 'filial_id': filial_id}
    ))

    r = client.put(
        '/profissionais/1',
        json={'profissao': 'Dentista'},
        headers={'Authorization': f'Bearer {admin_token}'},
    )
    assert r.status_code == 400
    assert 'Nenhum campo válido' in r.get_json()['erro']