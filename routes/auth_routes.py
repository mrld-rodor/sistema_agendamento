from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity
from utils.decorators import admin_required
from dao.user_dao import UsuarioDAO
from dao.client_dao import ClienteDAO
from dao.professional_dao import ProfissionalDAO
from dao.worktime_dao import HorariosTrabalhoDAO
from utils.db import db_cursor
from utils.rate_limit import limiter
from mysql.connector import IntegrityError  
from utils.auth_context import get_current_filial_id

auth_bp = Blueprint('auth', __name__, url_prefix='/auth')

@auth_bp.route('/login', methods=['POST'])
@limiter.limit("5/minute", scope="auth_login")
def login():
    dados = request.get_json()
    if not dados or 'email' not in dados or 'senha' not in dados:
        return jsonify({'erro': 'Email e senha são obrigatórios'}), 400

    usuario = UsuarioDAO.autenticar(dados['email'], dados['senha'])
    if not usuario:
        return jsonify({'erro': 'Credenciais inválidas'}), 401

    if not usuario['ativo']:
        return jsonify({'erro': 'Usuário inativo'}), 403

    # Criar token com identidade = id do usuário
    access_token = create_access_token(identity=str(usuario['id']))
    return jsonify({
        'access_token': access_token,
        'tipo': usuario['tipo']
    }), 200

@auth_bp.route('/me', methods=['GET'])
@jwt_required()
def me():
    user_id = get_jwt_identity()
    usuario = UsuarioDAO.buscar_por_id(user_id)
    if not usuario:
        return jsonify({'erro': 'Usuário não encontrado'}), 404
    # Remove hash antes de retornar
    usuario.pop('senha_hash', None)
    return jsonify(usuario), 200

# Rota para registrar um novo cliente (cria cliente e usuário)
@auth_bp.route('/registro/cliente', methods=['POST'])
@limiter.limit("10/minute", scope="auth_registro_cliente")
def registro_cliente():
    dados = request.get_json()
    campos = ['nome', 'email', 'senha']
    if not dados or not all(c in dados for c in campos):
        return jsonify({'erro': 'Campos obrigatórios: nome, email, senha'}), 400

    if not dados['email'] or not dados['email'].strip():
        return jsonify({'erro': 'Email é obrigatório e não pode ser vazio'}), 400

    if UsuarioDAO.buscar_por_email(dados['email']):
        return jsonify({'erro': 'Email já cadastrado'}), 409

    try:
        with db_cursor() as (conn, _):
            cliente_id = ClienteDAO.criar(
                dados['nome'], dados['email'], dados.get('telefone'),
                conn=conn,
            )
            usuario_id = UsuarioDAO.criar(
                email=dados['email'],
                senha=dados['senha'],
                tipo='cliente',
                cliente_id=cliente_id,
                conn=conn,
            )
    except IntegrityError as e:
        if e.errno == 1062:
            return jsonify({'erro': 'Email já cadastrado'}), 409
        raise
    except Exception as e:
        return jsonify({'erro': f'Erro ao registrar cliente: {str(e)}'}), 500

    return jsonify({
        'cliente_id': cliente_id,
        'usuario_id': usuario_id,
        'mensagem': 'Cliente registrado com sucesso'
    }), 201

# Rota para registrar um profissional (apenas admin pode criar?)
@auth_bp.route('/registro/profissional', methods=['POST'])
@limiter.limit("10/minute", scope="auth_registro_profissional")
@jwt_required()
@admin_required
def registro_profissional():
    dados = request.get_json()
    campos = ['nome', 'especialidade', 'email', 'senha']
    if not dados or not all(c in dados for c in campos):
        return jsonify({'erro': 'Campos obrigatórios: nome, especialidade, email, senha'}), 400

    if not dados['email'] or not dados['email'].strip():
        return jsonify({'erro': 'Email é obrigatório e não pode ser vazio'}), 400

    if UsuarioDAO.buscar_por_email(dados['email']):
        return jsonify({'erro': 'Email já cadastrado'}), 409

    jornada = dados.get('jornada', [])
    if jornada:
        for item in jornada:
            if not all(k in item for k in ('dia_semana', 'hora_inicio', 'hora_fim')):
                return jsonify({'erro': 'Jornada inválida: cada item precisa de dia_semana, hora_inicio, hora_fim'}), 400
            if not isinstance(item['dia_semana'], int) or not (0 <= item['dia_semana'] <= 6):
                return jsonify({'erro': 'Jornada inválida: dia_semana deve ser inteiro entre 0 e 6'}), 400

    filial_id = get_current_filial_id() 
    if not filial_id:
        return jsonify({'erro': 'Usuário sem filial associada'}), 403 
    try:
        with db_cursor() as (conn, _):
            profissional_id = ProfissionalDAO.criar(
                nome=dados['nome'],
                especialidade=dados['especialidade'],
                email=dados['email'],
                telefone=dados.get('telefone'),
                intervalo_minutos=dados.get('intervalo_minutos', 15),
                filial_id=filial_id,
                conn=conn,
            )
            usuario_id = UsuarioDAO.criar(
                email=dados['email'],
                senha=dados['senha'],
                tipo='profissional',
                profissional_id=profissional_id,
                filial_id=filial_id,
                conn=conn,
            )
            for item in jornada:
                HorariosTrabalhoDAO.criar(
                    profissional_id=profissional_id,
                    dia_semana=item['dia_semana'],
                    hora_inicio=item['hora_inicio'],
                    hora_fim=item['hora_fim'],
                    conn=conn,
                )
    except IntegrityError as e:
        if e.errno == 1062:
            return jsonify({'erro': 'Email já cadastrado'}), 409
        raise
    except Exception as e:
        return jsonify({'erro': f'Erro ao registrar profissional: {str(e)}'}), 500

    return jsonify({
        'profissional_id': profissional_id,
        'usuario_id': usuario_id,
        'jornada_salva': len(jornada),
        'mensagem': 'Profissional registrado com sucesso'
    }), 201