# Aplicación "Registro de clientes" para el laboratorio de SQL injection.
# Solo para uso local y educativo. Tiene fallas de seguridad a propósito.
import os
import time
from functools import wraps

import mysql.connector
from flask import (Flask, flash, jsonify, redirect, render_template,
                   request, session, url_for)

app = Flask(__name__)
app.secret_key = "clave-del-laboratorio"

SEMILLA = [
    ("Ana López", "ana.lopez@example.com", "55 1234 0001",
     "Cliente desde 2022. Prefiere contacto por correo."),
    ("Luis Pérez", "luis.perez@example.com", "55 1234 0002",
     "Solicitó cotización de equipo de red."),
    ("Sofía Ramos", "sofia.ramos@example.com", "55 1234 0003",
     "Pendiente de confirmar dirección de entrega."),
    ("Carlos Mendoza", "carlos.mendoza@example.com", "55 1234 0004",
     "Pago por transferencia recibido."),
    ("Elena Torres", "elena.torres@example.com", "55 1234 0005",
     "Requiere factura."),
]


def get_conn():
    for _ in range(30):
        try:
            return mysql.connector.connect(
                host=os.environ["DB_HOST"],
                user=os.environ["DB_USER"],
                password=os.environ["DB_PASS"],
                database=os.environ["DB_NAME"],
            )
        except mysql.connector.Error:
            time.sleep(2)
    raise RuntimeError("No se pudo conectar a la base de datos")


def run_query(sql, escritura=False):
    # Se imprime la consulta final para poder documentarla desde los logs
    print(f"[SQL] {sql}", flush=True)
    conn = get_conn()
    try:
        cur = conn.cursor()
        cur.execute(sql)
        if escritura:
            conn.commit()
            return cur.rowcount
        return cur.fetchall()
    finally:
        conn.close()


def sembrar():
    conn = get_conn()
    try:
        cur = conn.cursor()
        cur.execute("DELETE FROM registros")
        cur.execute("ALTER TABLE registros AUTO_INCREMENT = 1")
        cur.executemany(
            "INSERT INTO registros (nombre, email, telefono, notas) "
            "VALUES (%s, %s, %s, %s)", SEMILLA)
        conn.commit()
    finally:
        conn.close()


def preparar():
    conn = get_conn()
    try:
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*) FROM registros")
        vacio = cur.fetchone()[0] == 0
    finally:
        conn.close()
    if vacio:
        sembrar()


def login_required(f):
    @wraps(f)
    def envoltura(*args, **kwargs):
        if not session.get("user"):
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return envoltura


@app.route("/")
def index():
    return redirect(url_for("listar" if session.get("user") else "login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        u = request.form.get("username", "")
        p = request.form.get("password", "")
        sql = ("SELECT id, username, role FROM users WHERE username = '"
               + u + "' AND password = '" + p + "'")
        try:
            rows = run_query(sql)
            if rows:
                session["user"] = rows[0][1]
                session["role"] = rows[0][2]
                return redirect(url_for("listar"))
            error = "Credenciales incorrectas."
        except mysql.connector.Error as e:
            error = f"Error de base de datos: {e}"
    return render_template("login.html", error=error)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/registros")
@login_required
def listar():
    q = request.args.get("q", "")
    sql = "SELECT id, nombre, email, telefono FROM registros"
    if q:
        sql += (" WHERE nombre LIKE '%" + q + "%' OR email LIKE '%" + q + "%'")
    filas, error = [], None
    try:
        filas = run_query(sql)
    except mysql.connector.Error as e:
        error = f"Error de base de datos: {e}"
    return render_template("listar.html", filas=filas, q=q, error=error)


@app.route("/registro")
@login_required
def detalle():
    rid = request.args.get("id", "1")
    sql = ("SELECT id, nombre, email, telefono, notas FROM registros "
           "WHERE id = " + rid)
    try:
        rows = run_query(sql)
    except mysql.connector.Error:
        rows = []
    return render_template("detalle.html", r=rows[0] if rows else None)


@app.route("/existe")
@login_required
def existe():
    rid = request.args.get("id", "1")
    try:
        rows = run_query("SELECT 1 FROM registros WHERE id = " + rid)
    except mysql.connector.Error:
        rows = []
    return jsonify(existe=bool(rows))


@app.route("/registros/nuevo", methods=["GET", "POST"])
@login_required
def nuevo():
    error = None
    if request.method == "POST":
        nombre = request.form.get("nombre", "")
        email = request.form.get("email", "")
        telefono = request.form.get("telefono", "")
        notas = request.form.get("notas", "")
        sql = ("INSERT INTO registros (nombre, email, telefono, notas) VALUES ('"
               + nombre + "', '" + email + "', '" + telefono + "', '"
               + notas + "')")
        try:
            run_query(sql, escritura=True)
            flash("Registro guardado.")
            return redirect(url_for("listar"))
        except mysql.connector.Error as e:
            error = f"Error de base de datos: {e}"
    return render_template("nuevo.html", error=error)


@app.route("/registros/editar", methods=["GET", "POST"])
@login_required
def editar():
    error = None
    if request.method == "POST":
        rid = request.form.get("id", "")
        nombre = request.form.get("nombre", "")
        email = request.form.get("email", "")
        telefono = request.form.get("telefono", "")
        notas = request.form.get("notas", "")
        sql = ("UPDATE registros SET nombre = '" + nombre + "', email = '"
               + email + "', telefono = '" + telefono + "', notas = '"
               + notas + "' WHERE id = " + rid)
        try:
            run_query(sql, escritura=True)
            flash("Registro actualizado.")
            return redirect(url_for("listar"))
        except mysql.connector.Error as e:
            error = f"Error de base de datos: {e}"
        return render_template("editar.html", r=(rid, nombre, email, telefono, notas),
                               error=error)
    rid = request.args.get("id", "1")
    try:
        rows = run_query("SELECT id, nombre, email, telefono, notas "
                         "FROM registros WHERE id = " + rid)
    except mysql.connector.Error:
        rows = []
    if not rows:
        flash("Registro no encontrado.")
        return redirect(url_for("listar"))
    return render_template("editar.html", r=rows[0], error=None)


@app.route("/registros/eliminar", methods=["POST"])
@login_required
def eliminar():
    rid = request.form.get("id", "")
    try:
        n = run_query("DELETE FROM registros WHERE id = " + rid, escritura=True)
        flash(f"Registros eliminados: {n}.")
    except mysql.connector.Error as e:
        flash(f"Error de base de datos: {e}")
    return redirect(url_for("listar"))


@app.route("/reset", methods=["POST"])
@login_required
def reset():
    sembrar()
    flash("Datos de ejemplo restablecidos.")
    return redirect(url_for("listar"))


if __name__ == "__main__":
    preparar()
    app.run(host="0.0.0.0", port=5000)
