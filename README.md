# Sistema de Agendamento (API)

API Flask para gerenciamento de clientes, profissionais, serviços e agendamentos.

## Requisitos

- Python 3.8+
- MariaDB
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
export DB_NAME=agendamentos_teste
export DB_USER=app
export DB_PASSWORD=senha
export JWT_SECRET_KEY=sua_chave_secreta_aqui

Produção: defina FLASK_ENV=production — o app exige JWT_SECRET_KEY (não sobe sem ela) e desativa o modo debug.
