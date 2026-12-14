import psycopg
import os
from psycopg.rows import dict_row
from dotenv import load_dotenv

class ConexionBD:
    def __init__(self):
        self.conexion = None

    def conectar(self):
        try:
             # Recargar los parámetros del archivo .env
            load_dotenv(override=True)
            
            self.conexion = psycopg.connect(
                        host=os.environ["DB_HOST"],
                        port=os.environ.get("DB_PORT", "5432"),
                        dbname=os.environ["DB_NAME"],
                        user=os.environ["DB_USER"],
                        password=os.environ["DB_PASSWORD"],
                        row_factory=dict_row,
                        )
            print("Conexión exitosa a la base de datos.")
            return True
        except Exception as e:
            print(f"Error al conectar a la base de datos: {e}")
            return False

    def desconectar(self):
        if self.conexion:
            self.conexion.close()
            print("Conexión cerrada.")

    def obtener_conexion(self):
        return self.conexion