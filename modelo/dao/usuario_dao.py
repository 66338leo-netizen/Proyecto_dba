from modelo.conexion.conexionbd import ConexionBD
from modelo.dao.producto_dao import ErrorConexion


class UsuarioDAO:
    def validar(self, nickname, password):
        """Devuelve {'nickname', 'nombre'} o None si las credenciales no coinciden."""
        bd = ConexionBD()
        if not bd.conectar():
            raise ErrorConexion("No se pudo conectar a la base de datos")
        try:
            filas = bd.ejecutar_consulta(
                "SELECT nickname, nombre FROM mantenimiento.fn_validar_usuario(%s, %s)",
                (nickname, password))
            return filas[0] if filas else None
        finally:
            bd.desconectar()
