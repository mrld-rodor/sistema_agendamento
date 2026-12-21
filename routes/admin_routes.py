from flask import Blueprint, request, jsonify
from dao.client_dao import ClienteDAO
from dao.professional_dao import ProfissionalDAO
from dao.scheduling_dao import AgendamentoDAO
from dao.blocked_dao import BloqueioDAO
from datetime import datetime
from dao.service_dao import ServicoDAO
from services.horarios_livres_services import HorariosLivresService
from utils.decorators import admin_required
from utils.db import db_cursor
from flask_jwt_extended import jwt_required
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

admin_bp = Blueprint("admin", __name__)


# -------------------- AGENDAMENTOS --------------------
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

        agendamentos = AgendamentoDAO.listar(data=data, profissional_id=profissional_id)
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

        agendamento = AgendamentoDAO.buscar_por_id(id)
        if not agendamento:
            return jsonify({"erro": "Agendamento não encontrado"}), 404

        # C3.b: FOR UPDATE serializa remarcações concorrentes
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


@admin_bp.route("/agenda", methods=["GET"])
@jwt_required()
@admin_required
def agenda_profissional():
    try:
        profissional_id_raw = request.args.get("profissional_id")
        data_raw = request.args.get("data")
        if not profissional_id_raw or not data_raw:
            return jsonify({"erro": "Informe profissional_id e data"}), 400

        profissional_id = validate_int(profissional_id_raw, 'profissional_id', min=1)
        data_obj = validate_date(data_raw, 'data')

        agendamentos = AgendamentoDAO.listar_por_profissional_e_data(profissional_id, data_obj)
        return jsonify(agendamentos)
    except ValidationError:
        raise
    except Exception as e:
        return jsonify({"erro": f"Erro ao buscar agenda: {str(e)}"}), 500


@admin_bp.route("/agendamentos/<int:agendamento_id>", methods=["DELETE"])
@jwt_required()
@admin_required
def deletar_agendamento(agendamento_id):
    try:
        sucesso = AgendamentoDAO.deletar(agendamento_id)
        if not sucesso:
            return jsonify({"erro": "Agendamento não encontrado"}), 404
        return jsonify({"mensagem": "Agendamento deletado com sucesso"})
    except Exception as e:
        return jsonify({"erro": f"Erro ao deletar agendamento: {str(e)}"}), 500


# -------------------- BLOQUEIOS --------------------
@admin_bp.route("/bloquear-dia", methods=["POST"])
@jwt_required()
@admin_required
def bloquear_dia():
    try:
        data = request.get_json(silent=True)
        require_json_object(data)
        validate_required(data, ['profissional_id', 'data'])
        profissional_id = validate_int(data['profissional_id'], 'profissional_id', min=1)
        data_bloqueio = validate_date(data['data'], 'data')

        with db_cursor() as (conn, cur):
            cur.execute(
                "SELECT id FROM profissionais WHERE id = %s FOR UPDATE",
                (profissional_id,),
            )
            if not cur.fetchone():
                return jsonify({"erro": "Profissional não encontrado"}), 404

            BloqueioDAO.bloquear_dia(profissional_id, data_bloqueio, data.get('motivo'), conn=conn)

        return jsonify({"mensagem": "Dia bloqueado com sucesso"})
    except ValidationError:
        raise
    except Exception as e:
        return jsonify({"erro": f"Erro ao bloquear dia: {str(e)}"}), 500


@admin_bp.route("/bloquear-horario", methods=["POST"])
@jwt_required()
@admin_required
def bloquear_horario():
    try:
        data = request.get_json(silent=True)
        require_json_object(data)
        validate_required(data, ['profissional_id', 'data', 'hora_inicio', 'hora_fim'])
        profissional_id = validate_int(data['profissional_id'], 'profissional_id', min=1)
        data_bloqueio = validate_date(data['data'], 'data')
        hora_inicio = validate_time(data['hora_inicio'], 'hora_inicio')
        hora_fim = validate_time(data['hora_fim'], 'hora_fim')
        validate_time_range(hora_inicio, hora_fim)

        with db_cursor() as (conn, cur):
            cur.execute(
                "SELECT id FROM profissionais WHERE id = %s FOR UPDATE",
                (profissional_id,),
            )
            if not cur.fetchone():
                return jsonify({"erro": "Profissional não encontrado"}), 404

            BloqueioDAO.bloquear_horario(
                profissional_id, data_bloqueio, hora_inicio, hora_fim,
                data.get('motivo'), conn=conn
            )

        return jsonify({"mensagem": "Horário bloqueado com sucesso"})
    except ValidationError:
        raise
    except Exception as e:
        return jsonify({"erro": f"Erro ao bloquear horário: {str(e)}"}), 500


@admin_bp.route("/bloquear-periodo", methods=["POST"])
@jwt_required()
@admin_required
def bloquear_periodo():
    try:
        data = request.get_json(silent=True)
        require_json_object(data)
        validate_required(data, ['profissional_id', 'data_inicio', 'data_fim'])
        profissional_id = validate_int(data['profissional_id'], 'profissional_id', min=1)
        inicio = validate_date(data['data_inicio'], 'data_inicio')
        fim = validate_date(data['data_fim'], 'data_fim')
        validate_date_range(inicio, fim)

        with db_cursor() as (conn, cur):
            cur.execute(
                "SELECT id FROM profissionais WHERE id = %s FOR UPDATE",
                (profissional_id,),
            )
            if not cur.fetchone():
                return jsonify({"erro": "Profissional não encontrado"}), 404

            BloqueioDAO.bloquear_periodo(
                profissional_id, inicio, fim, data.get('motivo'), conn=conn
            )

        return jsonify({"mensagem": "Período bloqueado com sucesso"})
    except ValidationError:
        raise
    except Exception as e:
        return jsonify({"erro": f"Erro ao bloquear período: {str(e)}"}), 500


@admin_bp.route("/bloqueios", methods=["GET"])
@jwt_required()
@admin_required
def listar_bloqueios_admin():
    try:
        profissional_id_raw = request.args.get("profissional_id")
        data_raw = request.args.get("data")
        if not profissional_id_raw:
            return jsonify({"erro": "profissional_id obrigatório"}), 400

        profissional_id = validate_int(profissional_id_raw, 'profissional_id', min=1)
        data = None
        if data_raw:
            data = validate_date(data_raw, 'data')

        dados = BloqueioDAO.listar_todos_bloqueios(profissional_id, data)
        return jsonify(dados)
    except ValidationError:
        raise
    except Exception as e:
        return jsonify({"erro": f"Erro ao listar bloqueios: {str(e)}"}), 500


@admin_bp.route("/bloqueios/<int:bloqueio_id>", methods=["DELETE"])
@jwt_required()
@admin_required
def apagar_bloqueio_dia_admin(bloqueio_id):
    try:
        sucesso = BloqueioDAO.apagar_bloqueios_dia(bloqueio_id)
        if not sucesso:
            return jsonify({"erro": "Bloqueio não encontrado"}), 404
        return jsonify({"mensagem": "Bloqueio removido com sucesso"})
    except Exception as e:
        return jsonify({"erro": f"Erro ao deletar bloqueio: {str(e)}"}), 500


@admin_bp.route("/bloqueios/horario/<int:bloqueio_id>", methods=["DELETE"])
@jwt_required()
@admin_required
def apagar_bloqueio_horario_admin(bloqueio_id):
    try:
        sucesso = BloqueioDAO.apagar_bloqueios_horario(bloqueio_id)
        if not sucesso:
            return jsonify({"erro": "Bloqueio não encontrado"}), 404
        return jsonify({"mensagem": "Bloqueio removido com sucesso"})
    except Exception as e:
        return jsonify({"erro": f"Erro ao deletar bloqueio: {str(e)}"}), 500


@admin_bp.route("/bloqueios/recorrente", methods=["POST"])
@jwt_required()
@admin_required
def admin_criar_bloqueio_recorrente():
    try:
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

        with db_cursor() as (conn, cur):
            cur.execute(
                "SELECT id FROM profissionais WHERE id = %s FOR UPDATE",
                (profissional_id,),
            )
            if not cur.fetchone():
                return jsonify({"erro": "Profissional não encontrado"}), 404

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

        return jsonify({"id": bloqueio_id, "mensagem": "Bloqueio recorrente criado com sucesso"}), 201
    except ValidationError:
        raise
    except Exception as e:
        return jsonify({"erro": f"Erro ao criar bloqueio recorrente: {str(e)}"}), 500  


@admin_bp.route("/bloqueios/recorrentes", methods=["GET"])
@jwt_required()
@admin_required
def admin_listar_bloqueios_recorrentes():
    try:
        profissional_id = request.args.get("profissional_id", type=int)
        data_ref = request.args.get("data")
        bloqueios = BloqueioDAO.listar_bloqueios_recorrentes(
            profissional_id=profissional_id,
            data_referencia=data_ref
        )
        return jsonify(bloqueios), 200
    except Exception as e:
        return jsonify({"erro": f"Erro ao listar bloqueios recorrentes: {str(e)}"}), 500


@admin_bp.route("/bloqueios/recorrente/<int:bloqueio_id>", methods=["DELETE"])
@jwt_required()
@admin_required
def admin_deletar_bloqueio_recorrente(bloqueio_id):
    try:
        sucesso = BloqueioDAO.apagar_bloqueio_recorrente(bloqueio_id)
        if not sucesso:
            return jsonify({"erro": "Bloqueio recorrente não encontrado"}), 404
        return jsonify({"mensagem": "Bloqueio recorrente removido com sucesso"})
    except Exception as e:
        return jsonify({"erro": f"Erro ao deletar bloqueio recorrente: {str(e)}"}), 500


@admin_bp.route('/status/agendamentos-hoje', methods=['GET'])
@jwt_required()
@admin_required
def status_agendamentos_hoje():
    try:
        total = AgendamentoDAO.contar_hoje()
        return jsonify({'total': total}), 200
    except Exception as e:
        return jsonify({'erro': str(e)}), 500


@admin_bp.route('/status/agendamentos-mes', methods=['GET'])
@jwt_required()
@admin_required
def status_agendamentos_mes():
    try:
        total = AgendamentoDAO.contar_mes()
        return jsonify({'total': total}), 200
    except Exception as e:
        return jsonify({'erro': str(e)}), 500


@admin_bp.route('/status/clientes', methods=['GET'])
@jwt_required()
@admin_required
def status_clientes():
    try:
        total = ClienteDAO.contar()
        return jsonify({'total': total}), 200
    except Exception as e:
        return jsonify({'erro': str(e)}), 500


@admin_bp.route('/status/profissionais', methods=['GET'])
@jwt_required()
@admin_required
def status_profissionais():
    try:
        total = ProfissionalDAO.contar_ativos()
        return jsonify({'total': total}), 200
    except Exception as e:
        return jsonify({'erro': str(e)}), 500


@admin_bp.route('/status/servicos', methods=['GET'])
@jwt_required()
@admin_required
def status_servicos():
    try:
        total = ServicoDAO.contar_ativos()
        return jsonify({'total': total}), 200
    except Exception as e:
        return jsonify({'erro': str(e)}), 500


# -------------------- CLIENTES (Admin) --------------------
@admin_bp.route('/api/clientes', methods=['GET'])
@jwt_required()
@admin_required
def listar_clientes_admin():
    try:
        clientes = ClienteDAO.listar()
        return jsonify(clientes), 200
    except Exception as e:
        return jsonify({'erro': str(e)}), 500


# -------------------- PROFISSIONAIS (Admin) --------------------
@admin_bp.route('/api/profissionais', methods=['GET'])
@jwt_required()
@admin_required
def listar_profissionais_admin():
    try:
        incluir_inativos = request.args.get('incluir_inativos', 'false').lower() == 'true'
        apenas_ativos = not incluir_inativos
        profissionais = ProfissionalDAO.listar(apenas_ativos=apenas_ativos)
        return jsonify(profissionais), 200
    except Exception as e:
        return jsonify({'erro': str(e)}), 500


# -------------------- SERVIÇOS (Admin) --------------------
@admin_bp.route('/api/servicos', methods=['GET'])
@jwt_required()
@admin_required
def listar_servicos_admin():
    try:
        incluir_inativos = request.args.get('incluir_inativos', 'false').lower() == 'true'
        apenas_ativos = not incluir_inativos
        servicos = ServicoDAO.listar(apenas_ativos=apenas_ativos)
        return jsonify(servicos), 200
    except Exception as e:
        return jsonify({'erro': str(e)}), 500