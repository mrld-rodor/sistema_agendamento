from flask import Blueprint, request, jsonify
from dao.client_dao import ClienteDAO
from dao.professional_dao import ProfissionalDAO
from dao.scheduling_dao import AgendamentoDAO
from datetime import datetime
from dao.service_dao import ServicoDAO
from services.horarios_livres_services import HorariosLivresService
from utils.decorators import admin_required
from utils.db import db_cursor
from flask_jwt_extended import jwt_required
from utils.auth_context import get_current_filial_id
from validators import (
    ValidationError,
    validate_int,
    validate_date,
)

admin_bp = Blueprint("admin", __name__)


# -------------------- AGENDAMENTOS --------------------
# Nota: agendamentos ainda NÃO são filtrados por filial neste step (B.1).
# Será feito em B.3 (junto com AgendamentoDAO).

@admin_bp.route("/agendamentos", methods=["GET"])
@jwt_required()
@admin_required
def listar_agendamentos():
    try:
        profissional_id_raw = request.args.get("profissional_id")
        data_raw = request.args.get("data")

        profissional_id = None
        if profissional_id_raw:
            profissional_id = validate_int(profissional_id_raw, 'profissional_id', min=1)
        data = None
        if data_raw:
            data = validate_date(data_raw, 'data')

        filial_id = get_current_filial_id()
        agendamentos = AgendamentoDAO.listar(data=data, profissional_id=profissional_id, filial_id=filial_id)
        return jsonify(agendamentos)
    except ValidationError:
        raise
    except Exception as e:
        return jsonify({"erro": f"Erro ao listar agendamentos: {str(e)}"}), 500


@admin_bp.route("/agendamentos/<int:id>/remarcar", methods=["PUT"])
@jwt_required()
@admin_required
def remarcar_agendamento(id):
    try:
        filial_id = get_current_filial_id()

        dados = request.get_json()
        if not dados or "data_hora" not in dados:
            return jsonify({"erro": "O campo 'data_hora' é obrigatório"}), 400

        try:
            nova_data = datetime.fromisoformat(dados["data_hora"])
        except ValueError:
            try:
                nova_data = datetime.strptime(dados["data_hora"], "%Y-%m-%d %H:%M:%S")
            except ValueError:
                return jsonify({"erro": "Formato de data/hora inválido. Use ISO ou YYYY-MM-DD HH:MM:SS"}), 400

        agendamento = AgendamentoDAO.buscar_por_id(id, filial_id=filial_id)
        if not agendamento:
            return jsonify({"erro": "Agendamento não encontrado"}), 404

        with db_cursor() as (conn, cur):
            cur.execute(
                "SELECT id FROM profissionais WHERE id = %s FOR UPDATE",
                (agendamento["profissional_id"],),
            )
            if not cur.fetchone():
                return jsonify({"erro": "Profissional não encontrado"}), 404

            disponivel = HorariosLivresService.verificar_disponibilidade(
                profissional_id=agendamento["profissional_id"],
                data_hora_inicio=nova_data,
                duracao_minutos=agendamento["duracao_minutos"],
                ignorar_agendamento_id=id
            )
            if not disponivel:
                return jsonify({"erro": "Horário indisponível para este profissional"}), 409

            sucesso = AgendamentoDAO.remarcar(id, nova_data, conn=conn)
            if not sucesso:
                return jsonify({"erro": "Falha ao remarcar agendamento"}), 500

        return jsonify({"mensagem": "Agendamento remarcado com sucesso"}), 200
    except Exception as e:
        return jsonify({"erro": f"Erro interno: {str(e)}"}), 500


@admin_bp.route("/agendamentos/<int:agendamento_id>", methods=["DELETE"])
@jwt_required()
@admin_required
def deletar_agendamento(agendamento_id):
    try:
        filial_id = get_current_filial_id()
        agendamento = AgendamentoDAO.buscar_por_id(agendamento_id, filial_id=filial_id)
        if not agendamento:
            return jsonify({"erro": "Agendamento não encontrado"}), 404

        sucesso = AgendamentoDAO.deletar(agendamento_id)
        if not sucesso:
            return jsonify({"erro": "Agendamento não encontrado"}), 404
        return jsonify({"mensagem": "Agendamento deletado com sucesso"})
    except Exception as e:
        return jsonify({"erro": f"Erro ao deletar agendamento: {str(e)}"}), 500


# -------------------- STATUS --------------------

@admin_bp.route('/status/agendamentos-hoje', methods=['GET'])
@jwt_required()
@admin_required
def status_agendamentos_hoje():
    try:
        filial_id = get_current_filial_id()
        total = AgendamentoDAO.contar_hoje(filial_id=filial_id)
        return jsonify({'total': total}), 200
    except Exception as e:
        return jsonify({'erro': str(e)}), 500


@admin_bp.route('/status/agendamentos-mes', methods=['GET'])
@jwt_required()
@admin_required
def status_agendamentos_mes():
    try:
        filial_id = get_current_filial_id()
        total = AgendamentoDAO.contar_mes(filial_id=filial_id)
        return jsonify({'total': total}), 200
    except Exception as e:
        return jsonify({'erro': str(e)}), 500


@admin_bp.route('/status/clientes', methods=['GET'])
@jwt_required()
@admin_required
def status_clientes():
    try:
        filial_id = get_current_filial_id()
        total = ClienteDAO.contar(filial_id)
        return jsonify({'total': total}), 200
    except Exception as e:
        return jsonify({'erro': str(e)}), 500


@admin_bp.route('/status/profissionais', methods=['GET'])
@jwt_required()
@admin_required
def status_profissionais():
    try:
        filial_id = get_current_filial_id()
        total = ProfissionalDAO.contar_ativos(filial_id)
        return jsonify({'total': total}), 200
    except Exception as e:
        return jsonify({'erro': str(e)}), 500


@admin_bp.route('/status/servicos', methods=['GET'])
@jwt_required()
@admin_required
def status_servicos():
    try:
        filial_id = get_current_filial_id()
        total = ServicoDAO.contar_ativos(filial_id)
        return jsonify({'total': total}), 200
    except Exception as e:
        return jsonify({'erro': str(e)}), 500


# -------------------- LISTAGENS (Admin) --------------------

@admin_bp.route('/api/clientes', methods=['GET'])
@jwt_required()
@admin_required
def listar_clientes_admin():
    try:
        filial_id = get_current_filial_id()
        clientes = ClienteDAO.listar(filial_id)
        return jsonify(clientes), 200
    except Exception as e:
        return jsonify({'erro': str(e)}), 500


@admin_bp.route('/api/profissionais', methods=['GET'])
@jwt_required()
@admin_required
def listar_profissionais_admin():
    try:
        filial_id = get_current_filial_id()
        incluir_inativos = request.args.get('incluir_inativos', 'false').lower() == 'true'
        apenas_ativos = not incluir_inativos
        profissionais = ProfissionalDAO.listar(apenas_ativos=apenas_ativos, filial_id=filial_id)
        return jsonify(profissionais), 200
    except Exception as e:
        return jsonify({'erro': str(e)}), 500


@admin_bp.route('/api/servicos', methods=['GET'])
@jwt_required()
@admin_required
def listar_servicos_admin():
    try:
        filial_id = get_current_filial_id()
        incluir_inativos = request.args.get('incluir_inativos', 'false').lower() == 'true'
        apenas_ativos = not incluir_inativos
        servicos = ServicoDAO.listar(apenas_ativos=apenas_ativos, filial_id=filial_id)
        return jsonify(servicos), 200
    except Exception as e:
        return jsonify({'erro': str(e)}), 500