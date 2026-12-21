#!/bin/bash
# Roles de la aplicación. `bj_admin` ya existe: es el POSTGRES_USER del contenedor.
set -euo pipefail

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" \
  -v mcp_password="$BJ_MCP_PASSWORD" -v api_password="$BJ_API_PASSWORD" <<'SQL'
CREATE ROLE bj_mcp LOGIN PASSWORD :'mcp_password';
CREATE ROLE bj_api LOGIN PASSWORD :'api_password';
SQL
