"""
Rate limiting — protege contra força bruta e spam de contas.

Limites aplicados (aplicados via @limiter.limit nas rotas):
  - POST /auth/login: 5/min por IP
  - POST /auth/registro/cliente: 10/min por IP
  - POST /auth/registro/profissional: 10/min por IP

Storage:
  - 'memory://' por padrão (1 processo, sem dependência extra)
  - Para multi-instance: RATELIMIT_STORAGE_URI=redis://host:port/0

Habilitado/desabilitado:
  - Em TESTING=True (pytest), fica DESABILITADO por padrão — testes que
    rodam múltiplas vezes na mesma sessão não estouram o limite.
  - RATELIMIT_ENABLED=true no ambiente força ativação mesmo em TESTING
    (usado pelos testes de rate limit).
  - RATELIMIT_ENABLED=false desativa globalmente.

Resposta 429:
  Handler explícito de RateLimitExceeded registrado em init_limiter —
  retorna JSON {"erro": "Muitas requisições. Tente novamente em instantes."}.
  Sem isso, Flask-Limiter retornaria HTML default.

Uso em app.py:
    from utils.rate_limit import init_limiter
    init_limiter(app)

Uso nas rotas:
    from utils.rate_limit import limiter

    @auth_bp.route('/login', methods=['POST'])
    @limiter.limit("5/minute")
    def login():
        ...
"""
import os

from flask import jsonify
from flask_limiter import Limiter
from flask_limiter.errors import RateLimitExceeded
from flask_limiter.util import get_remote_address


# Singleton — decorators @limiter.limit nas rotas referenciam este objeto.
# Config (storage, enabled) é lida em init_limiter(app) a partir de app.config
# + env vars, então este construtor precisa só do key_func.
limiter = Limiter(
    key_func=get_remote_address,
    default_limits=[],  # sem limite global — só rotas explícitas
)


def init_limiter(app):
    """
    Inicializa o limiter na app e registra handler 429 customizado.

    Lê config do ambiente:
      - RATELIMIT_STORAGE_URI (default 'memory://')
      - RATELIMIT_ENABLED (default: 'false' se TESTING=True, 'true' caso contrário)

    Retorna o limiter (útil para testes).
    """
    app.config['RATELIMIT_STORAGE_URI'] = os.getenv(
        'RATELIMIT_STORAGE_URI', 'memory://'
    )
    default_enabled = 'false' if app.config.get('TESTING') else 'true'
    app.config['RATELIMIT_ENABLED'] = (
        os.getenv('RATELIMIT_ENABLED', default_enabled).lower() == 'true'
    )
    app.config['RATELIMIT_HEADERS_ENABLED'] = True

    limiter.init_app(app)

    @app.errorhandler(RateLimitExceeded)
    def _handle_rate_limit(e):
        return jsonify({
            'erro': 'Muitas requisições. Tente novamente em instantes.'
        }), 429

    return limiter