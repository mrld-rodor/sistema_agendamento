import pytest
from flask import Flask
from validators import ValidationError
from utils.error_handlers import register_error_handlers


@pytest.fixture
def app():
    a = Flask(__name__)
    a.config['TESTING'] = True
    register_error_handlers(a)

    @a.route('/validation-error')
    def validation_error():
        raise ValidationError("campo X inválido")

    @a.route('/validation-error-422')
    def validation_error_422():
        raise ValidationError("inativo", status_code=422)

    @a.route('/boom')
    def boom():
        raise RuntimeError("algo explodiu")

    return a


@pytest.fixture
def client(app):
    return app.test_client()


def test_validation_error_400(client):
    r = client.get('/validation-error')
    assert r.status_code == 400
    assert r.get_json() == {"erro": "campo X inválido"}


def test_validation_error_custom_status(client):
    r = client.get('/validation-error-422')
    assert r.status_code == 422
    assert r.get_json() == {"erro": "inativo"}


def test_404_json(client):
    r = client.get('/rota-que-nao-existe')
    assert r.status_code == 404
    assert r.get_json()['erro'] == "Recurso não encontrado"


def test_405_json(client):
    r = client.post('/validation-error')
    assert r.status_code == 405
    assert r.get_json()['erro'] == "Método não permitido"


def test_500_generico(client):
    r = client.get('/boom')
    assert r.status_code == 500
    assert r.get_json() == {"erro": "Erro interno no servidor"}