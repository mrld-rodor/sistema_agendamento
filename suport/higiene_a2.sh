#!/bin/bash
# A2 — trocar prints por logging nos 5 arquivos
set -e

ARQUIVOS=(
  "database/connection.py"
  "dao/blocked_dao.py"
  "routes/clients_routes.py"
  "routes/blocked_routes.py"
  "routes/scheduling_routes.py"
)

for f in "${ARQUIVOS[@]}"; do
  echo "Processando: $f"

  # 1. Trocar print(f"Erro → logger.error(f"Erro
  sed -i 's/print(f"Erro/logger.error(f"Erro/g' "$f"

  # 2. Adicionar imports no topo (só se ainda não existir)
  if ! grep -q "^import logging" "$f"; then
    sed -i '1i import logging\nlogger = logging.getLogger(__name__)' "$f"
  fi
done

echo "Concluído."   