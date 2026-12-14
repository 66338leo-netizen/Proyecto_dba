import hmac
import os
import secrets
from decimal import Decimal, InvalidOperation
from functools import wraps

import psycopg
from dotenv import load_dotenv
from flask import (Flask, flash, redirect, render_template, request,
                   session, url_for)

from modelo.conexion.conexionbd import ConexionBD
from modelo.dao.producto_dao import ErrorConexion, ProductoDAO
from modelo.dao.usuario_dao import UsuarioDAO

load_dotenv()

app = Flask(__name__)
app.secret_key = os.environ["SECRET_KEY"]      # viene del .env, no del código
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,      # el JavaScript del navegador no lee la cookie
    SESSION_COOKIE_SAMESITE="Lax",     # no se envía en peticiones POST de otros sitios
)

producto_dao = ProductoDAO()
usuario_dao = UsuarioDAO()


# ---------------------------------------------------------------- utilidades
def login_required(vista):
    @wraps(vista)
    def envoltura(*args, **kwargs):
        if "nickname" not in session:
            flash("Inicia sesión para continuar.", "warning")
            return redirect(url_for("login"))
        return vista(*args, **kwargs)
    return envoltura


# --------------------------------------------------------------- seguridad
def csrf_token():
    """Token por sesión que viaja en un campo oculto de cada formulario POST."""
    if "csrf" not in session:
        session["csrf"] = secrets.token_hex(16)
    return session["csrf"]


app.jinja_env.globals["csrf_token"] = csrf_token


@app.before_request
def verificar_csrf():
    if request.method == "POST":
        enviado = request.form.get("csrf_token", "").encode()
        esperado = session.get("csrf", "").encode()
        if not esperado or not hmac.compare_digest(enviado, esperado):
            flash("La solicitud no es válida o la sesión expiró. Intenta de nuevo.", "danger")
            destino = "productos" if "nickname" in session else "login"
            return redirect(url_for(destino))


@app.after_request
def cabeceras(resp):
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["X-Frame-Options"] = "DENY"
    return resp


# ------------------------------------------------------- errores de la base
@app.errorhandler(ErrorConexion)
def sin_conexion(_e):
    return render_template("errorbd.html", titulo="Error",
                           mensaje="No se pudo conectar a la base de datos"), 503


@app.errorhandler(psycopg.Error)
def error_inesperado_bd(e):
    """Cualquier error de PostgreSQL no capturado en la ruta (p. ej. una función
    que no existe todavía). No se muestran detalles técnicos al usuario."""
    app.logger.exception("Error de base de datos")
    return render_template("errorbd.html", titulo="Error",
                           mensaje="Ocurrió un error al consultar la base de datos."), 500


def validar_producto(form, clave_fija=None):
    """Valida en el servidor (no se confía solo en el formulario).
    Devuelve (datos, errores)."""
    errores = []
    clave = (clave_fija or form.get("clave", "")).strip()
    descripcion = form.get("descripcion", "").strip()
    unidad = form.get("unidad", "").strip()

    if not clave:
        errores.append("La clave es obligatoria.")
    elif len(clave) > 6:
        errores.append("La clave admite máximo 6 caracteres.")
    if not descripcion:
        errores.append("La descripción es obligatoria.")
    elif len(descripcion) > 80:
        errores.append("La descripción admite máximo 80 caracteres.")
    if not unidad:
        errores.append("La unidad es obligatoria.")
    elif len(unidad) > 10:
        errores.append("La unidad admite máximo 10 caracteres.")

    precio = None
    try:
        precio = Decimal(form.get("precio", "").strip())
        if not precio.is_finite() or precio < 0 or precio > Decimal("9999999.99"):
            raise InvalidOperation
        precio = precio.quantize(Decimal("0.01"))
    except InvalidOperation:
        errores.append("El precio debe ser un número entre 0 y 9,999,999.99.")

    existencia = None
    try:
        existencia = int(form.get("existencia", "").strip())
        if existencia < 0 or existencia > 2_000_000_000:
            raise ValueError
    except ValueError:
        errores.append("La existencia debe ser un entero no negativo.")

    datos = dict(clave=clave, descripcion=descripcion, unidad=unidad,
                 precio=precio, existencia=existencia)
    return datos, errores


def aviso(msg):
    """Los procedimientos avisan con NOTICE; 'No se ...' significa que no hizo nada."""
    msg = msg or "Operación realizada."
    flash(msg, "danger" if msg.startswith("No se") else "success")


def error_bd(e):
    """Traduce una excepción de la base a un mensaje claro."""
    if isinstance(e, psycopg.errors.UniqueViolation):
        return "Ya existe un producto con esa clave."
    if isinstance(e, psycopg.errors.CheckViolation):
        return "Los datos no cumplen las reglas de la base (valores negativos)."
    app.logger.exception("Error de base de datos")
    return "Ocurrió un error en la base de datos. Intenta de nuevo."


# ---------------------------------------------------------- páginas públicas
@app.route("/")
def index():
    return render_template("index.html", titulo="Dia de Muertos",
                           mensaje="¡Bienvenido a nuestra tienda!")


@app.route("/catalogo")
def catalogo():
    return render_template("catalogo.html", titulo="Catálogo", mensaje="")


@app.route("/servicios")
def servicios():
    return render_template("servicios.html", titulo="Servicios", mensaje="")


@app.route("/contacto")
def contacto():
    return render_template("contacto.html", titulo="Contacto", mensaje="")


@app.route("/conectar_bd", methods=["POST"])
def conectar_bd():
    bd = ConexionBD()
    try:
        if bd.conectar():
            flash("Conexión con la base de datos establecida.", "success")
            return redirect(url_for("index"))
        return render_template("errorbd.html", titulo="Error",
                               mensaje="No se pudo conectar a la base de datos")
    finally:
        bd.desconectar()


# ------------------------------------------------------------ login / logout
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        nickname = request.form.get("nickname", "").strip()
        password = request.form.get("password", "")
        # Con datos vacíos ni siquiera se consulta la base
        usuario = usuario_dao.validar(nickname, password) if nickname and password else None
        if usuario:
            session.clear()
            session["nickname"] = usuario["nickname"]
            session["nombre"] = usuario["nombre"]
            flash(f"Bienvenido, {usuario['nombre']}.", "success")
            return redirect(url_for("productos"))
        flash("Usuario o contraseña incorrectos.", "danger")
    return render_template("login.html", titulo="Iniciar sesión")


@app.route("/logout")
def logout():
    session.clear()
    flash("Sesión cerrada.", "info")
    return redirect(url_for("login"))


# ----------------------------------------------------------- CRUD productos
@app.route("/productos")
@login_required
def productos():
    q = request.args.get("q", "").strip()
    if q:
        p = producto_dao.buscar(q[:6])
        lista = [p] if p else []
    else:
        lista = producto_dao.consultar()
    return render_template("productos.html", titulo="Productos",
                           productos=lista, q=q)


@app.route("/productos/nuevo", methods=["GET", "POST"])
@login_required
def producto_nuevo():
    if request.method == "POST":
        datos, errores = validar_producto(request.form)
        if not errores:
            try:
                aviso(producto_dao.insertar(**datos))
                return redirect(url_for("productos"))
            except psycopg.Error as e:
                errores.append(error_bd(e))
        for e in errores:
            flash(e, "danger")
        return render_template("producto_form.html", titulo="Nuevo producto",
                               producto=request.form, editando=False)
    return render_template("producto_form.html", titulo="Nuevo producto",
                           producto={}, editando=False)


@app.route("/productos/editar/<clave>", methods=["GET", "POST"])
@login_required
def producto_editar(clave):
    actual = producto_dao.buscar(clave[:6])
    if not actual:
        flash("El producto no existe.", "danger")
        return redirect(url_for("productos"))

    if request.method == "POST":
        datos, errores = validar_producto(request.form, clave_fija=actual["clave"])
        if not errores:
            try:
                aviso(producto_dao.modificar(**datos))
                return redirect(url_for("productos"))
            except psycopg.Error as e:
                errores.append(error_bd(e))
        for e in errores:
            flash(e, "danger")
        form = request.form.to_dict()
        form["clave"] = actual["clave"]
        return render_template("producto_form.html", titulo="Editar producto",
                               producto=form, editando=True)

    return render_template("producto_form.html", titulo="Editar producto",
                           producto=actual, editando=True)


@app.route("/productos/eliminar/<clave>", methods=["POST"])
@login_required
def producto_eliminar(clave):
    try:
        aviso(producto_dao.eliminar(clave[:6]))
    except psycopg.Error as e:
        flash(error_bd(e), "danger")
    return redirect(url_for("productos"))


if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1", port=5050, host="127.0.0.1")
