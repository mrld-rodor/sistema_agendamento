from datetime import timedelta
import pytest
from utils.app_config import (
    ConfigError,
    get_jwt_access_token_expires,
    get_jwt_secret,
    is_debug,
    is_production,
)


def test_is_debug_default_false(monkeypatch):
    monkeypatch.delenv('FLASK_DEBUG', raising=False)
    assert is_debug() is False


@pytest.mark.parametrize("val", ['1', 'true', 'True', 'yes', 'on'])
def test_is_debug_truthy(monkeypatch, val):
    monkeypatch.setenv('FLASK_DEBUG', val)
    assert is_debug() is True


def test_is_production_true(monkeypatch):
    monkeypatch.setenv('FLASK_ENV', 'production')
    assert is_production() is True


def test_is_production_false(monkeypatch):
    monkeypatch.delenv('FLASK_ENV', raising=False)
    assert is_production() is False


def test_get_jwt_secret_from_env(monkeypatch):
    monkeypatch.setenv('JWT_SECRET_KEY', 's3cr3t')
    assert get_jwt_secret() == 's3cr3t'


def test_get_jwt_secret_dev_fallback(monkeypatch):
    monkeypatch.delenv('JWT_SECRET_KEY', raising=False)
    monkeypatch.delenv('FLASK_ENV', raising=False)
    assert get_jwt_secret().startswith('dev-')


def test_get_jwt_secret_production_fail_fast(monkeypatch):
    monkeypatch.setenv('FLASK_ENV', 'production')
    monkeypatch.delenv('JWT_SECRET_KEY', raising=False)
    with pytest.raises(ConfigError, match="JWT_SECRET_KEY"):
        get_jwt_secret()


def test_jwt_expires_default_60min(monkeypatch):
    monkeypatch.delenv('JWT_ACCESS_TOKEN_EXPIRES_MINUTES', raising=False)
    assert get_jwt_access_token_expires() == timedelta(minutes=60)


def test_jwt_expires_custom(monkeypatch):
    monkeypatch.setenv('JWT_ACCESS_TOKEN_EXPIRES_MINUTES', '15')
    assert get_jwt_access_token_expires() == timedelta(minutes=15)


def test_jwt_expires_invalido(monkeypatch):
    monkeypatch.setenv('JWT_ACCESS_TOKEN_EXPIRES_MINUTES', 'abc')
    with pytest.raises(ConfigError):
        get_jwt_access_token_expires()


def test_jwt_expires_zero_invalido(monkeypatch):
    monkeypatch.setenv('JWT_ACCESS_TOKEN_EXPIRES_MINUTES', '0')
    with pytest.raises(ConfigError):
        get_jwt_access_token_expires()


def test_get_filial_id_from_env(monkeypatch):
    from utils.app_config import get_filial_id
    monkeypatch.setenv('FILIAL_ID', '5')
    assert get_filial_id() == 5


def test_get_filial_id_dev_fallback(monkeypatch):
    from utils.app_config import get_filial_id
    monkeypatch.delenv('FILIAL_ID', raising=False)
    monkeypatch.delenv('FLASK_ENV', raising=False)
    assert get_filial_id() == 1


def test_get_filial_id_production_fail_fast(monkeypatch):
    from utils.app_config import get_filial_id
    monkeypatch.setenv('FLASK_ENV', 'production')
    monkeypatch.delenv('FILIAL_ID', raising=False)
    with pytest.raises(Exception, match="FILIAL_ID"):
        get_filial_id()


def test_get_filial_id_invalido(monkeypatch):
    from utils.app_config import get_filial_id
    monkeypatch.setenv('FILIAL_ID', 'abc')
    with pytest.raises(Exception, match="FILIAL_ID"):
        get_filial_id() 