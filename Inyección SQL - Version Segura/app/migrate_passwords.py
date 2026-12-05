"""Migración única del esquema vulnerable al esquema endurecido.

Conecta con una cuenta administrativa únicamente durante la migración. No se
utiliza la cuenta root desde la aplicación web.
"""
from __future__ import annotations

import os
import re
import sys

import mysql.connector

from security import hash_password


def quote_sql_string(value: str) -> str:
    return "'" + value.replace("\\", "\\\\").replace("'", "''") + "'"


def main() -> int:
    host = os.environ.get("MIGRATION_DB_HOST", "db")
    user = os.environ.get("MIGRATION_DB_USER", "")
    password = os.environ.get("MIGRATION_DB_PASS", "")
    database = os.environ.get("DB_NAME", "registros")
    app_user = os.environ.get("APP_DB_USER", "")
    app_password = os.environ.get("APP_DB_PASSWORD", "")

    if not all((user, password, app_user, app_password)):
        print("Faltan variables de migración o de la cuenta de aplicación.", file=sys.stderr)
        return 2
    if not re.fullmatch(r"[A-Za-z0-9_]{1,32}", app_user):
        print("APP_DB_USER solo puede contener letras, números y guion bajo.", file=sys.stderr)
        return 2
    if not re.fullmatch(r"[A-Za-z0-9_]{1,64}", database):
        print("DB_NAME debe contener solo letras, números y guion bajo.", file=sys.stderr)
        return 2

    conn = mysql.connector.connect(
        host=host,
        user=user,
        password=password,
        database=database,
        connection_timeout=10,
        autocommit=False,
    )
    cur = conn.cursor()
    try:
        cur.execute("SHOW COLUMNS FROM users")
        columns = {row[0] for row in cur.fetchall()}
        if "password_hash" not in columns:
            if "password" not in columns:
                raise RuntimeError("No se encontró la columna password ni password_hash")
            cur.execute("ALTER TABLE users ADD COLUMN password_hash VARCHAR(255) NULL AFTER password")
            columns.add("password_hash")

        if "password" in columns:
            cur.execute("SELECT id, password, password_hash FROM users")
            rows = cur.fetchall()
            for user_id, legacy_password, current_hash in rows:
                if current_hash:
                    continue
                if legacy_password is None:
                    raise RuntimeError(f"El usuario con id {user_id} no tiene contraseña para migrar")
                cur.execute(
                    "UPDATE users SET password_hash = %s WHERE id = %s",
                    (hash_password(str(legacy_password)), user_id),
                )
            cur.execute("ALTER TABLE users MODIFY password_hash VARCHAR(255) NOT NULL")
            cur.execute("ALTER TABLE users DROP COLUMN password")
            print(f"Se migraron las contraseñas heredadas de {len(rows)} cuenta(s).")
        else:
            cur.execute("ALTER TABLE users MODIFY password_hash VARCHAR(255) NOT NULL")
            print("La tabla users ya utiliza password_hash; no fue necesario migrar contraseñas.")

        cur.execute("SHOW INDEX FROM users WHERE Key_name = 'uq_users_username'")
        if not cur.fetchall():
            cur.execute("ALTER TABLE users ADD UNIQUE KEY uq_users_username (username)")

        safe_user = quote_sql_string(app_user)
        safe_password = quote_sql_string(app_password)
        cur.execute(f"CREATE USER IF NOT EXISTS {safe_user}@'%' IDENTIFIED BY {safe_password}")
        cur.execute(f"ALTER USER {safe_user}@'%' IDENTIFIED BY {safe_password}")
        safe_database = f"`{database}`"
        cur.execute(f"GRANT SELECT ON {safe_database}.users TO {safe_user}@'%'")
        cur.execute(
            f"GRANT SELECT, INSERT, UPDATE, DELETE ON {safe_database}.registros TO {safe_user}@'%'")
        conn.commit()
        print("Cuenta de aplicación creada/actualizada con privilegios mínimos.")
        print("Migración completada. Las contraseñas en texto plano fueron eliminadas de la tabla.")
        return 0
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


if __name__ == "__main__":
    raise SystemExit(main())
