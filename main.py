"""
PhishGuard AI - Punto de entrada de la aplicación.

Ejecutar desde la carpeta del proyecto:
    python main.py
"""

import sys

from PyQt6.QtWidgets import QApplication, QMessageBox

from interfaz.ventana_principal import VentanaPrincipal
from servicios.analizador import Analizador


def main():
    aplicacion = QApplication(sys.argv)
    aplicacion.setApplicationName("PhishGuard AI")
    aplicacion.setStyle("Fusion")

    try:
        # Carga el modelo entrenado (o lo entrena si no existe) y abre la base de datos
        analizador = Analizador()
    except Exception as error:
        QMessageBox.critical(None, "Error al iniciar PhishGuard AI", str(error))
        return 1

    ventana = VentanaPrincipal(analizador)
    ventana.show()
    return aplicacion.exec()


if __name__ == "__main__":
    sys.exit(main())
