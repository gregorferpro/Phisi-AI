"""
Capa de datos de PhishGuard AI.

Gestiona la base de datos SQLite "phishguard.db", donde se guarda
el historial de todos los mensajes analizados.
"""

import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

CARPETA_PROYECTO = Path(__file__).resolve().parent.parent
RUTA_BASE_DATOS = CARPETA_PROYECTO / "database" / "phishguard.db"


class BaseDatos:
    """Encapsula todas las operaciones sobre la tabla 'analisis'."""

    def __init__(self, ruta_base_datos=RUTA_BASE_DATOS):
        self.ruta_base_datos = Path(ruta_base_datos)
        self.ruta_base_datos.parent.mkdir(parents=True, exist_ok=True)
        self.crear_tabla()

    @contextmanager
    def _conectar(self):
        """Abre una conexión, confirma los cambios y la cierra siempre al terminar."""
        conexion = sqlite3.connect(self.ruta_base_datos)
        try:
            yield conexion
            conexion.commit()
        finally:
            conexion.close()

    def crear_tabla(self):
        """Crea la tabla del historial si todavía no existe."""
        consulta = """
            CREATE TABLE IF NOT EXISTS analisis (
                id           INTEGER PRIMARY KEY AUTOINCREMENT,
                mensaje      TEXT    NOT NULL,
                resultado    TEXT    NOT NULL,
                probabilidad REAL    NOT NULL,
                indicadores  TEXT,
                fecha        TEXT    NOT NULL
            )
        """
        with self._conectar() as conexion:
            conexion.execute(consulta)

    def guardar_analisis(self, mensaje, resultado, probabilidad, indicadores=""):
        """Inserta un nuevo análisis y devuelve su id."""
        fecha_actual = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        consulta = """
            INSERT INTO analisis (mensaje, resultado, probabilidad, indicadores, fecha)
            VALUES (?, ?, ?, ?, ?)
        """
        with self._conectar() as conexion:
            cursor = conexion.execute(
                consulta, (mensaje, resultado, probabilidad, indicadores, fecha_actual)
            )
            return cursor.lastrowid

    def obtener_historial(self, limite=100):
        """Devuelve los últimos análisis, del más reciente al más antiguo."""
        consulta = """
            SELECT id, mensaje, resultado, probabilidad, indicadores, fecha
            FROM analisis
            ORDER BY id DESC
            LIMIT ?
        """
        with self._conectar() as conexion:
            return conexion.execute(consulta, (limite,)).fetchall()

    def obtener_estadisticas(self):
        """Devuelve un diccionario con el total de análisis por resultado."""
        estadisticas = {"Total": 0, "Legítimo": 0, "Spam": 0, "Phishing": 0}
        consulta = "SELECT resultado, COUNT(*) FROM analisis GROUP BY resultado"
        with self._conectar() as conexion:
            for resultado, cantidad in conexion.execute(consulta):
                estadisticas[resultado] = cantidad
                estadisticas["Total"] += cantidad
        return estadisticas

    def borrar_historial(self):
        """Elimina todos los registros del historial."""
        with self._conectar() as conexion:
            conexion.execute("DELETE FROM analisis")


if __name__ == "__main__":
    # Prueba rápida del módulo con una base de datos temporal
    base_prueba = BaseDatos(CARPETA_PROYECTO / "database" / "prueba_temporal.db")
    nuevo_id = base_prueba.guardar_analisis("Mensaje de prueba", "Phishing", 94.5, "enlace")
    print("Registro insertado con id:", nuevo_id)
    print("Historial:", base_prueba.obtener_historial())
    print("Estadísticas:", base_prueba.obtener_estadisticas())
    base_prueba.ruta_base_datos.unlink()
    print("Prueba de base de datos completada correctamente.")
