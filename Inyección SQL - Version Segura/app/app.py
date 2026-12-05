"""Aplicación de registro de clientes: edición endurecida contra SQLi."""
from __future__ import annotations

import logging
import os
import re
import secrets
import time
from datetime import timedelta
from functools import wraps

import mysql.connector
from flask import (
    Flask,
    abort,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from security import verify_password


app = Flask(__name__)
secret_key = os.environ.get("FLASK_SECRET_KEY", "")
if len(secret_key) < 32:
    raise RuntimeError(
        "FLASK_SECRET_KEY debe tener al menos 32 caracteres. "
        "Configura el archivo .env antes de iniciar la aplicación."
    )

app.config.update(
    SECRET_KEY=secret_key,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    # Debe ser true detrás de HTTPS. Para el laboratorio local HTTP se deja false.
    SESSION_COOKIE_SECURE=os.environ.get("SESSION_COOKIE_SECURE", "false").lower()
    in {"1", "true", "yes", "on"},
    PERMANENT_SESSION_LIFETIME=timedelta(minutes=30),
    MAX_CONTENT_LENGTH=16 * 1024,
)

logging.basicConfig(level=os.environ.get("LOG_LEVEL", "INFO").upper())

SEMILLA = [
    ("Ana López", "ana.lopez@example.com", "55 1234 0001", "Cliente desde 2022. Prefiere contacto por correo."),
    ("Luis Pérez", "luis.perez@example.com", "55 1234 0002", "Solicitó cotización de equipo de red."),
    ("Sofía Ramos", "sofia.ramos@example.com", "55 1234 0003", "Pendiente de confirmar dirección de entrega."),
    ("Carlos Mendoza", "carlos.mendoza@example.com", "55 1234 0004", "Pago por transferencia recibido."),
    ("Elena Torres", "elena.torres@example.com", "55 1234 0005", "Requiere factura."),
]

EMAIL_RE = re.compile(r"^[^\s@<>]+@[^\s@<>]+\.[^\s@<>]+$")
ID_RE = re.compile(r"^[1-9][0-9]{0,9}$")


def get_conn():
    """Abre una conexión con la cuenta restringida de la aplicación."""
    required = ("DB_HOST", "DB_USER", "DB_PASS", "DB_NAME")
    missing = [key for key in required if not os.environ.get(key)]
    if missing:
        raise RuntimeError(f"Faltan variables de conexión: {', '.join(missing)}")

    last_error = None
    for _ in range(15):
        try:
            return mysql.connector.connect(
                host=os.environ["DB_HOST"],
                user=os.environ["DB_USER"],
                password=os.environ["DB_PASS"],
                database=os.environ["DB_NAME"],
                connection_timeout=5,
                autocommit=False,
                charset="utf8mb4",
                collation="utf8mb4_unicode_ci",
            )
        except mysql.connector.Error as exc:
            last_error = exc
            time.sleep(2)
    app.logger.error("No fue posible establecer conexión con MySQL: %s", type(last_error).__name__)
    raise RuntimeError("No fue posible conectar con la base de datos") from last_error


def run_query(sql: str, params: tuple = (), *, escritura: bool = False):
    """Ejecuta una sola sentencia SQL con parámetros separados del texto SQL.

    No registra la consulta ni sus parámetros para evitar exponer credenciales,
    datos personales o información fiscal en los logs de la aplicación.
    """
    conn = get_conn()
    cur = None
    try:
        cur = conn.cursor()
        cur.execute(sql, params)
        if escritura:
            conn.commit()
            return cur.rowcount
        return cur.fetchall()
    except mysql.connector.Error as exc:
        conn.rollback()
        app.logger.error(
            "Falló una operación de base de datos (tipo=%s, errno=%s)",
            type(exc).__name__, getattr(exc, "errno", None),
        )
        raise
    finally:
        if cur is not None:
            cur.close()
        conn.close()


def sembrar():
    """Restablece los cinco registros ficticios del laboratorio."""
    conn = get_conn()
    cur = None
    try:
        cur = conn.cursor()
        cur.execute("DELETE FROM registros")
        cur.executemany(
            "INSERT INTO registros (nombre, email, telefono, notas) VALUES (%s, %s, %s, %s)",
            SEMILLA,
        )
        conn.commit()
    except mysql.connector.Error as exc:
        conn.rollback()
        app.logger.error(
            "No fue posible restablecer los registros (tipo=%s, errno=%s)",
            type(exc).__name__, getattr(exc, "errno", None),
        )
        raise
    finally:
        if cur is not None:
            cur.close()
        conn.close()


def preparar():
    """Si la tabla está vacía, carga registros ficticios para la demostración."""
    rows = run_query("SELECT COUNT(*) FROM registros")
    if rows and rows[0][0] == 0:
        sembrar()


def parse_id(raw_value: str) -> int:
    """Valida un identificador positivo antes de consultarlo."""
    value = str(raw_value or "")
    if not ID_RE.fullmatch(value):
        raise ValueError("El identificador debe ser un entero positivo")
    parsed = int(value)
    if parsed > 2_147_483_647:
        raise ValueError("El identificador está fuera del rango permitido")
    return parsed


def validar_registro(form):
    """Valida longitudes y formatos; la parametrización sigue siendo obligatoria."""
    values = {
        "nombre": (form.get("nombre") or "").strip(),
        "email": (form.get("email") or "").strip(),
        "telefono": (form.get("telefono") or "").strip(),
        "notas": (form.get("notas") or "").strip(),
    }
    limits = {"nombre": 100, "email": 100, "telefono": 20, "notas": 255}

    if not values["nombre"]:
        return None, "El nombre es obligatorio."
    for field, limit in limits.items():
        if len(values[field]) > limit:
            return None, f"El campo {field} excede el máximo de {limit} caracteres."
    if values["email"] and not EMAIL_RE.fullmatch(values["email"]):
        return None, "El correo electrónico no tiene un formato válido."
    if any(ord(ch) < 32 and ch not in "\n\r\t" for value in values.values() for ch in value):
        return None, "Los campos contienen caracteres de control no permitidos."
    return values, None


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


def admin_required(view):
    @wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        if session.get("role") != "admin":
            abort(403)
        return view(*args, **kwargs)
    return wrapped


def csrf_token():
    token = session.get("_csrf_token")
    if not token:
        token = secrets.token_urlsafe(32)
        session["_csrf_token"] = token
    return token


app.jinja_env.globals["csrf_token"] = csrf_token


@app.before_request
def proteger_metodos_de_escritura():
    if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
        sent_token = request.form.get("csrf_token", "")
        expected_token = session.get("_csrf_token", "")
        if not sent_token or not expected_token or not secrets.compare_digest(sent_token, expected_token):
            abort(400, description="Solicitud no válida. Recarga el formulario e inténtalo de nuevo.")


@app.after_request
def agregar_cabeceras_de_seguridad(response):
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault(
        "Content-Security-Policy",
        "default-src 'self'; object-src 'none'; base-uri 'self'; "
        "frame-ancestors 'none'; form-action 'self'; style-src 'self' 'unsafe-inline'",
    )
    response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
    if app.config["SESSION_COOKIE_SECURE"]:
        response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
    return response


@app.errorhandler(400)
def bad_request(error):
    return render_template("error.html", code=400, message="La solicitud no es válida."), 400


@app.errorhandler(403)
def forbidden(error):
    return render_template("error.html", code=403, message="No tienes permiso para realizar esta operación."), 403


@app.errorhandler(404)
def not_found(error):
    return render_template("error.html", code=404, message="No se encontró el recurso solicitado."), 404


@app.errorhandler(413)
def request_too_large(error):
    return render_template("error.html", code=413, message="La solicitud supera el tamaño permitido."), 413


@app.errorhandler(500)
def internal_error(error):
    app.logger.error("Error interno no controlado (tipo=%s)", type(error).__name__)
    return render_template("error.html", code=500, message="Ocurrió un error interno. Inténtalo nuevamente."), 500


@app.route("/health")
def health():
    return jsonify(status="ok"), 200


@app.route("/")
def index():
    return redirect(url_for("listar" if session.get("user_id") else "login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        username = (request.form.get("username") or "").strip()
        password = request.form.get("password") or ""
        if not username or len(username) > 50 or not password or len(password) > 256:
            error = "Credenciales incorrectas."
        else:
            try:
                rows = run_query(
                    "SELECT id, username, password_hash, role FROM users WHERE username = %s LIMIT 1",
                    (username,),
                )
                if rows and verify_password(password, rows[0][2]):
                    # Evita reutilizar una sesión previa después de autenticarse.
                    session.clear()
                    session["user_id"] = rows[0][0]
                    session["user"] = rows[0][1]
                    session["role"] = rows[0][3]
                    session.permanent = True
                    return redirect(url_for("listar"))
                error = "Credenciales incorrectas."
            except (mysql.connector.Error, RuntimeError):
                app.logger.error("No fue posible procesar el inicio de sesión por un error interno")
                error = "No fue posible iniciar sesión en este momento. Inténtalo nuevamente."
    return render_template("login.html", error=error)


@app.route("/logout", methods=["POST"])
@login_required
def logout():
    session.clear()
    flash("Sesión cerrada correctamente.")
    return redirect(url_for("login"))


@app.route("/registros")
@login_required
def listar():
    q = (request.args.get("q") or "").strip()
    if len(q) > 100:
        abort(400)
    if q:
        sql = (
            "SELECT id, nombre, email, telefono FROM registros "
            "WHERE nombre LIKE %s OR email LIKE %s"
        )
        pattern = f"%{q}%"
        params = (pattern, pattern)
    else:
        sql = "SELECT id, nombre, email, telefono FROM registros"
        params = ()
    filas, error = [], None
    try:
        filas = run_query(sql, params)
    except (mysql.connector.Error, RuntimeError):
        app.logger.error("No fue posible listar los registros por un error de base de datos")
        error = "No fue posible consultar los registros en este momento."
    return render_template("listar.html", filas=filas, q=q, error=error)


@app.route("/registro")
@login_required
def detalle():
    try:
        rid = parse_id(request.args.get("id", "1"))
    except ValueError:
        abort(400)
    try:
        rows = run_query(
            "SELECT id, nombre, email, telefono, notas FROM registros WHERE id = %s",
            (rid,),
        )
    except (mysql.connector.Error, RuntimeError):
        app.logger.error("No fue posible consultar el detalle por un error de base de datos")
        abort(503)
    return render_template("detalle.html", r=rows[0] if rows else None)


@app.route("/existe")
@login_required
def existe():
    try:
        rid = parse_id(request.args.get("id", "1"))
    except ValueError:
        abort(400)
    try:
        rows = run_query("SELECT 1 FROM registros WHERE id = %s LIMIT 1", (rid,))
    except (mysql.connector.Error, RuntimeError):
        app.logger.error("No fue posible comprobar la existencia por un error de base de datos")
        abort(503)
    return jsonify(existe=bool(rows))


@app.route("/registros/nuevo", methods=["GET", "POST"])
@login_required
def nuevo():
    error = None
    if request.method == "POST":
        values, error = validar_registro(request.form)
        if values:
            try:
                run_query(
                    "INSERT INTO registros (nombre, email, telefono, notas) VALUES (%s, %s, %s, %s)",
                    (values["nombre"], values["email"], values["telefono"], values["notas"]),
                    escritura=True,
                )
                flash("Registro guardado.")
                return redirect(url_for("listar"))
            except (mysql.connector.Error, RuntimeError):
                app.logger.error("No fue posible guardar un registro por un error de base de datos")
                error = "No fue posible guardar el registro. Verifica los datos e inténtalo nuevamente."
    return render_template("nuevo.html", error=error)


@app.route("/registros/editar", methods=["GET", "POST"])
@login_required
def editar():
    error = None
    if request.method == "POST":
        try:
            rid = parse_id(request.form.get("id", ""))
        except ValueError:
            abort(400)
        values, error = validar_registro(request.form)
        if values:
            try:
                changed = run_query(
                    "UPDATE registros SET nombre = %s, email = %s, telefono = %s, notas = %s WHERE id = %s",
                    (values["nombre"], values["email"], values["telefono"], values["notas"], rid),
                    escritura=True,
                )
                if changed == 0:
                    flash("No se realizaron cambios o el registro no existe.")
                else:
                    flash("Registro actualizado.")
                return redirect(url_for("listar"))
            except (mysql.connector.Error, RuntimeError):
                app.logger.error("No fue posible actualizar un registro por un error de base de datos")
                error = "No fue posible actualizar el registro en este momento."
        record = (rid, values["nombre"], values["email"], values["telefono"], values["notas"]) if values else (
            rid,
            (request.form.get("nombre") or "")[:100],
            (request.form.get("email") or "")[:100],
            (request.form.get("telefono") or "")[:20],
            (request.form.get("notas") or "")[:255],
        )
        return render_template("editar.html", r=record, error=error)

    try:
        rid = parse_id(request.args.get("id", "1"))
    except ValueError:
        abort(400)
    try:
        rows = run_query(
            "SELECT id, nombre, email, telefono, notas FROM registros WHERE id = %s",
            (rid,),
        )
    except (mysql.connector.Error, RuntimeError):
        app.logger.error("No fue posible cargar el registro para edición por un error de base de datos")
        abort(503)
    if not rows:
        flash("Registro no encontrado.")
        return redirect(url_for("listar"))
    return render_template("editar.html", r=rows[0], error=None)


@app.route("/registros/eliminar", methods=["POST"])
@login_required
def eliminar():
    try:
        rid = parse_id(request.form.get("id", ""))
        deleted = run_query("DELETE FROM registros WHERE id = %s", (rid,), escritura=True)
        flash("Registro eliminado." if deleted else "El registro no existe.")
    except ValueError:
        abort(400)
    except (mysql.connector.Error, RuntimeError):
        app.logger.error("No fue posible eliminar el registro por un error de base de datos")
        flash("No fue posible eliminar el registro en este momento.")
    return redirect(url_for("listar"))


@app.route("/reset", methods=["POST"])
@admin_required
def reset():
    try:
        sembrar()
        flash("Datos de ejemplo restablecidos.")
    except (mysql.connector.Error, RuntimeError):
        app.logger.error("No fue posible restablecer los registros por un error de base de datos")
        flash("No fue posible restablecer los registros en este momento.")
    return redirect(url_for("listar"))


if __name__ == "__main__":
    preparar()
    # Solo para ejecución manual local. Docker utiliza Gunicorn.
    app.run(host="0.0.0.0", port=5000, debug=False)
