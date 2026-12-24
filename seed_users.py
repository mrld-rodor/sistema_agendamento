"""
Cria os usuários correspondentes aos dados criados por seed_data.sql.

Pré-requisito: rodar seed_data.sql antes (cria clientes 1-5, profissionais 1-3).

Uso:
    python seed_users.py

Senha de TODOS os usuários: senha123
"""
from dao.user_dao import UsuarioDAO
from dao.client_dao import ClienteDAO
from dao.professional_dao import ProfissionalDAO


SENHA = 'senha123'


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
            UsuarioDAO.criar(email_admin, SENHA, 'admin')
            criados.append(email_admin)
        except Exception as e:
            erros.append((email_admin, str(e)))

    # ---------- Clientes (IDs 1-5 do seed_data.sql) ----------
    for cli_id in range(1, 6):
        cli = ClienteDAO.buscar_por_id(cli_id)
        if not cli:
            erros.append((f'cliente id={cli_id}', 'não encontrado — rodou seed_data.sql?'))
            continue
        email = cli.get('email')
        if not email:
            # Cliente 5 (Eva) tem email NULL no seed — não cria user
            continue
        if UsuarioDAO.buscar_por_email(email):
            existentes.append(email)
            continue
        try:
            UsuarioDAO.criar(email, SENHA, 'cliente', cliente_id=cli_id)
            criados.append(email)
        except Exception as e:
            erros.append((email, str(e)))

    # ---------- Profissionais (IDs 1-3 do seed_data.sql) ----------
    for prof_id in range(1, 4):
        prof = ProfissionalDAO.buscar_por_id(prof_id)
        if not prof:
            erros.append((f'profissional id={prof_id}', 'não encontrado — rodou seed_data.sql?'))
            continue
        email = prof.get('email')
        if not email:
            continue
        if UsuarioDAO.buscar_por_email(email):
            existentes.append(email)
            continue
        try:
            UsuarioDAO.criar(email, SENHA, 'profissional', profissional_id=prof_id)
            criados.append(email)
        except Exception as e:
            erros.append((email, str(e)))

    # ---------- Resumo ----------
    print(f'\n=== Seed de usuários ===')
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
    print(f'\nCredenciais para teste:')
    print(f'  admin@example.com   (admin)')
    print(f'  ana@example.com     (cliente)')
    print(f'  bruno@example.com   (cliente)')
    print(f'  carla@example.com   (cliente)')
    print(f'  diego@example.com   (cliente)')
    print(f'  joao@example.com    (profissional)')
    print(f'  maria@example.com   (profissional)')
    print(f'  pedro@example.com   (profissional)')


if __name__ == '__main__':
    seed()