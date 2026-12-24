# Sistema de Agendamento (API)

API Flask para gerenciamento de clientes, profissionais, serviços e agendamentos.

## Requisitos

- Python 3.8+
- MySQL/MariaDB
- Dependências em `requirements.txt`

## Instalação

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

Configuração

Variáveis de ambiente necessárias:
bash

export DB_HOST=localhost
export DB_NAME=sistema_agendamento
export DB_USER=root
export DB_PASSWORD=senha
export JWT_SECRET_KEY=sua_chave_secreta_aqui

Produção: defina FLASK_ENV=production — o app exige JWT_SECRET_KEY (não sobe sem ela) e desativa o modo debug.

Variáveis opcionais: DB_PORT (padrão 3306), JWT_ACCESS_TOKEN_EXPIRES_MINUTES (padrão 60), FLASK_DEBUG (padrão false).
Rodando
bash

python app.py

Em produção:
bash

FLASK_ENV=production gunicorn -w 4 -b 0.0.0.0:8000 app:app

Testes
bash

pytest tests/ -v

Endpoints principais

Auth

    POST /auth/login — retorna access_token JWT

    GET /auth/me — dados do usuário logado

    POST /auth/registro/cliente — cria cliente + usuário

    POST /auth/registro/profissional — cria profissional + usuário + jornada (admin)

Recursos (CRUD básico em /clientes, /profissionais, /servicos)

    /clientes/me/appointments — agendamentos do cliente logado

    /profissionais/<id>/bloqueios — bloqueios de um profissional

Agendamentos

    POST /agendamentos — cria agendamento

    GET /agendamentos?profissional_id=&data= — agenda do dia

    GET /agendamentos/horarios-livres?profissional_id=&data= — horários disponíveis

    GET /agendamentos/semana, /agendamentos/mes, /agendamentos/mes-completo — visões

    DELETE /agendamentos/<id> — cancela

Bloqueios (/bloqueios/*)

    POST /bloqueios/bloquear-dia — bloqueia dia inteiro

    POST /bloqueios/bloquear-horario — bloqueia horário específico

    POST /bloqueios/bloquear-periodo — bloqueia período (férias)

    POST /bloqueios/recorrente — bloqueio semanal recorrente

    GET /bloqueios/todos?profissional_id=&data= — lista todos os bloqueios

    DELETE /bloqueios/apagar-dia/<id>, /apagar-horario/<id>, /recorrente/<id> — remove

Admin (/admin/*)

    GET /admin/agendamentos — listagem ampla (opcional filtros)

    PUT /admin/agendamentos/<id>/remarcar — remarca

    GET /admin/status/* — estatísticas do dashboard

    GET /admin/api/clientes — lista de clientes (para selects admin)

Frontend (HTML servido pelo Flask)

    / — landing

    /auth/login, /auth/register

    /client/dashboard, /client/new-appointment

    /professional/dashboard, /professional/settings, /professional/blocks

    /admin/dashboard, /admin/clients, /admin/professionals, /admin/services, /admin/appointments, /admin/blocks

A maioria das rotas de API exige JWT (Authorization: Bearer <token>).
Estrutura
text

app.py                  # entry point + blueprints
dao/                    # acesso a dados (MySQL)
routes/                 # blueprints Flask (API)
services/               # lógica de negócio (cálculo de horários livres)
utils/                  # helpers (data/hora, db_cursor, config, validators, error handlers)
validators/             # validação de entrada reutilizável
templates/              # HTML (Jinja2)
static/js/              # JS (apiFetch + lógica por página)
tests/                  # 171 testes

Notas de produção

    JWT_SECRET_KEY com ≥ 32 bytes (secrets.token_urlsafe(48) é uma boa)

    Servidor WSGI: gunicorn (Procfile incluso)

    HTTPS obrigatório (HSTS só faz sentido com HTTPS)

    Multi-worker: defina RATELIMIT_STORAGE_URI=redis://... (senão cada worker tem contador próprio)

    Timezone: Flask e MySQL devem rodar no fuso do negócio (ex: Europe/Lisbon)