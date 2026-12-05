#!/bin/bash
set -euo pipefail

: "${MYSQL_ROOT_PASSWORD:?MYSQL_ROOT_PASSWORD es obligatorio}"
: "${APP_DB_USER:?APP_DB_USER es obligatorio}"
: "${APP_DB_PASSWORD:?APP_DB_PASSWORD es obligatorio}"

if [[ ! "$APP_DB_USER" =~ ^[A-Za-z0-9_]{1,32}$ ]]; then
  echo "APP_DB_USER solo puede contener letras, números y guion bajo." >&2
  exit 1
fi

sql_escape() {
  local value="$1"
  value="${value//\\/\\\\}"
  value="${value//\'/\'\'}"
  printf '%s' "$value"
}

safe_user="$(sql_escape "$APP_DB_USER")"
safe_password="$(sql_escape "$APP_DB_PASSWORD")"

mysql --protocol=socket -uroot -p"$MYSQL_ROOT_PASSWORD" <<SQL
CREATE USER IF NOT EXISTS '${safe_user}'@'%' IDENTIFIED BY '${safe_password}';
GRANT SELECT ON registros.users TO '${safe_user}'@'%';
GRANT SELECT, INSERT, UPDATE, DELETE ON registros.registros TO '${safe_user}'@'%';
FLUSH PRIVILEGES;
SQL
