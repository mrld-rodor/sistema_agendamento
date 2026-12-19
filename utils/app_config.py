"""
Configuração da aplicação Flask com fail-fast.

Env vars:
  - JWT_SECRET_KEY: obrigatória em produção (FLASK_ENV=production)
  - JWT_ACCESS_TOKEN_EXPIRES_MINUTES: padrão 60
  - FLASK_DEBUG: padrão 'false' (seguro)
  - FLASK_ENV: 'production' ativa o fail-fast
"""
import os
from datetime import timedelta


class ConfigError(RuntimeError):
    """Configuração inválida — app não deve subir."""


_DEV_JWT_SECRET = 'dev-nao-use-em-producao-1234567890'


def is_debug() -> bool:
    return os.getenv('FLASK_DEBUG', 'false').strip().lower() in ('1', 'true', 'yes', 'on')


def is_production() -> bool:
    return os.getenv('FLASK_ENV', '').strip().lower() == 'production'


def get_jwt_secret() -> str:
    secret = os.getenv('JWT_SECRET_KEY')
    if secret:
        return secret
    if is_production():
        raise ConfigError(
            "JWT_SECRET_KEY é obrigatória em produção (FLASK_ENV=production)."
        )
    return _DEV_JWT_SECRET


def get_jwt_access_token_expires() -> timedelta:
    raw = os.getenv('JWT_ACCESS_TOKEN_EXPIRES_MINUTES', '60')
    try:
        minutes = int(raw)
    except ValueError:
        raise ConfigError(
            f"JWT_ACCESS_TOKEN_EXPIRES_MINUTES deve ser inteiro, recebido: {raw!r}"
        )
    if minutes <= 0:
        raise ConfigError(
            f"JWT_ACCESS_TOKEN_EXPIRES_MINUTES deve ser > 0, recebido: {minutes}"
        )
    return timedelta(minutes=minutes)