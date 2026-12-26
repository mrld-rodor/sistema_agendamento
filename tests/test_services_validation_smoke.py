"""Smoke test A7.2b — validação em services_routes."""
import pytest
from flask import Flask
from flask_jwt_extended import JWTManager, create_access_token

from routes.services_routes import servicos_bp
from utils.error_handlers import register_error_handlers


@pytest.fixture
def app():
    a = Flask(__name__)
    a.config['TESTING'] = True
    a.config['JWT_SECRET_KEY'] = 'test-secret-key-for-tests-only-32bytes-minimum'
    JWTManager(a)
    a.register_blueprint(servicos_bp, url_prefix='/servicos')
    register_error_handlers(a)
    return a


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def admin_token(app):
    with app.app_context():
        return create_access_token(identity='1')


def _mock_admin(monkeypatch):
    from dao.user_dao import UsuarioDAO
    monkeypatch.setattr(UsuarioDAO, 'buscar_por_id', staticmethod(
        lambda uid: {'id': 1, 'tipo': 'admin', 'profissional_id': None,
                     'cliente_id': None, 'ativo': True, 'filial_id': 1}
    ))


# ---------- POST /servicos ----------

def test_criar_servico_valido_201(monkeypatch, client, admin_token):
    _mock_admin(monkeypatch)
    from dao.service_dao import ServicoDAO
    chamadas = []
    def fake(**kwargs):
        chamadas.append(kwargs)
        return 42
    monkeypatch.setattr(ServicoDAO, 'criar', staticmethod(fake))

    r = client.post(
        '/servicos',
        json={'nome': 'Corte', 'descricao': 'Corte simples',
              'duracao_minutos': 30, 'preco': 25.0},
        headers={'Authorization': f'Bearer {admin_token}'},
    )
    assert r.status_code == 201
    assert chamadas[0]['nome'] == 'Corte'
    assert chamadas[0]['duracao_minutos'] == 30
    assert chamadas[0]['preco'] == 25.0
    assert chamadas[0]['ativo'] is True
    assert chamadas[0]['filial_id'] == 1  # C1: filial_id passado ao DAO


def test_criar_servico_nome_vazio_400(monkeypatch, client, admin_token):
    _mock_admin(monkeypatch)
    r = client.post(
        '/servicos',
        json={'nome': '', 'duracao_minutos': 30, 'preco': 25.0},
        headers={'Authorization': f'Bearer {admin_token}'},
    )
    assert r.status_code == 400
    assert 'vazio' in r.get_json()['erro'].lower()


def test_criar_servico_duracao_zero_400(monkeypatch, client, admin_token):
    _mock_admin(monkeypatch)
    r = client.post(
        '/servicos',
        json={'nome': 'Corte', 'duracao_minutos': 0, 'preco': 25.0},
        headers={'Authorization': f'Bearer {admin_token}'},
    )
    assert r.status_code == 400


def test_criar_servico_duracao_negativa_400(monkeypatch, client, admin_token):
    _mock_admin(monkeypatch)
    r = client.post(
        '/servicos',
        json={'nome': 'Corte', 'duracao_minutos': -10, 'preco': 25.0},
        headers={'Authorization': f'Bearer {admin_token}'},
    )
    assert r.status_code == 400


def test_criar_servico_preco_negativo_400(monkeypatch, client, admin_token):
    _mock_admin(monkeypatch)
    r = client.post(
        '/servicos',
        json={'nome': 'Corte', 'duracao_minutos': 30, 'preco': -5.0},
        headers={'Authorization': f'Bearer {admin_token}'},
    )
    assert r.status_code == 400


def test_criar_servico_ativo_string_400(monkeypatch, client, admin_token):
    _mock_admin(monkeypatch)
    r = client.post(
        '/servicos',
        json={'nome': 'Corte', 'duracao_minutos': 30, 'preco': 25.0, 'ativo': 'true'},
        headers={'Authorization': f'Bearer {admin_token}'},
    )
    assert r.status_code == 400
    assert 'booleano' in r.get_json()['erro'].lower()


def test_criar_servico_descricao_vazia_ok(monkeypatch, client, admin_token):
    """descricao vazia é válida (allow_empty=True)."""
    _mock_admin(monkeypatch)
    from dao.service_dao import ServicoDAO
    monkeypatch.setattr(ServicoDAO, 'criar', staticmethod(lambda **k: 1))

    r = client.post(
        '/servicos',
        json={'nome': 'Corte', 'descricao': '', 'duracao_minutos': 30, 'preco': 25.0},
        headers={'Authorization': f'Bearer {admin_token}'},
    )
    assert r.status_code == 201


# ---------- PUT /servicos/<id> ----------

def test_atualizar_servico_preco_negativo_400(monkeypatch, client, admin_token):
    """Validação rejeita preço negativo ANTES de chamar o DAO."""
    _mock_admin(monkeypatch)
    from dao.service_dao import ServicoDAO
    monkeypatch.setattr(ServicoDAO, 'atualizar', staticmethod(
        lambda *a, **k: pytest.fail("DAO não deveria ser chamado — validação deveria rejeitar")
    ))

    r = client.put(
        '/servicos/1',
        json={'preco': -10},
        headers={'Authorization': f'Bearer {admin_token}'},
    )
    assert r.status_code == 400


def test_atualizar_servico_duracao_zero_400(monkeypatch, client, admin_token):
    """Validação rejeita duração zero ANTES de chamar o DAO."""
    _mock_admin(monkeypatch)
    from dao.service_dao import ServicoDAO
    monkeypatch.setattr(ServicoDAO, 'atualizar', staticmethod(
        lambda *a, **k: pytest.fail("DAO não deveria ser chamado — validação deveria rejeitar")
    ))

    r = client.put(
        '/servicos/1',
        json={'duracao_minutos': 0},
        headers={'Authorization': f'Bearer {admin_token}'},
    )
    assert r.status_code == 400


def test_atualizar_servico_parcial_ok(monkeypatch, client, admin_token):
    """PUT com só um campo válido — passa."""
    _mock_admin(monkeypatch)
    from dao.service_dao import ServicoDAO
    monkeypatch.setattr(ServicoDAO, 'atualizar', staticmethod(
        lambda id, d, filial_id=None, **k: True
    ))

    r = client.put(
        '/servicos/1',
        json={'nome': 'Novo Nome'},
        headers={'Authorization': f'Bearer {admin_token}'},
    )
    assert r.status_code == 200