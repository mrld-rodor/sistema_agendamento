from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import jwt_required
from dao.service_dao import ServicoDAO
from utils.decorators import admin_required
from utils.auth_context import get_current_filial_id
from mysql.connector import IntegrityError
from validators import (
    ValidationError,
    require_json_object,
    validate_required,
    validate_string,
    validate_int,
    validate_positive_number,
)

servicos_bp = Blueprint("servicos", __name__)


@servicos_bp.route("", methods=["POST"])
@jwt_required()
@admin_required
def criar_servico():
    filial_id = get_current_filial_id()
    if not filial_id:
        return jsonify({"erro": "Usuário sem filial associada"}), 403

    data = request.get_json(silent=True)
    require_json_object(data)
    validate_required(data, ['nome', 'duracao_minutos', 'preco'])

    nome = validate_string(data['nome'], 'nome', max_length=200)
    descricao = validate_string(
        data.get('descricao', ''), 'descricao',
        allow_empty=True, max_length=1000
    )
    duracao_minutos = validate_int(data['duracao_minutos'], 'duracao_minutos', min=1, max=1440)
    preco = validate_positive_number(data['preco'], 'preco')

    ativo = data.get('ativo', True)
    if not isinstance(ativo, bool):
        raise ValidationError("O campo 'ativo' deve ser booleano")

    try:
        servico_id = ServicoDAO.criar(
            nome=nome,
            descricao=descricao,
            duracao_minutos=duracao_minutos,
            preco=preco,
            ativo=ativo,
            filial_id=filial_id,
        )
    except Exception as e:
        return jsonify({"erro": f"Erro ao criar serviço: {str(e)}"}), 500

    return jsonify({"id": servico_id, "mensagem": "Serviço criado com sucesso"}), 201


@servicos_bp.route("", methods=["GET"])
def listar_servicos():
    """
    Público (landing page). Usa FILIAL_ID do deploy (app.config).
    Se ?filial_id for passado, valida contra o config (mismatch → 400).
    """
    incluir_inativos = request.args.get("incluir_inativos", "false").lower() == "true"
    apenas_ativos = not incluir_inativos

    filial_id = current_app.config['FILIAL_ID']
    filial_id_raw = request.args.get("filial_id")
    if filial_id_raw:
        passed = validate_int(filial_id_raw, 'filial_id', min=1)
        if passed != filial_id:
            return jsonify({"erro": "filial_id não corresponde a esta instância"}), 400

    try:
        servicos = ServicoDAO.listar(apenas_ativos=apenas_ativos, filial_id=filial_id)
    except Exception as e:
        return jsonify({"erro": f"Erro ao listar serviços: {str(e)}"}), 500

    return jsonify(servicos), 200


@servicos_bp.route("/<int:id>", methods=["GET"])
def buscar_servico(id):
    """Público. Retorna serviço da filial do deploy; 404 se de outra filial."""
    filial_id = current_app.config['FILIAL_ID']
    try:
        servico = ServicoDAO.buscar_por_id(id, filial_id=filial_id)
    except Exception as e:
        return jsonify({"erro": f"Erro ao buscar serviço: {str(e)}"}), 500

    if not servico:
        return jsonify({"erro": "Serviço não encontrado"}), 404

    return jsonify(servico), 200


@servicos_bp.route("/<int:id>", methods=["PUT"])
@jwt_required()
@admin_required
def atualizar_servico(id):
    filial_id = get_current_filial_id()
    if not filial_id:
        return jsonify({"erro": "Usuário sem filial associada"}), 403

    data = request.get_json(silent=True)
    require_json_object(data)

    # Valida apenas os campos presentes (PUT parcial)
    if 'nome' in data:
        validate_string(data['nome'], 'nome', max_length=200)
    if 'descricao' in data:
        validate_string(data['descricao'], 'descricao', allow_empty=True, max_length=1000)
    if 'duracao_minutos' in data:
        validate_int(data['duracao_minutos'], 'duracao_minutos', min=1, max=1440)
    if 'preco' in data:
        validate_positive_number(data['preco'], 'preco')
    if 'ativo' in data and not isinstance(data['ativo'], bool):
        raise ValidationError("O campo 'ativo' deve ser booleano")

    try:
        sucesso = ServicoDAO.atualizar(id, data, filial_id=filial_id)
    except Exception as e:
        return jsonify({"erro": f"Erro ao atualizar serviço: {str(e)}"}), 500

    if not sucesso:
        return jsonify({"erro": "Serviço não encontrado ou nenhuma alteração realizada"}), 404

    return jsonify({"mensagem": "Serviço atualizado com sucesso"}), 200


@servicos_bp.route("/<int:id>", methods=["DELETE"])
@jwt_required()
@admin_required
def deletar_servico(id):
    filial_id = get_current_filial_id()
    if not filial_id:
        return jsonify({"erro": "Usuário sem filial associada"}), 403

    try:
        sucesso = ServicoDAO.deletar(id, filial_id=filial_id)
    except IntegrityError as e:
        if e.errno == 1451:
            return jsonify({
                "erro": "Serviço possui agendamentos e não pode ser removido. "
                        "Desative-o em vez de excluir (PUT ativo=false)."
            }), 409
        raise
    except Exception as e:
        return jsonify({"erro": f"Erro ao deletar serviço: {str(e)}"}), 500

    if not sucesso:
        return jsonify({"erro": "Serviço não encontrado"}), 404

    return jsonify({"mensagem": "Serviço deletado com sucesso"}), 200