import os

import psycopg
from dotenv import load_dotenv
from psycopg.rows import dict_row


class ConexionBD:
    """Único punto de acceso a PostgreSQL. Los DAO usan esta clase."""

    def __init__(self):
        self.conexion = None
        self.avisos = []          # mensajes RAISE NOTICE del último procedimiento

    def conectar(self):
        try:
            # Recargar los parámetros del archivo .env
            load_dotenv(override=True)

            self.conexion = psycopg.connect(
                host=os.environ["DB_HOST"],
                port=os.environ.get("DB_PORT") or "5432",
                dbname=os.environ["DB_NAME"],
                user=os.environ["DB_USER"],
                password=os.environ["DB_PASSWORD"],
                row_factory=dict_row,
            )
            # Captura los RAISE NOTICE que envía PostgreSQL
            self.conexion.add_notice_handler(self._guardar_aviso)
            print("Conexión exitosa a la base de datos.")
            return True
        except Exception as e:
            print(f"Error al conectar a la base de datos: {e}")
            return False

    def _guardar_aviso(self, diag):
        self.avisos.append(diag.message_primary)

    def desconectar(self):
        if self.conexion:
            self.conexion.close()
            self.conexion = None
            print("Conexión cerrada.")

    def obtener_conexion(self):
        return self.conexion

    # ---- ejecución ------------------------------------------------------
    def ejecutar_consulta(self, sql, params=None):
        """SELECT sobre una función almacenada. Devuelve lista de diccionarios."""
        with self.conexion.cursor() as cur:
            cur.execute(sql, params)
            filas = cur.fetchall()
        self.conexion.rollback()  # solo lectura: cierra la transacción abierta
        return filas

    def ejecutar_procedimiento(self, sql, params=None):
        """CALL de un procedimiento que modifica datos.
        Confirma si todo sale bien, deshace si hay error y devuelve el
        mensaje NOTICE del procedimiento."""
        self.avisos.clear()
        try:
            with self.conexion.cursor() as cur:
                cur.execute(sql, params)
            self.conexion.commit()
        except Exception:
            self.conexion.rollback()
            raise
        return " ".join(self.avisos)
