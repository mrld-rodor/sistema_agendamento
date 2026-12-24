"""
Helpers para acesso ao usuário logado (via JWT).

Padrão de uso:
    from utils.auth_context import get_current_user, get_current_filial_id

    @bp.route('/foo')
    @jwt_required()
    def foo():
        user = get_current_user()
        if not user:
            return jsonify({'erro': 'Usuário não encontrado'}), 404
        filial_id = user['filial_id']
        ...

Cache em g.user:
    Se um decorator (@admin_required, @profissional_required,
    @cliente_required) já rodou no request, o user já está em g.user
    — get_current_user() não faz nova query.
"""
from flask import g
from flask_jwt_extended import get_jwt_identity


def get_current_user():
    """
    Retorna dict do usuário logado, ou None.
    Cacheado em g.user — evita múltiplas queries no mesmo request.
    """
    if hasattr(g, 'user') and g.user is not None:
        return g.user

    from dao.user_dao import UsuarioDAO
    user_id = get_jwt_identity()
    if not user_id:
        return None
    user = UsuarioDAO.buscar_por_id(user_id)
    g.user = user
    return user


def get_current_filial_id():
    """Retorna filial_id do usuário logado, ou None."""
    user = get_current_user()
    return user['filial_id'] if user else None