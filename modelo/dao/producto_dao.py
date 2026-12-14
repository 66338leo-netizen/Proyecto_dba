from decimal import Decimal

from modelo.conexion.conexionbd import ConexionBD


class ErrorConexion(Exception):
    """No se pudo abrir la conexión con la base de datos."""


# precio es money: se envía como número y se convierte explícitamente (::money);
# al leer se convierte a numeric para no depender del formato regional.
_COLS = "clave, descripcion, unidad, precio::numeric AS precio, existencia"


def _decimal(precio):
    """float -> double precision, que PostgreSQL no convierte a money.
    Se pasa siempre como Decimal (numeric)."""
    return Decimal(str(precio))


def _limpiar(fila):
    """char(n) rellena con espacios: se quitan al leer."""
    if fila is None:
        return None
    fila["clave"] = fila["clave"].strip()
    fila["unidad"] = fila["unidad"].strip()
    return fila


class ProductoDAO:
    def _abrir(self):
        bd = ConexionBD()
        if not bd.conectar():
            raise ErrorConexion("No se pudo conectar a la base de datos")
        return bd

    def consultar(self):
        bd = self._abrir()
        try:
            filas = bd.ejecutar_consulta(
                f"SELECT {_COLS} FROM inventarios.fn_consultar_productos()")
            return [_limpiar(f) for f in filas]
        finally:
            bd.desconectar()

    def buscar(self, clave):
        bd = self._abrir()
        try:
            filas = bd.ejecutar_consulta(
                f"SELECT {_COLS} FROM inventarios.fn_buscar_producto(%s)", (clave,))
            return _limpiar(filas[0]) if filas else None
        finally:
            bd.desconectar()

    def _llamar(self, sql, params):
        bd = self._abrir()
        try:
            return bd.ejecutar_procedimiento(sql, params)
        finally:
            bd.desconectar()

    def insertar(self, clave, descripcion, unidad, precio, existencia):
        return self._llamar(
            "CALL inventarios.sp_insertar_producto(%s, %s, %s, %s::money, %s::integer)",
            (clave, descripcion, unidad, _decimal(precio), existencia))

    def modificar(self, clave, descripcion, unidad, precio, existencia):
        return self._llamar(
            "CALL inventarios.sp_modificar_producto(%s, %s, %s, %s::money, %s::integer)",
            (clave, descripcion, unidad, _decimal(precio), existencia))

    def eliminar(self, clave):
        return self._llamar("CALL inventarios.sp_eliminar_producto(%s)", (clave,))
