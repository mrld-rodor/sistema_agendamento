"""
Rotas públicas — não exigem autenticação JWT.

POST /public/agendar: cliente anônimo agenda serviço.
  - Se email já existe em clientes → usa cliente existente
  - Se não existe → cria novo cliente
  - Cria agendamento na mesma transação
  - Rate limit: 10/hora por IP
"""
import logging
from flask import Blueprint, request, jsonify, current_app
from mysql.connector import IntegrityError

from dao.client_dao import ClienteDAO
from dao.service_dao import ServicoDAO
from dao.scheduling_dao import AgendamentoDAO
from services.horarios_livres_services import HorariosLivresService
from utils.db import db_cursor
from utils.rate_limit import limiter
from validators import (
    ValidationError,
    require_json_object,
    validate_required,
    validate_string,
    validate_email,
    validate_int,
    validate_datetime,
)

logger = logging.getLogger(__name__)

public_bp = Blueprint('public', __name__)


@public_bp.route('/agendar', methods=['POST'])
@limiter.limit("10/hour")
def public_agendar():
    """
    Cliente agenda sem precisar de login.
    Body JSON: {nome, email, telefone, profissional_id, servico_id, data_hora}
    Retorna: {agendamento_id, cliente_id, mensagem}
    """
    try:
        data = request.get_json(silent=True)
        require_json_object(data)
        validate_required(data, ['nome', 'email', 'telefone', 'profissional_id', 'servico_id', 'data_hora'])

        nome = validate_string(data['nome'], 'nome', max_length=200)
        email = validate_email(data['email'], 'email')
        telefone = validate_string(data['telefone'], 'telefone', max_length=50)
        profissional_id = validate_int(data['profissional_id'], 'profissional_id', min=1)
        servico_id = validate_int(data['servico_id'], 'servico_id', min=1)
        data_hora = validate_datetime(data['data_hora'], 'data_hora')

        filial_id = current_app.config['FILIAL_ID']

        servico = ServicoDAO.buscar_por_id(servico_id, filial_id=filial_id)
        if not servico:
            return jsonify({'erro': 'Serviço não encontrado'}), 404

        try:
            with db_cursor() as (conn, cur):
                # 1. Lock no profissional + obter filial
                cur.execute(
                    "SELECT id, filial_id FROM profissionais WHERE id = %s AND ativo = 1 FOR UPDATE",
                    (profissional_id,)
                )
                prof_row = cur.fetchone()
                if not prof_row:
                    return jsonify({'erro': 'Profissional não encontrado'}), 404
                prof_id, prof_filial_id = prof_row
                if prof_filial_id != filial_id:
                    return jsonify({'erro': 'Profissional não encontrado'}), 404

                # 2. Verifica disponibilidade
                disponivel = HorariosLivresService.verificar_disponibilidade(
                    profissional_id=profissional_id,
                    data_hora_inicio=data_hora,
                    duracao_minutos=servico['duracao_minutos'],
                )
                if not disponivel:
                    return jsonify({'erro': 'Horário indisponível'}), 409

                # 3. Find or create cliente (por filial + email)
                cur.execute(
                    "SELECT id FROM clientes WHERE email = %s AND filial_id = %s",
                    (email, prof_filial_id)
                )
                row = cur.fetchone()
                if row:
                    cliente_id = row[0]
                else:
                    try:
                        cur.execute(
                            "INSERT INTO clientes (nome, email, telefone, filial_id) "
                            "VALUES (%s, %s, %s, %s)",
                            (nome, email, telefone, prof_filial_id)
                        )
                        cliente_id = cur.lastrowid
                    except IntegrityError as e:
                        if e.errno == 1062:
                            cur.execute(
                                "SELECT id FROM clientes WHERE email = %s AND filial_id = %s",
                                (email, prof_filial_id)
                            )
                            row = cur.fetchone()
                            if not row:
                                raise
                            cliente_id = row[0]
                        else:
                            raise

                # 4. Cria agendamento
                agendamento_id = AgendamentoDAO.criar(
                    cliente_id=cliente_id,
                    profissional_id=profissional_id,
                    servico_id=servico_id,
                    data_hora=data_hora,
                    filial_id=prof_filial_id,
                    conn=conn,
                )

            return jsonify({
                'agendamento_id': agendamento_id,
                'cliente_id': cliente_id,
                'mensagem': 'Agendamento criado com sucesso'
            }), 201
        except IntegrityError:
            raise
    except ValidationError:
        raise
    except Exception as e:
        logger.error(f"Erro em POST /public/agendar: {str(e)}")
        return jsonify({'erro': 'Erro interno no servidor'}), 500


@public_bp.route('/filiais-ativas', methods=['GET'])
def listar_filiais_ativas():
    """
    Lista filiais ativas (público, para landing page).
    Uso futuro: landing page pode mostrar seletor se >1 filial ativa.
    Hoje: só 1 filial ativa → landing page usa default filial 1.
    """
    from database.connection import get_connection
    conn = get_connection()
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(
            "SELECT id, nome, slug FROM filiais WHERE ativo = 1 ORDER BY id"
        )
        filiais = cursor.fetchall()
    finally:
        cursor.close()
        conn.close()
    return jsonify(filiais), 200