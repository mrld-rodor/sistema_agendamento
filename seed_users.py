"""
Cria os usuários correspondentes aos dados criados por seed_dev.sql.

Pré-requisito: rodar seed_dev.sql antes (cria clientes 1-5, profissionais 1-3).

Uso:
    FILIAL_ID=1 python seed_users.py     # ou sem env (default 1)

Senha de TODOS os usuários: senha123
"""
import os
from dao.user_dao import UsuarioDAO
from dao.client_dao import ClienteDAO
from dao.professional_dao import ProfissionalDAO


SENHA = 'senha123'
FILIAL_ID = int(os.getenv('FILIAL_ID', '1'))


def seed():
    criados = []
    existentes = []
    erros = []

    # ---------- Admin ----------
    email_admin = 'admin@example.com'
    if UsuarioDAO.buscar_por_email(email_admin):
        existentes.append(email_admin)
    else:
        try:
            UsuarioDAO.criar(email_admin, SENHA, 'admin', filial_id=FILIAL_ID)
            criados.append(email_admin)
        except Exception as e:
            erros.append((email_admin, str(e)))

    # ---------- Clientes (IDs 1-5 do seed_dev.sql) ----------
    for cli_id in range(1, 6):
        cli = ClienteDAO.buscar_por_id(cli_id, filial_id=FILIAL_ID)
        if not cli:
            erros.append((f'cliente id={cli_id}', 'não encontrado — rodou seed_dev.sql?'))
            continue
        email = cli.get('email')
        if not email:
            continue
        if UsuarioDAO.buscar_por_email(email):
            existentes.append(email)
            continue
        try:
            UsuarioDAO.criar(email, SENHA, 'cliente', cliente_id=cli_id, filial_id=FILIAL_ID)
            criados.append(email)
        except Exception as e:
            erros.append((email, str(e)))

    # ---------- Profissionais (IDs 1-3 do seed_dev.sql) ----------
    for prof_id in range(1, 4):
        prof = ProfissionalDAO.buscar_por_id(prof_id, filial_id=FILIAL_ID)
        if not prof:
            erros.append((f'profissional id={prof_id}', 'não encontrado — rodou seed_dev.sql?'))
            continue
        email = prof.get('email')
        if not email:
            continue
        if UsuarioDAO.buscar_por_email(email):
            existentes.append(email)
            continue
        try:
            UsuarioDAO.criar(email, SENHA, 'profissional', profissional_id=prof_id, filial_id=FILIAL_ID)
            criados.append(email)
        except Exception as e:
            erros.append((email, str(e)))

    # ---------- Resumo ----------
    print(f'\n=== Seed de usuários ===')
    print(f'Filial: {FILIAL_ID}')
    print(f'Criados:    {len(criados)}')
    for e in criados:
        print(f'  ✓ {e}')
    if existentes:
        print(f'\nJá existiam: {len(existentes)}')
        for e in existentes:
            print(f'  ○ {e}')
    if erros:
        print(f'\nErros: {len(erros)}')
        for e, msg in erros:
            print(f'  ✗ {e}: {msg}')
        raise SystemExit(1)

    print(f'\nTodos os usuários criados usam a senha: "{SENHA}"')


if __name__ == '__main__':
    seed()