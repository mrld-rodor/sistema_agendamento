import logging
logger = logging.getLogger(__name__)
from flask import Blueprint, request, jsonify
from flask_jwt_extended import get_jwt_identity, jwt_required
from dao.client_dao import ClienteDAO
from dao.scheduling_dao import AgendamentoDAO
from dao.user_dao import UsuarioDAO
from utils.decorators import admin_required
from mysql.connector import IntegrityError
from validators import (
    ValidationError,
    require_json_object,
    validate_required,
    validate_string,
)


clientes_bp = Blueprint("clientes", __name__)


@clientes_bp.route("", methods=["POST"])
@jwt_required()
@admin_required
def criar_cliente():
    data = request.get_json(silent=True)
    require_json_object(data)
    validate_required(data, ['nome'])

    nome = validate_string(data['nome'], 'nome', max_length=200)
    email = data.get('email')
    telefone = data.get('telefone')
    if email is not None:
        email = validate_string(email, 'email', allow_empty=True, max_length=200)
        if email == '':
            email = None
    if telefone is not None:
        telefone = validate_string(telefone, 'telefone', allow_empty=True, max_length=50)
        if telefone == '':
            telefone = None

    try:
        cliente_id = ClienteDAO.criar(nome, email, telefone)
    except IntegrityError as e:
        if e.errno == 1062:
            return jsonify({"erro": "Email já cadastrado para outro cliente"}), 409
        raise
    except Exception as e:
        return jsonify({"erro": f"Erro ao criar cliente: {str(e)}"}), 500

    return jsonify({"id": cliente_id}), 201


@clientes_bp.route('/<int:id>', methods=['GET'])
@jwt_required()
def buscar_cliente(id):
    try:
        user_id = get_jwt_identity()
        usuario = UsuarioDAO.buscar_por_id(user_id)
        if not usuario:
            return jsonify({'erro': 'Usuário não encontrado'}), 404

        if usuario['tipo'] == 'admin':
            cliente = ClienteDAO.buscar_por_id(id)
        elif usuario['tipo'] == 'cliente' and usuario.get('cliente_id') == id:
            cliente = ClienteDAO.buscar_por_id(id)
        else:
            return jsonify({'erro': 'Acesso negado'}), 403

        if not cliente:
            return jsonify({'erro': 'Cliente não encontrado'}), 404

        return jsonify(cliente), 200

    except Exception as e:
        logger.error(f"Erro ao buscar cliente: {str(e)}")
        return jsonify({'erro': 'Erro interno no servidor'}), 500


@clientes_bp.route('/<int:id>', methods=['PUT'])
@jwt_required()
def atualizar_cliente(id):
    try:
        user_id = get_jwt_identity()
        usuario = UsuarioDAO.buscar_por_id(user_id)
        if not usuario:
            return jsonify({'erro': 'Usuário não encontrado'}), 404

        if usuario['tipo'] == 'admin':
            pass
        elif usuario['tipo'] == 'cliente' and usuario.get('cliente_id') == id:
            pass
        else:
            return jsonify({'erro': 'Acesso negado'}), 403

        data = request.get_json(silent=True)
        require_json_object(data)

        campos_permitidos = ['nome', 'email', 'telefone']
        if not any(campo in data for campo in campos_permitidos):
            return jsonify({'erro': 'Nenhum campo válido para atualização'}), 400

        if 'nome' in data:
            validate_string(data['nome'], 'nome', max_length=200)
        if 'email' in data and data['email'] is not None:
            validate_string(data['email'], 'email', allow_empty=True, max_length=200)
            if data['email'] == '':
                data['email'] = None
        if 'telefone' in data and data['telefone'] is not None:
            validate_string(data['telefone'], 'telefone', allow_empty=True, max_length=50)
            if data['telefone'] == '':
                data['telefone'] = None

        sucesso = ClienteDAO.atualizar(id, data)

        if not sucesso:
            return jsonify({'erro': 'Cliente não encontrado ou nenhuma alteração realizada'}), 404

        return jsonify({'mensagem': 'Cliente atualizado com sucesso'}), 200

    except ValidationError:
        raise
    except IntegrityError as e:
        if e.errno == 1062:
            return jsonify({'erro': 'Este email já pertence a outro cliente'}), 409
        raise
    except Exception as e:
        logger.error(f"Erro ao atualizar cliente: {str(e)}")
        return jsonify({'erro': 'Erro interno no servidor'}), 500


@clientes_bp.route("/<int:id>", methods=["DELETE"])
@jwt_required()
@admin_required
def deletar_cliente(id):
    try:
        sucesso = ClienteDAO.deletar(id)
    except IntegrityError as e:
        if e.errno == 1451:
            return jsonify({
                "erro": "Cliente possui agendamentos e não pode ser removido. "
                        "Cancele os agendamentos primeiro."
            }), 409
        raise  # outro tipo de erro de integridade — deixa o handler global pegar
    except Exception as e:
        return jsonify({"erro": f"Erro ao deletar cliente: {str(e)}"}), 500

    if not sucesso:
        return jsonify({"erro": "Cliente não encontrado"}), 404

    return jsonify({"mensagem": "Cliente deletado com sucesso"}), 200


@clientes_bp.route('/me/appointments', methods=['GET'])
@jwt_required()
def meus_agendamentos():
    try:
        user_id = get_jwt_identity()
        usuario = UsuarioDAO.buscar_por_id(user_id)
        if not usuario:
            return jsonify({'erro': 'Usuário não encontrado'}), 404

        if usuario['tipo'] != 'cliente':
            return jsonify({'erro': 'Acesso negado'}), 403

        cliente_id = usuario['cliente_id']
        if not cliente_id:
            return jsonify({'erro': 'Cliente não vinculado'}), 400

        agendamentos = AgendamentoDAO.listar(data=None, profissional_id=None, cliente_id=cliente_id)
        return jsonify(agendamentos), 200
    except Exception as e:
        return jsonify({'erro': f'Erro ao buscar agendamentos: {str(e)}'}), 500