import logging
logger = logging.getLogger(__name__)
from flask import Blueprint, request, jsonify
from flask_jwt_extended import get_jwt_identity, jwt_required
from dao.blocked_dao import BloqueioDAO
from dao.user_dao import UsuarioDAO
from utils.db import db_cursor
from mysql.connector import IntegrityError
from validators import (
    ValidationError,
    require_json_object,
    validate_required,
    validate_int,
    validate_date,
    validate_time,
    validate_date_range,
    validate_time_range,
)


bloqueios_bp = Blueprint("bloqueios", __name__)


# -------------------- BLOQUEAR DIA --------------------
@bloqueios_bp.route('/bloquear-dia', methods=['POST'])
@jwt_required()
def bloquear_dia():
    try:
        user_id = get_jwt_identity()
        usuario = UsuarioDAO.buscar_por_id(user_id)
        if not usuario:
            return jsonify({'erro': 'Usuário não encontrado'}), 404

        data = request.get_json(silent=True)
        require_json_object(data)
        validate_required(data, ['profissional_id', 'data'])
        profissional_id = validate_int(data['profissional_id'], 'profissional_id', min=1)
        data_bloqueio = validate_date(data['data'], 'data')

        if usuario['tipo'] == 'admin':
            pass
        elif usuario['tipo'] == 'profissional' and profissional_id == usuario.get('profissional_id'):
            pass
        else:
            return jsonify({'erro': 'Acesso negado'}), 403

        with db_cursor() as (conn, cur):
            cur.execute(
                "SELECT id FROM profissionais WHERE id = %s FOR UPDATE",
                (profissional_id,),
            )
            if not cur.fetchone():
                return jsonify({'erro': 'Profissional não encontrado'}), 404

            BloqueioDAO.bloquear_dia(profissional_id, data_bloqueio, data.get('motivo'), conn=conn)

        return jsonify({'mensagem': 'Dia bloqueado com sucesso'}), 201
    except ValidationError:
        raise
    except Exception as e:
        logger.error(f"Erro em POST /bloqueios/bloquear-dia: {str(e)}")
        return jsonify({'erro': 'Erro interno no servidor'}), 500


# -------------------- BLOQUEAR HORÁRIO --------------------
@bloqueios_bp.route('/bloquear-horario', methods=['POST'])
@jwt_required()
def bloquear_horario():
    try:
        user_id = get_jwt_identity()
        usuario = UsuarioDAO.buscar_por_id(user_id)
        if not usuario:
            return jsonify({'erro': 'Usuário não encontrado'}), 404

        data = request.get_json(silent=True)
        require_json_object(data)
        validate_required(data, ['profissional_id', 'data', 'hora_inicio', 'hora_fim'])
        profissional_id = validate_int(data['profissional_id'], 'profissional_id', min=1)
        data_bloqueio = validate_date(data['data'], 'data')
        hora_inicio = validate_time(data['hora_inicio'], 'hora_inicio')
        hora_fim = validate_time(data['hora_fim'], 'hora_fim')
        validate_time_range(hora_inicio, hora_fim)

        if usuario['tipo'] == 'admin':
            pass
        elif usuario['tipo'] == 'profissional' and profissional_id == usuario.get('profissional_id'):
            pass
        else:
            return jsonify({'erro': 'Acesso negado'}), 403

        with db_cursor() as (conn, cur):
            cur.execute(
                "SELECT id FROM profissionais WHERE id = %s FOR UPDATE",
                (profissional_id,),
            )
            if not cur.fetchone():
                return jsonify({'erro': 'Profissional não encontrado'}), 404

            BloqueioDAO.bloquear_horario(
                profissional_id, data_bloqueio, hora_inicio, hora_fim,
                data.get('motivo'), conn=conn
            )

        return jsonify({'mensagem': 'Horário bloqueado com sucesso'}), 201
    except ValidationError:
        raise
    except Exception as e:
        logger.error(f"Erro em POST /bloqueios/bloquear-horario: {str(e)}")
        return jsonify({'erro': 'Erro interno no servidor'}), 500


# -------------------- BLOQUEAR PERÍODO --------------------
@bloqueios_bp.route('/bloquear-periodo', methods=['POST'])
@jwt_required()
def bloquear_periodo():
    try:
        user_id = get_jwt_identity()
        usuario = UsuarioDAO.buscar_por_id(user_id)
        if not usuario:
            return jsonify({'erro': 'Usuário não encontrado'}), 404

        data = request.get_json(silent=True)
        require_json_object(data)
        validate_required(data, ['profissional_id', 'data_inicio', 'data_fim'])
        profissional_id = validate_int(data['profissional_id'], 'profissional_id', min=1)
        inicio = validate_date(data['data_inicio'], 'data_inicio')
        fim = validate_date(data['data_fim'], 'data_fim')
        validate_date_range(inicio, fim)

        if usuario['tipo'] == 'admin':
            pass
        elif usuario['tipo'] == 'profissional' and profissional_id == usuario.get('profissional_id'):
            pass
        else:
            return jsonify({'erro': 'Acesso negado'}), 403

        with db_cursor() as (conn, cur):
            cur.execute(
                "SELECT id FROM profissionais WHERE id = %s FOR UPDATE",
                (profissional_id,),
            )
            if not cur.fetchone():
                return jsonify({'erro': 'Profissional não encontrado'}), 404

            BloqueioDAO.bloquear_periodo(
                profissional_id, inicio, fim, data.get('motivo'), conn=conn
            )

        return jsonify({'mensagem': 'Período bloqueado com sucesso'}), 201
    except ValidationError:
        raise
    except Exception as e:
        logger.error(f"Erro em POST /bloqueios/bloquear-periodo: {str(e)}")
        return jsonify({'erro': 'Erro interno no servidor'}), 500


# -------------------- LISTAR TODOS --------------------
@bloqueios_bp.route('/todos', methods=['GET'])
@jwt_required()
def listar_todos_bloqueios():
    try:
        profissional_id = request.args.get('profissional_id', type=int)
        data = request.args.get('data')
        user_id = get_jwt_identity()
        usuario = UsuarioDAO.buscar_por_id(user_id)
        if not usuario:
            return jsonify({'erro': 'Usuário não encontrado'}), 404

        if usuario['tipo'] == 'admin':
            if not profissional_id:
                return jsonify({'erro': 'Informe profissional_id'}), 400
            dados = BloqueioDAO.listar_todos_bloqueios(profissional_id, data)
        elif usuario['tipo'] == 'profissional':
            dados = BloqueioDAO.listar_todos_bloqueios(usuario['profissional_id'], data)
        else:
            return jsonify({'erro': 'Acesso negado'}), 403

        return jsonify(dados), 200
    except Exception as e:
        logger.error(f"Erro em GET /bloqueios/todos: {str(e)}")
        return jsonify({'erro': 'Erro interno no servidor'}), 500


# -------------------- APAGAR DIA --------------------
@bloqueios_bp.route('/apagar-dia/<int:bloqueio_id>', methods=['DELETE'])
@jwt_required()
def apagar_bloqueios_dia(bloqueio_id):
    try:
        user_id = get_jwt_identity()
        usuario = UsuarioDAO.buscar_por_id(user_id)
        if not usuario:
            return jsonify({'erro': 'Usuário não encontrado'}), 404

        bloqueio = BloqueioDAO.buscar_bloqueio_dia_por_id(bloqueio_id)
        if not bloqueio:
            return jsonify({'erro': 'Bloqueio não encontrado'}), 404

        if usuario['tipo'] != 'admin' and bloqueio['profissional_id'] != usuario.get('profissional_id'):
            return jsonify({'erro': 'Acesso negado'}), 403

        sucesso = BloqueioDAO.apagar_bloqueios_dia(bloqueio_id)
        if not sucesso:
            return jsonify({'erro': 'Bloqueio não encontrado'}), 404

        return jsonify({'mensagem': 'Bloqueio removido'}), 200
    except Exception as e:
        logger.error(f"Erro em DELETE /bloqueios/apagar-dia/{bloqueio_id}: {str(e)}")
        return jsonify({'erro': 'Erro interno no servidor'}), 500


# -------------------- APAGAR HORÁRIO --------------------
@bloqueios_bp.route('/apagar-horario/<int:bloqueio_id>', methods=['DELETE'])
@jwt_required()
def apagar_bloqueios_horario(bloqueio_id):
    try:
        user_id = get_jwt_identity()
        usuario = UsuarioDAO.buscar_por_id(user_id)
        if not usuario:
            return jsonify({'erro': 'Usuário não encontrado'}), 404

        bloqueio = BloqueioDAO.buscar_bloqueio_horario_por_id(bloqueio_id)
        if not bloqueio:
            return jsonify({'erro': 'Bloqueio não encontrado'}), 404

        if usuario['tipo'] != 'admin' and bloqueio['profissional_id'] != usuario.get('profissional_id'):
            return jsonify({'erro': 'Acesso negado'}), 403

        sucesso = BloqueioDAO.apagar_bloqueios_horario(bloqueio_id)
        if not sucesso:
            return jsonify({'erro': 'Bloqueio não encontrado'}), 404

        return jsonify({'mensagem': 'Bloqueio removido'}), 200
    except Exception as e:
        logger.error(f"Erro em DELETE /bloqueios/apagar-horario/{bloqueio_id}: {str(e)}")
        return jsonify({'erro': 'Erro interno no servidor'}), 500


# -------------------- CRIAR BLOQUEIO RECORRENTE --------------------
@bloqueios_bp.route('/recorrente', methods=['POST'])
@jwt_required()
def criar_bloqueio_recorrente():
    try:
        user_id = get_jwt_identity()
        usuario = UsuarioDAO.buscar_por_id(user_id)
        if not usuario:
            return jsonify({'erro': 'Usuário não encontrado'}), 404

        data = request.get_json(silent=True)
        require_json_object(data)
        validate_required(data, ['profissional_id', 'dia_semana', 'hora_inicio', 'hora_fim'])
        profissional_id = validate_int(data['profissional_id'], 'profissional_id', min=1)
        dia_semana = validate_int(data['dia_semana'], 'dia_semana', min=0, max=6)
        hora_inicio = validate_time(data['hora_inicio'], 'hora_inicio')
        hora_fim = validate_time(data['hora_fim'], 'hora_fim')
        validate_time_range(hora_inicio, hora_fim)

        data_inicio = None
        if data.get('data_inicio') is not None:
            data_inicio = validate_date(data['data_inicio'], 'data_inicio')
        data_fim = None
        if data.get('data_fim') is not None:
            data_fim = validate_date(data['data_fim'], 'data_fim')
        if data_inicio and data_fim:
            validate_date_range(data_inicio, data_fim)

        if usuario['tipo'] == 'admin':
            pass
        elif usuario['tipo'] == 'profissional' and profissional_id == usuario.get('profissional_id'):
            pass
        else:
            return jsonify({'erro': 'Acesso negado'}), 403

        with db_cursor() as (conn, cur):
            cur.execute(
                "SELECT id FROM profissionais WHERE id = %s FOR UPDATE",
                (profissional_id,),
            )
            if not cur.fetchone():
                return jsonify({'erro': 'Profissional não encontrado'}), 404

            bloqueio_id = BloqueioDAO.criar_bloqueio_recorrente(
                profissional_id=profissional_id,
                dia_semana=dia_semana,
                hora_inicio=hora_inicio,
                hora_fim=hora_fim,
                data_inicio=data_inicio,
                data_fim=data_fim,
                motivo=data.get('motivo'),
                conn=conn,
            )

        return jsonify({'id': bloqueio_id, 'mensagem': 'Bloqueio recorrente criado com sucesso'}), 201
    except ValidationError:
        raise
    except Exception as e:
        logger.error(f"Erro em POST /bloqueios/recorrente: {str(e)}")
        return jsonify({'erro': 'Erro interno no servidor'}), 500


# -------------------- DELETAR BLOQUEIO RECORRENTE --------------------
@bloqueios_bp.route('/recorrente/<int:bloqueio_id>', methods=['DELETE'])
@jwt_required()
def deletar_bloqueio_recorrente(bloqueio_id):
    try:
        user_id = get_jwt_identity()
        usuario = UsuarioDAO.buscar_por_id(user_id)
        if not usuario:
            return jsonify({'erro': 'Usuário não encontrado'}), 404

        bloqueio = BloqueioDAO.buscar_bloqueio_recorrente_por_id(bloqueio_id)
        if not bloqueio:
            return jsonify({'erro': 'Bloqueio recorrente não encontrado'}), 404

        if usuario['tipo'] != 'admin' and bloqueio['profissional_id'] != usuario.get('profissional_id'):
            return jsonify({'erro': 'Acesso negado'}), 403

        sucesso = BloqueioDAO.apagar_bloqueio_recorrente(bloqueio_id)
        if not sucesso:
            return jsonify({'erro': 'Bloqueio recorrente não encontrado'}), 404

        return jsonify({'mensagem': 'Bloqueio recorrente removido com sucesso'}), 200
    except Exception as e:
        logger.error(f"Erro em DELETE /bloqueios/recorrente/{bloqueio_id}: {str(e)}")
        return jsonify({'erro': 'Erro interno no servidor'}), 500

# -------------------- ATUALIZAR BLOQUEIO DE DIA --------------------
@bloqueios_bp.route('/dia/<int:bloqueio_id>', methods=['PUT'])
@jwt_required()
def atualizar_bloqueio_dia(bloqueio_id):
    try:
        user_id = get_jwt_identity()
        usuario = UsuarioDAO.buscar_por_id(user_id)
        if not usuario:
            return jsonify({'erro': 'Usuário não encontrado'}), 404

        bloqueio = BloqueioDAO.buscar_bloqueio_dia_por_id(bloqueio_id)
        if not bloqueio:
            return jsonify({'erro': 'Bloqueio não encontrado'}), 404

        if usuario['tipo'] == 'admin':
            pass
        elif usuario['tipo'] == 'profissional' and bloqueio['profissional_id'] == usuario.get('profissional_id'):
            pass
        else:
            return jsonify({'erro': 'Acesso negado'}), 403

        data = request.get_json(silent=True)
        require_json_object(data)
        validate_required(data, ['data'])
        data_bloqueio = validate_date(data['data'], 'data')

        BloqueioDAO.atualizar_dia(bloqueio_id, data_bloqueio, data.get('motivo'))

        return jsonify({'mensagem': 'Bloqueio atualizado com sucesso'}), 200
    except IntegrityError as e:
        if e.errno == 1062:
            return jsonify({'erro': 'Já existe um bloqueio para essa data'}), 409
        raise
    except ValidationError:
        raise
    except Exception as e:
        logger.error(f"Erro em PUT /bloqueios/dia/{bloqueio_id}: {str(e)}")
        return jsonify({'erro': 'Erro interno no servidor'}), 500


# -------------------- ATUALIZAR BLOQUEIO DE HORÁRIO --------------------
@bloqueios_bp.route('/horario/<int:bloqueio_id>', methods=['PUT'])
@jwt_required()
def atualizar_bloqueio_horario(bloqueio_id):
    try:
        user_id = get_jwt_identity()
        usuario = UsuarioDAO.buscar_por_id(user_id)
        if not usuario:
            return jsonify({'erro': 'Usuário não encontrado'}), 404

        bloqueio = BloqueioDAO.buscar_bloqueio_horario_por_id(bloqueio_id)
        if not bloqueio:
            return jsonify({'erro': 'Bloqueio não encontrado'}), 404

        if usuario['tipo'] == 'admin':
            pass
        elif usuario['tipo'] == 'profissional' and bloqueio['profissional_id'] == usuario.get('profissional_id'):
            pass
        else:
            return jsonify({'erro': 'Acesso negado'}), 403

        data = request.get_json(silent=True)
        require_json_object(data)
        validate_required(data, ['data', 'hora_inicio', 'hora_fim'])
        data_bloqueio = validate_date(data['data'], 'data')
        hora_inicio = validate_time(data['hora_inicio'], 'hora_inicio')
        hora_fim = validate_time(data['hora_fim'], 'hora_fim')
        validate_time_range(hora_inicio, hora_fim)

        BloqueioDAO.atualizar_horario(
            bloqueio_id, data_bloqueio, hora_inicio, hora_fim, data.get('motivo')
        )

        return jsonify({'mensagem': 'Bloqueio atualizado com sucesso'}), 200
    except ValidationError:
        raise
    except Exception as e:
        logger.error(f"Erro em PUT /bloqueios/horario/{bloqueio_id}: {str(e)}")
        return jsonify({'erro': 'Erro interno no servidor'}), 500


# -------------------- ATUALIZAR BLOQUEIO RECORRENTE --------------------
@bloqueios_bp.route('/recorrente/<int:bloqueio_id>', methods=['PUT'])
@jwt_required()
def atualizar_bloqueio_recorrente(bloqueio_id):
    try:
        user_id = get_jwt_identity()
        usuario = UsuarioDAO.buscar_por_id(user_id)
        if not usuario:
            return jsonify({'erro': 'Usuário não encontrado'}), 404

        bloqueio = BloqueioDAO.buscar_bloqueio_recorrente_por_id(bloqueio_id)
        if not bloqueio:
            return jsonify({'erro': 'Bloqueio não encontrado'}), 404

        if usuario['tipo'] == 'admin':
            pass
        elif usuario['tipo'] == 'profissional' and bloqueio['profissional_id'] == usuario.get('profissional_id'):
            pass
        else:
            return jsonify({'erro': 'Acesso negado'}), 403

        data = request.get_json(silent=True)
        require_json_object(data)
        validate_required(data, ['dia_semana', 'hora_inicio', 'hora_fim'])
        dia_semana = validate_int(data['dia_semana'], 'dia_semana', min=0, max=6)
        hora_inicio = validate_time(data['hora_inicio'], 'hora_inicio')
        hora_fim = validate_time(data['hora_fim'], 'hora_fim')
        validate_time_range(hora_inicio, hora_fim)

        data_inicio = None
        if data.get('data_inicio') is not None:
            data_inicio = validate_date(data['data_inicio'], 'data_inicio')
        data_fim = None
        if data.get('data_fim') is not None:
            data_fim = validate_date(data['data_fim'], 'data_fim')
        if data_inicio and data_fim:
            validate_date_range(data_inicio, data_fim)

        BloqueioDAO.atualizar_recorrente(
            bloqueio_id, dia_semana, hora_inicio, hora_fim,
            data_inicio, data_fim, data.get('motivo')
        )

        return jsonify({'mensagem': 'Bloqueio atualizado com sucesso'}), 200
    except ValidationError:
        raise
    except Exception as e:
        logger.error(f"Erro em PUT /bloqueios/recorrente/{bloqueio_id}: {str(e)}")
        return jsonify({'erro': 'Erro interno no servidor'}), 500