from datetime import date, datetime

from flask import Blueprint, request, jsonify
from flask_jwt_extended import get_jwt_identity, jwt_required
from dao.blocked_dao import BloqueioDAO
from dao.professional_dao import ProfissionalDAO
from dao.user_dao import UsuarioDAO
from utils.decorators import admin_required
from mysql.connector import IntegrityError  
from validators import (
    ValidationError,
    require_json_object,
    validate_required,
    validate_string,
    validate_int,
)


profissionais_bp = Blueprint("profissionais", __name__)


@profissionais_bp.route("", methods=["POST"])
@jwt_required()
@admin_required
def criar_profissional():
    data = request.get_json(silent=True)
    require_json_object(data)
    validate_required(data, ['nome', 'especialidade'])

    nome = validate_string(data['nome'], 'nome', max_length=200)
    especialidade = validate_string(data['especialidade'], 'especialidade', max_length=200)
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
    intervalo_minutos = validate_int(
        data.get('intervalo_minutos', 15), 'intervalo_minutos', min=0, max=120
    )

    try:
        profissional_id = ProfissionalDAO.criar(
            nome=nome,
            especialidade=especialidade,
            email=email,
            telefone=telefone,
            intervalo_minutos=intervalo_minutos
        )
    except IntegrityError as e:
        if e.errno == 1062:
            return jsonify({"erro": "Email já cadastrado para outro profissional"}), 409
        raise
    except Exception as e:
        return jsonify({"erro": f"Erro ao criar profissional: {str(e)}"}), 500

    return jsonify({"id": profissional_id, "mensagem": "Profissional criado com sucesso"}), 201


@profissionais_bp.route("", methods=["GET"])
def listar_profissionais():
    incluir_inativos = request.args.get("incluir_inativos", "false").lower() == "true"
    apenas_ativos = not incluir_inativos

    try:
        profissionais = ProfissionalDAO.listar(apenas_ativos=apenas_ativos)
    except Exception as e:
        return jsonify({"erro": f"Erro ao listar profissionais: {str(e)}"}), 500

    return jsonify(profissionais), 200


@profissionais_bp.route("/<int:id>", methods=["GET"])
def buscar_profissional(id):
    try:
        profissional = ProfissionalDAO.buscar_por_id(id)
    except Exception as e:
        return jsonify({"erro": f"Erro ao buscar profissional: {str(e)}"}), 500

    if not profissional:
        return jsonify({"erro": "Profissional não encontrado"}), 404

    return jsonify(profissional), 200


@profissionais_bp.route('/<int:id>', methods=['PUT'])
@jwt_required()
def atualizar_profissional(id):
    try:
        user_id = get_jwt_identity()
        usuario = UsuarioDAO.buscar_por_id(user_id)
        if not usuario:
            return jsonify({'erro': 'Usuário não encontrado'}), 404

        if usuario['tipo'] == 'admin':
            pass
        elif usuario['tipo'] == 'profissional' and usuario.get('profissional_id') == id:
            pass
        else:
            return jsonify({'erro': 'Acesso negado'}), 403

        data = request.get_json(silent=True)
        require_json_object(data)

        campos_permitidos = ['nome', 'especialidade', 'email', 'telefone', 'intervalo_minutos', 'ativo']
        if not any(campo in data for campo in campos_permitidos):
            return jsonify({'erro': 'Nenhum campo válido para atualização'}), 400

        # Valida apenas campos presentes
        if 'nome' in data:
            validate_string(data['nome'], 'nome', max_length=200)
        if 'especialidade' in data:
            validate_string(data['especialidade'], 'especialidade', max_length=200)
        if 'email' in data and data['email'] is not None:
            validate_string(data['email'], 'email', allow_empty=True, max_length=200)
            if data['email'] == '':
                data['email'] = None
        if 'telefone' in data and data['telefone'] is not None:
            validate_string(data['telefone'], 'telefone', allow_empty=True, max_length=50)
            if data['telefone'] == '':
                data['telefone'] = None
        if 'intervalo_minutos' in data:
            validate_int(data['intervalo_minutos'], 'intervalo_minutos', min=0, max=120)
        if 'ativo' in data and not isinstance(data['ativo'], bool):
            raise ValidationError("O campo 'ativo' deve ser booleano")

        try:
            sucesso = ProfissionalDAO.atualizar(id, data)
        except IntegrityError as e:
            if e.errno == 1062:
                return jsonify({'erro': 'Este email já pertence a outro profissional'}), 409
            raise
        except Exception as e:
            return jsonify({'erro': f'Erro ao atualizar profissional: {str(e)}'}), 500

        if not sucesso:
            return jsonify({'erro': 'Profissional não encontrado ou nenhuma alteração realizada'}), 404

        return jsonify({'mensagem': 'Profissional atualizado com sucesso'}), 200

    except ValidationError:
        raise
    except Exception as e:
        return jsonify({'erro': 'Erro interno no servidor'}), 500


@profissionais_bp.route("/<int:id>", methods=["DELETE"])
@jwt_required()
@admin_required
def deletar_profissional(id):
    try:
        sucesso = ProfissionalDAO.deletar(id)
    except IntegrityError as e:
        if e.errno == 1451:
            return jsonify({
                "erro": "Profissional possui agendamentos e não pode ser removido. "
                        "Cancele os agendamentos primeiro ou desative-o (PUT ativo=false)."
            }), 409
        raise
    except Exception as e:
        return jsonify({"erro": f"Erro ao deletar profissional: {str(e)}"}), 500

    if not sucesso:
        return jsonify({"erro": "Profissional não encontrado"}), 404

    return jsonify({"mensagem": "Profissional deletado com sucesso"}), 200


@profissionais_bp.route('/<int:id>/bloqueios', methods=['GET'])
@jwt_required()
def get_profissional_blocks(id):
    try:
        user_id = get_jwt_identity()
        usuario = UsuarioDAO.buscar_por_id(user_id)
        if not usuario:
            return jsonify({'erro': 'Usuário não encontrado'}), 404

        if usuario['tipo'] != 'admin' and usuario.get('profissional_id') != id:
            return jsonify({'erro': 'Acesso negado'}), 403

        dias = BloqueioDAO.dias_bloqueados(id)
        horarios = BloqueioDAO.horarios_bloqueados_do_dia(id)
        recorrentes = BloqueioDAO.listar_bloqueios_recorrentes(profissional_id=id)

        for d in dias:
            if isinstance(d.get('data'), (date, datetime)):
                d['data'] = d['data'].isoformat()
        for h in horarios:
            if isinstance(h.get('data'), (date, datetime)):
                h['data'] = h['data'].isoformat()

        return jsonify({
            'dias': dias,
            'horarios': horarios,
            'recorrentes': recorrentes
        }), 200
    except Exception as e:
        return jsonify({'erro': f'Erro ao buscar bloqueios: {str(e)}'}), 500