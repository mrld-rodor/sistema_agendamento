"""
Handlers de erro globais (JSON consistente em toda a API).
"""
import logging
from flask import jsonify
from werkzeug.exceptions import HTTPException
from validators import ValidationError

logger = logging.getLogger(__name__)

_HTTP_MESSAGES = {
    400: "Requisição inválida",
    401: "Não autenticado",
    403: "Acesso negado",
    404: "Recurso não encontrado",
    405: "Método não permitido",
    409: "Conflito com o estado atual do recurso",
    422: "Dados inválidos",
    429: "Muitas requisições",
}


def _default_message(status_code: int, original_description: str = '') -> str:
    msg = _HTTP_MESSAGES.get(status_code)
    if msg:
        return msg
    return original_description or f"Erro {status_code}"


def register_error_handlers(app):
    @app.errorhandler(ValidationError)
    def handle_validation_error(e: ValidationError):
        return jsonify({'erro': str(e)}), e.status_code

    @app.errorhandler(HTTPException)
    def handle_http_exception(e: HTTPException):
        status = e.code or 500
        if status >= 500:
            logger.exception("HTTPException 5xx", exc_info=e)
            return jsonify({'erro': 'Erro interno no servidor'}), status
        return jsonify({'erro': _default_message(status, e.description)}), status

    @app.errorhandler(Exception)
    def handle_unexpected_exception(e: Exception):
        logger.exception("Exceção não tratada")
        return jsonify({'erro': 'Erro interno no servidor'}), 500


def register_jwt_handlers(jwt):
    @jwt.unauthorized_loader
    def missing_token(reason):
        return jsonify({'erro': 'Token de acesso ausente ou inválido'}), 401

    @jwt.expired_token_loader
    def expired_token(jwt_header, jwt_payload):
        return jsonify({'erro': 'Token expirado'}), 401

    @jwt.invalid_token_loader
    def invalid_token(reason):
        return jsonify({'erro': 'Token inválido'}), 422

    @jwt.revoked_token_loader
    def revoked_token(jwt_header, jwt_payload):
        return jsonify({'erro': 'Token revogado'}), 401

    @jwt.needs_fresh_token_loader
    def needs_fresh_token(jwt_header, jwt_payload):
        return jsonify({'erro': 'Token precisa ser renovado'}), 401