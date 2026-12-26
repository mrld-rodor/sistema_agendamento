import logging
logger = logging.getLogger(__name__)
from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import jwt_required
from dao.user_dao import UsuarioDAO
from dao.worktime_dao import HorariosTrabalhoDAO
from dao.blocked_dao import BloqueioDAO
from dao.scheduling_dao import AgendamentoDAO
from dao.professional_dao import ProfissionalDAO
from services.horarios_livres_services import HorariosLivresService
from dao.service_dao import ServicoDAO
from utils.db import db_cursor
from utils.auth_context import get_current_user, get_current_filial_id
from validators import (
    ValidationError,
    require_json_object,
    validate_required,
    validate_int,
    validate_datetime,
    validate_date,
    validate_positive_number,
)

agendamentos_bp = Blueprint("agendamentos", __name__)


@agendamentos_bp.route('', methods=['POST'])
@jwt_required()
def criar_agendamento():
    try:
        user = get_current_user()
        if not user:
            return jsonify({'erro': 'Usuário não encontrado'}), 404

        data = request.get_json(silent=True)
        require_json_object(data)
        validate_required(data, ['cliente_id', 'profissional_id', 'servico_id', 'data_hora'])
        cliente_id = validate_int(data['cliente_id'], 'cliente_id', min=1)
        profissional_id = validate_int(data['profissional_id'], 'profissional_id', min=1)
        servico_id = validate_int(data['servico_id'], 'servico_id', min=1)
        data_hora = validate_datetime(data['data_hora'], 'data_hora')

        filial_id = user['filial_id']

        # Permissão: admin (da própria filial) pode tudo; cliente só para si
        if user['tipo'] == 'admin':
            pass
        elif user['tipo'] == 'cliente' and cliente_id == user.get('cliente_id'):
            pass
        else:
            return jsonify({'erro': 'Acesso negado'}), 403

        servico = ServicoDAO.buscar_por_id(servico_id, filial_id=filial_id)
        if not servico:
            return jsonify({'erro': 'Serviço não encontrado'}), 404

        with db_cursor() as (conn, cur):
            cur.execute(
                "SELECT id FROM profissionais WHERE id = %s AND filial_id = %s FOR UPDATE",
                (profissional_id, filial_id),
            )
            if not cur.fetchone():
                return jsonify({'erro': 'Profissional não encontrado'}), 404

            disponivel = HorariosLivresService.verificar_disponibilidade(
                profissional_id=profissional_id,
                data_hora_inicio=data_hora,
                duracao_minutos=servico['duracao_minutos'],
            )
            if not disponivel:
                return jsonify({'erro': 'Horário indisponível'}), 409

            agendamento_id = AgendamentoDAO.criar(
                cliente_id=cliente_id,
                profissional_id=profissional_id,
                servico_id=servico_id,
                data_hora=data_hora,
                filial_id=filial_id,
                conn=conn,
            )

        return jsonify({'id': agendamento_id, 'mensagem': 'Agendamento criado com sucesso'}), 201
    except ValidationError:
        raise
    except Exception as e:
        logger.error(f"Erro em POST /agendamentos: {str(e)}")
        return jsonify({'erro': 'Erro interno no servidor'}), 500


@agendamentos_bp.route("", methods=["GET"])
@jwt_required()
def listar_agendamentos():
    try:
        user = get_current_user()
        if not user:
            return jsonify({'erro': 'Usuário não encontrado'}), 404

        profissional_id_raw = request.args.get("profissional_id")
        data_raw = request.args.get("data")
        if not profissional_id_raw or not data_raw:
            return jsonify({"erro": "Informe profissional_id e data (YYYY-MM-DD)"}), 400

        profissional_id = validate_int(profissional_id_raw, 'profissional_id', min=1)
        data_obj = validate_date(data_raw, 'data')

        # Permissão
        if user['tipo'] == 'admin':
            # Admin só vê profissionais da própria filial
            prof = ProfissionalDAO.buscar_por_id(profissional_id, filial_id=user['filial_id'])
            if not prof:
                return jsonify({'erro': 'Profissional não encontrado'}), 404
        elif user['tipo'] == 'profissional' and profissional_id == user.get('profissional_id'):
            pass
        else:
            return jsonify({'erro': 'Acesso negado'}), 403

        agendamentos = AgendamentoDAO.listar_por_profissional_e_data(profissional_id, data_obj)
        return jsonify(agendamentos), 200
    except ValidationError:
        raise
    except Exception as e:
        return jsonify({"erro": f"Erro ao listar agendamentos: {str(e)}"}), 500


@agendamentos_bp.route("/semana", methods=["GET"])
@jwt_required()
def agenda_semanal():
    try:
        user = get_current_user()
        if not user:
            return jsonify({'erro': 'Usuário não encontrado'}), 404

        profissional_id_raw = request.args.get("profissional_id")
        data_inicio_raw = request.args.get("data_inicio")
        if not profissional_id_raw or not data_inicio_raw:
            return jsonify({"erro": "Informe profissional_id e data_inicio (YYYY-MM-DD)"}), 400

        profissional_id = validate_int(profissional_id_raw, 'profissional_id', min=1)
        data_inicio = validate_date(data_inicio_raw, 'data_inicio')

        if user['tipo'] == 'admin':
            prof = ProfissionalDAO.buscar_por_id(profissional_id, filial_id=user['filial_id'])
            if not prof:
                return jsonify({'erro': 'Profissional não encontrado'}), 404
        elif user['tipo'] == 'profissional' and profissional_id == user.get('profissional_id'):
            pass
        else:
            return jsonify({'erro': 'Acesso negado'}), 403

        agendamentos = AgendamentoDAO.listar_semana(profissional_id, data_inicio)
        return jsonify(agendamentos), 200
    except ValidationError:
        raise
    except Exception as e:
        return jsonify({"erro": f"Erro ao listar agenda semanal: {str(e)}"}), 500


@agendamentos_bp.route("/mes", methods=["GET"])
@jwt_required()
def calendario_mes():
    try:
        user = get_current_user()
        if not user:
            return jsonify({'erro': 'Usuário não encontrado'}), 404

        profissional_id_raw = request.args.get("profissional_id")
        ano_raw = request.args.get("ano")
        mes_raw = request.args.get("mes")
        if not profissional_id_raw or not ano_raw or not mes_raw:
            return jsonify({"erro": "Informe profissional_id, ano e mes"}), 400

        profissional_id = validate_int(profissional_id_raw, 'profissional_id', min=1)
        ano = validate_int(ano_raw, 'ano', min=1900, max=2100)
        mes = validate_int(mes_raw, 'mes', min=1, max=12)

        if user['tipo'] == 'admin':
            prof = ProfissionalDAO.buscar_por_id(profissional_id, filial_id=user['filial_id'])
            if not prof:
                return jsonify({'erro': 'Profissional não encontrado'}), 404
        elif user['tipo'] == 'profissional' and profissional_id == user.get('profissional_id'):
            pass
        else:
            return jsonify({'erro': 'Acesso negado'}), 403

        calendario = AgendamentoDAO.calendario_mensal(profissional_id, ano, mes)
        return jsonify(calendario), 200
    except ValidationError:
        raise
    except Exception as e:
        return jsonify({"erro": f"Erro ao gerar calendário mensal: {str(e)}"}), 500


@agendamentos_bp.route("/mes-completo", methods=["GET"])
@jwt_required()
def calendario_completo():
    try:
        user = get_current_user()
        if not user:
            return jsonify({'erro': 'Usuário não encontrado'}), 404

        profissional_id_raw = request.args.get("profissional_id")
        ano_raw = request.args.get("ano")
        mes_raw = request.args.get("mes")
        if not profissional_id_raw or not ano_raw or not mes_raw:
            return jsonify({"erro": "Informe profissional_id, ano e mes"}), 400

        profissional_id = validate_int(profissional_id_raw, 'profissional_id', min=1)
        ano = validate_int(ano_raw, 'ano', min=1900, max=2100)
        mes = validate_int(mes_raw, 'mes', min=1, max=12)

        if user['tipo'] == 'admin':
            prof = ProfissionalDAO.buscar_por_id(profissional_id, filial_id=user['filial_id'])
            if not prof:
                return jsonify({'erro': 'Profissional não encontrado'}), 404
        elif user['tipo'] == 'profissional' and profissional_id == user.get('profissional_id'):
            pass
        else:
            return jsonify({'erro': 'Acesso negado'}), 403

        calendario = AgendamentoDAO.calendario_completo(profissional_id, ano, mes)
        return jsonify(calendario), 200
    except ValidationError:
        raise
    except Exception as e:
        return jsonify({"erro": f"Erro ao gerar calendário completo: {str(e)}"}), 500


@agendamentos_bp.route("/horarios-livres", methods=["GET"])
def listar_horarios_livres():
    """
    Público. Valida que o profissional pertence à filial do deploy
    (previne vazamento lateral — descobrir ID de profissional de outra
    filial não dá acesso aos horários dele).
    """
    filial_id = current_app.config['FILIAL_ID']

    profissional_id_raw = request.args.get("profissional_id")
    data_raw = request.args.get("data")
    servico_id_raw = request.args.get("servico_id")
    duracao_raw = request.args.get("duracao")

    if not profissional_id_raw or not data_raw:
        return jsonify({"erro": "Informe profissional_id e data (formato YYYY-MM-DD)"}), 400

    profissional_id = validate_int(profissional_id_raw, 'profissional_id', min=1)
    data = validate_date(data_raw, 'data')

    # Valida que profissional pertence à filial do deploy
    prof = ProfissionalDAO.buscar_por_id(profissional_id, filial_id=filial_id)
    if not prof:
        return jsonify({"erro": "Profissional não encontrado"}), 404

    duracao_necessaria = None
    if servico_id_raw:
        servico_id = validate_int(servico_id_raw, 'servico_id', min=1)
        servico = ServicoDAO.buscar_por_id(servico_id, filial_id=filial_id)
        if not servico:
            return jsonify({"erro": "Serviço não encontrado"}), 404
        duracao_necessaria = servico["duracao_minutos"]
    elif duracao_raw:
        duracao_necessaria = int(validate_positive_number(duracao_raw, 'duracao'))

    try:
        intervalos = HorariosLivresService.calcular_horarios_livres(
            profissional_id=profissional_id,
            data=data,
            duracao_necessaria=duracao_necessaria
        )
    except Exception as e:
        return jsonify({"erro": f"Erro ao calcular horários livres: {str(e)}"}), 500

    resposta = [
        {
            "inicio": inicio.strftime("%H:%M"),
            "fim": fim.strftime("%H:%M")
        }
        for inicio, fim in intervalos
    ]
    return jsonify(resposta), 200


@agendamentos_bp.route('/<int:agendamento_id>', methods=['DELETE'])
@jwt_required()
def deletar_agendamento(agendamento_id):
    try:
        user = get_current_user()
        if not user:
            return jsonify({'erro': 'Usuário não encontrado'}), 404

        agendamento = AgendamentoDAO.buscar_por_id(agendamento_id, filial_id=user['filial_id'])
        if not agendamento:
            return jsonify({'erro': 'Agendamento não encontrado'}), 404

        if user['tipo'] == 'admin':
            pass
        elif user['tipo'] == 'profissional' and agendamento['profissional_id'] == user.get('profissional_id'):
            pass
        elif user['tipo'] == 'cliente' and agendamento['cliente_id'] == user.get('cliente_id'):
            pass
        else:
            return jsonify({'erro': 'Acesso negado'}), 403

        sucesso = AgendamentoDAO.deletar(agendamento_id)
        if not sucesso:
            return jsonify({'erro': 'Erro ao deletar agendamento'}), 500
        return jsonify({'mensagem': 'Agendamento deletado com sucesso'}), 200
    except Exception as e:
        logger.error(f"Erro em DELETE /agendamentos/{agendamento_id}: {str(e)}")
        return jsonify({'erro': 'Erro interno no servidor'}), 500