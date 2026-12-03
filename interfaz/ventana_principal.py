"""
Capa de presentación de PhishGuard AI (PyQt6).

La ventana tiene tres pestañas:
    1. Analizar     -> pegar un mensaje, analizarlo y ver el resultado.
    2. Historial    -> consultar los análisis guardados en SQLite.
    3. Estadísticas -> totales por clase y métricas del modelo.

La interfaz NO conoce al modelo ni a la base de datos directamente:
todo lo solicita a la capa de servicios (Analizador).
"""

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QFont, QKeySequence, QShortcut
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QListWidget,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

COLORES_CLASE = {"Legítimo": "#16a34a", "Spam": "#d97706", "Phishing": "#dc2626"}
COLOR_NEUTRO = "#64748b"

ESTILOS = """
QMainWindow { background-color: #f1f5f9; }
QWidget { font-family: "Segoe UI"; font-size: 10pt; color: #1e293b; }
QLabel { background: transparent; }

#encabezado {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #0f172a, stop:1 #1e40af);
}
#titulo { color: white; font-size: 24pt; font-weight: 700; }
#subtitulo { color: #cbd5e1; font-size: 11pt; }

QTabWidget::pane { border: none; }
QTabBar::tab {
    background: #e2e8f0; color: #475569; font-weight: 600;
    padding: 10px 26px; margin-right: 4px;
    border-top-left-radius: 8px; border-top-right-radius: 8px;
}
QTabBar::tab:selected { background: #2563eb; color: white; }

#tarjeta { background: white; border: 1px solid #e2e8f0; border-radius: 12px; }
#tituloSeccion { font-size: 13pt; font-weight: 700; color: #0f172a; }
#subtituloSeccion { font-weight: 600; color: #475569; margin-top: 6px; }
#textoSecundario { color: #64748b; }

QTextEdit, QPlainTextEdit, QListWidget, QTableWidget {
    background: #f8fafc; border: 1px solid #cbd5e1; border-radius: 8px; padding: 6px;
}
QTableWidget { alternate-background-color: #eef2f7; selection-background-color: #bfdbfe; selection-color: #0f172a; }
QTextEdit:focus { border: 2px solid #2563eb; }
QHeaderView::section { background: #e2e8f0; padding: 6px; border: none; font-weight: 600; }

#botonPrincipal {
    background: #2563eb; color: white; font-weight: 700; font-size: 11pt;
    padding: 12px 30px; border: none; border-radius: 8px;
}
#botonPrincipal:hover { background: #1d4ed8; }
#botonSecundario {
    background: white; color: #334155; font-weight: 600;
    padding: 12px 24px; border: 1px solid #cbd5e1; border-radius: 8px;
}
#botonSecundario:hover { background: #f1f5f9; }
#botonPeligro {
    background: white; color: #dc2626; font-weight: 600;
    padding: 10px 20px; border: 1px solid #fca5a5; border-radius: 8px;
}
#botonPeligro:hover { background: #fef2f2; }

QStatusBar { background: white; color: #475569; }
"""


def estilo_barra(color):
    """Estilo de una barra de progreso con el color de su clase."""
    return f"""
        QProgressBar {{
            background: #e2e8f0; border: none; border-radius: 6px;
            min-height: 20px; text-align: center; font-weight: 600; color: #0f172a;
        }}
        QProgressBar::chunk {{ background-color: {color}; border-radius: 6px; }}
    """


class VentanaPrincipal(QMainWindow):
    """Ventana principal de PhishGuard AI."""

    def __init__(self, analizador):
        super().__init__()
        self.analizador = analizador
        self.registros_historial = []

        self.setWindowTitle("PhishGuard AI - Detector Inteligente de Phishing")
        self.resize(1150, 760)
        self.setMinimumSize(950, 650)
        self.setStyleSheet(ESTILOS)

        contenedor = QWidget()
        layout = QVBoxLayout(contenedor)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self._crear_encabezado())

        self.pestanas = QTabWidget()
        self.pestanas.addTab(self._crear_pestana_analisis(), "Analizar")
        self.pestanas.addTab(self._crear_pestana_historial(), "Historial")
        self.pestanas.addTab(self._crear_pestana_estadisticas(), "Estadísticas")
        self.pestanas.currentChanged.connect(self._al_cambiar_pestana)

        envoltura = QWidget()
        layout_envoltura = QVBoxLayout(envoltura)
        layout_envoltura.setContentsMargins(16, 12, 16, 12)
        layout_envoltura.addWidget(self.pestanas)
        layout.addWidget(envoltura)

        self.setCentralWidget(contenedor)
        self.statusBar().addPermanentWidget(
            QLabel(f"Modelo cargado: {self.analizador.nombre_modelo}   ")
        )

        # Atajo de teclado: Ctrl + Enter para analizar
        QShortcut(QKeySequence("Ctrl+Return"), self, activated=self.analizar_mensaje)

        self._mostrar_resultado_vacio()

    # ------------------------------------------------------------------
    # Construcción de la interfaz
    # ------------------------------------------------------------------
    def _crear_encabezado(self):
        encabezado = QFrame(objectName="encabezado")
        layout = QVBoxLayout(encabezado)
        layout.setContentsMargins(28, 18, 28, 18)
        layout.addWidget(QLabel("PhishGuard AI", objectName="titulo"))
        layout.addWidget(QLabel("Detector Inteligente de Phishing", objectName="subtitulo"))
        return encabezado

    def _crear_pestana_analisis(self):
        pestana = QWidget()
        layout = QHBoxLayout(pestana)
        layout.setContentsMargins(0, 14, 0, 0)
        layout.setSpacing(16)

        # --- Columna izquierda: entrada del mensaje ---
        panel_entrada = QFrame(objectName="tarjeta")
        columna_entrada = QVBoxLayout(panel_entrada)
        columna_entrada.setContentsMargins(18, 18, 18, 18)
        columna_entrada.addWidget(QLabel("Mensaje a analizar", objectName="tituloSeccion"))
        columna_entrada.addWidget(QLabel(
            "Pegue un correo, SMS o mensaje sospechoso y presione ANALIZAR (Ctrl + Enter).",
            objectName="textoSecundario", wordWrap=True,
        ))

        self.campo_mensaje = QTextEdit()
        self.campo_mensaje.setAcceptRichText(False)
        self.campo_mensaje.setPlaceholderText(
            "Ejemplo: URGENTE: su cuenta será suspendida. Ingrese al siguiente enlace "
            "para verificar sus datos..."
        )
        self.campo_mensaje.textChanged.connect(self._actualizar_contador)
        columna_entrada.addWidget(self.campo_mensaje)

        self.etiqueta_contador = QLabel("0 caracteres", objectName="textoSecundario")
        columna_entrada.addWidget(self.etiqueta_contador)

        fila_botones = QHBoxLayout()
        boton_limpiar = QPushButton("Limpiar", objectName="botonSecundario")
        boton_limpiar.clicked.connect(self.limpiar)
        boton_analizar = QPushButton("ANALIZAR", objectName="botonPrincipal")
        boton_analizar.clicked.connect(self.analizar_mensaje)
        for boton in (boton_limpiar, boton_analizar):
            boton.setCursor(Qt.CursorShape.PointingHandCursor)
        fila_botones.addWidget(boton_limpiar)
        fila_botones.addStretch()
        fila_botones.addWidget(boton_analizar)
        columna_entrada.addLayout(fila_botones)

        # --- Columna derecha: resultado ---
        panel_resultado = QFrame(objectName="tarjeta")
        columna_resultado = QVBoxLayout(panel_resultado)
        columna_resultado.setContentsMargins(18, 18, 18, 18)
        columna_resultado.addWidget(QLabel("Resultado del análisis", objectName="tituloSeccion"))

        centrado = Qt.AlignmentFlag.AlignCenter
        self.etiqueta_resultado = QLabel(alignment=centrado)
        self.etiqueta_probabilidad = QLabel(alignment=centrado)
        self.etiqueta_riesgo = QLabel(alignment=centrado, objectName="textoSecundario")
        columna_resultado.addWidget(self.etiqueta_resultado)
        columna_resultado.addWidget(self.etiqueta_probabilidad)
        columna_resultado.addWidget(self.etiqueta_riesgo)

        columna_resultado.addWidget(QLabel("Probabilidad por clase", objectName="subtituloSeccion"))
        self.barras_probabilidad = {}
        for nombre_clase, color in COLORES_CLASE.items():
            fila = QHBoxLayout()
            etiqueta = QLabel(nombre_clase)
            etiqueta.setFixedWidth(70)
            barra = QProgressBar()
            barra.setRange(0, 100)
            barra.setStyleSheet(estilo_barra(color))
            fila.addWidget(etiqueta)
            fila.addWidget(barra)
            columna_resultado.addLayout(fila)
            self.barras_probabilidad[nombre_clase] = barra

        columna_resultado.addWidget(QLabel("Indicadores detectados", objectName="subtituloSeccion"))
        self.lista_indicadores = QListWidget()
        self.lista_indicadores.setWordWrap(True)
        columna_resultado.addWidget(self.lista_indicadores)

        self.etiqueta_recomendacion = QLabel(wordWrap=True)
        columna_resultado.addWidget(self.etiqueta_recomendacion)

        layout.addWidget(panel_entrada, 5)
        layout.addWidget(panel_resultado, 4)
        return pestana

    def _crear_pestana_historial(self):
        pestana = QWidget()
        layout = QVBoxLayout(pestana)
        layout.setContentsMargins(0, 14, 0, 0)

        tarjeta = QFrame(objectName="tarjeta")
        columna = QVBoxLayout(tarjeta)
        columna.setContentsMargins(18, 18, 18, 18)

        fila_titulo = QHBoxLayout()
        fila_titulo.addWidget(QLabel("Historial de análisis", objectName="tituloSeccion"))
        fila_titulo.addStretch()
        boton_actualizar = QPushButton("Actualizar", objectName="botonSecundario")
        boton_actualizar.clicked.connect(self.cargar_historial)
        boton_borrar = QPushButton("Borrar historial", objectName="botonPeligro")
        boton_borrar.clicked.connect(self.borrar_historial)
        fila_titulo.addWidget(boton_actualizar)
        fila_titulo.addWidget(boton_borrar)
        columna.addLayout(fila_titulo)
        columna.addWidget(QLabel(
            "Doble clic sobre una fila para ver el mensaje completo y sus indicadores.",
            objectName="textoSecundario",
        ))

        self.tabla_historial = QTableWidget(0, 5)
        self.tabla_historial.setHorizontalHeaderLabels(
            ["ID", "Fecha", "Resultado", "Probabilidad", "Mensaje"]
        )
        self.tabla_historial.verticalHeader().setVisible(False)
        self.tabla_historial.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.tabla_historial.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.tabla_historial.setAlternatingRowColors(True)
        cabecera = self.tabla_historial.horizontalHeader()
        for columna_tabla in range(4):
            cabecera.setSectionResizeMode(columna_tabla, QHeaderView.ResizeMode.ResizeToContents)
        cabecera.setSectionResizeMode(4, QHeaderView.ResizeMode.Stretch)
        self.tabla_historial.cellDoubleClicked.connect(self._ver_detalle_historial)
        columna.addWidget(self.tabla_historial)

        layout.addWidget(tarjeta)
        return pestana

    def _crear_pestana_estadisticas(self):
        pestana = QWidget()
        layout = QVBoxLayout(pestana)
        layout.setContentsMargins(0, 14, 0, 0)
        layout.setSpacing(14)

        # Tarjetas con los totales
        fila_tarjetas = QGridLayout()
        fila_tarjetas.setSpacing(14)
        self.etiquetas_totales = {}
        tarjetas = [("Total", "Mensajes analizados", "#2563eb")] + [
            (nombre, nombre, color) for nombre, color in COLORES_CLASE.items()
        ]
        for posicion, (clave, titulo, color) in enumerate(tarjetas):
            tarjeta = QFrame(objectName="tarjeta")
            columna = QVBoxLayout(tarjeta)
            columna.setContentsMargins(18, 14, 18, 14)
            numero = QLabel("0")
            numero.setStyleSheet(f"color: {color}; font-size: 26pt; font-weight: 800;")
            columna.addWidget(numero)
            columna.addWidget(QLabel(titulo, objectName="textoSecundario"))
            fila_tarjetas.addWidget(tarjeta, 0, posicion)
            self.etiquetas_totales[clave] = numero
        layout.addLayout(fila_tarjetas)

        # Distribución porcentual
        tarjeta_distribucion = QFrame(objectName="tarjeta")
        columna_distribucion = QVBoxLayout(tarjeta_distribucion)
        columna_distribucion.setContentsMargins(18, 16, 18, 16)
        columna_distribucion.addWidget(QLabel("Distribución de resultados", objectName="tituloSeccion"))
        self.barras_distribucion = {}
        for nombre_clase, color in COLORES_CLASE.items():
            fila = QHBoxLayout()
            etiqueta = QLabel(nombre_clase)
            etiqueta.setFixedWidth(70)
            barra = QProgressBar()
            barra.setRange(0, 100)
            barra.setStyleSheet(estilo_barra(color))
            fila.addWidget(etiqueta)
            fila.addWidget(barra)
            columna_distribucion.addLayout(fila)
            self.barras_distribucion[nombre_clase] = barra
        layout.addWidget(tarjeta_distribucion)

        # Información y métricas del modelo
        tarjeta_modelo = QFrame(objectName="tarjeta")
        columna_modelo = QVBoxLayout(tarjeta_modelo)
        columna_modelo.setContentsMargins(18, 16, 18, 16)
        columna_modelo.addWidget(QLabel(
            f"Modelo en uso: {self.analizador.nombre_modelo}  (TF-IDF + Machine Learning)",
            objectName="tituloSeccion",
        ))
        self.texto_reporte = QPlainTextEdit(readOnly=True)
        self.texto_reporte.setFont(QFont("Consolas", 9))
        columna_modelo.addWidget(self.texto_reporte)
        layout.addWidget(tarjeta_modelo, 1)
        return pestana

    # ------------------------------------------------------------------
    # Acciones de la pestaña "Analizar"
    # ------------------------------------------------------------------
    def analizar_mensaje(self):
        try:
            resultado = self.analizador.analizar(self.campo_mensaje.toPlainText())
        except ValueError as error:
            QMessageBox.warning(self, "Mensaje no válido", str(error))
            return
        except Exception as error:
            QMessageBox.critical(self, "Error", f"Ocurrió un error durante el análisis:\n{error}")
            return

        self._mostrar_resultado(resultado)
        self.statusBar().showMessage("Análisis completado y guardado en el historial.", 5000)

    def limpiar(self):
        self.campo_mensaje.clear()
        self._mostrar_resultado_vacio()
        self.campo_mensaje.setFocus()

    def _actualizar_contador(self):
        cantidad = len(self.campo_mensaje.toPlainText())
        self.etiqueta_contador.setText(f"{cantidad} caracteres")

    def _mostrar_resultado(self, resultado):
        color = COLORES_CLASE[resultado.etiqueta]
        self._pintar_etiqueta_resultado(resultado.etiqueta.upper(), color)
        self.etiqueta_probabilidad.setText(f"Probabilidad: {resultado.probabilidad:.1f} %")
        self.etiqueta_probabilidad.setStyleSheet(f"color: {color}; font-size: 16pt; font-weight: 700;")
        self.etiqueta_riesgo.setText(f"Nivel de riesgo: {resultado.nivel_riesgo}")

        for nombre_clase, barra in self.barras_probabilidad.items():
            valor = resultado.probabilidades.get(nombre_clase, 0.0)
            barra.setValue(round(valor))
            barra.setFormat(f"{valor:.1f} %")

        self.lista_indicadores.clear()
        if resultado.indicadores:
            self.lista_indicadores.addItems(f"•  {indicador}" for indicador in resultado.indicadores)
        else:
            self.lista_indicadores.addItem("No se detectaron indicadores de riesgo.")

        self._pintar_recomendacion(resultado.recomendacion, color)

    def _mostrar_resultado_vacio(self):
        self._pintar_etiqueta_resultado("SIN ANALIZAR", COLOR_NEUTRO)
        self.etiqueta_probabilidad.setText("Probabilidad: -- %")
        self.etiqueta_probabilidad.setStyleSheet(
            f"color: {COLOR_NEUTRO}; font-size: 16pt; font-weight: 700;"
        )
        self.etiqueta_riesgo.setText("Nivel de riesgo: --")
        for barra in self.barras_probabilidad.values():
            barra.setValue(0)
            barra.setFormat("0 %")
        self.lista_indicadores.clear()
        self._pintar_recomendacion("Ingrese un mensaje para comenzar el análisis.", COLOR_NEUTRO)

    def _pintar_etiqueta_resultado(self, texto, color):
        self.etiqueta_resultado.setText(texto)
        self.etiqueta_resultado.setStyleSheet(
            f"background-color: {color}; color: white; font-size: 22pt; font-weight: 800;"
            "border-radius: 10px; padding: 14px; letter-spacing: 2px;"
        )

    def _pintar_recomendacion(self, texto, color):
        self.etiqueta_recomendacion.setText(texto)
        self.etiqueta_recomendacion.setStyleSheet(
            f"background: #f8fafc; border-left: 5px solid {color};"
            "padding: 10px; border-radius: 4px; font-weight: 600;"
        )

    # ------------------------------------------------------------------
    # Acciones de "Historial" y "Estadísticas"
    # ------------------------------------------------------------------
    def _al_cambiar_pestana(self, indice):
        if indice == 1:
            self.cargar_historial()
        elif indice == 2:
            self.cargar_estadisticas()

    def cargar_historial(self):
        self.registros_historial = self.analizador.obtener_historial()
        self.tabla_historial.setRowCount(len(self.registros_historial))

        for fila, registro in enumerate(self.registros_historial):
            id_analisis, mensaje, resultado, probabilidad, _indicadores, fecha = registro
            valores = [
                str(id_analisis), fecha, resultado,
                f"{probabilidad:.1f} %", mensaje.replace("\n", " "),
            ]
            for columna, valor in enumerate(valores):
                celda = QTableWidgetItem(valor)
                if columna == 2:
                    celda.setForeground(QColor(COLORES_CLASE.get(resultado, COLOR_NEUTRO)))
                    fuente = celda.font()
                    fuente.setBold(True)
                    celda.setFont(fuente)
                self.tabla_historial.setItem(fila, columna, celda)

    def _ver_detalle_historial(self, fila, _columna):
        id_analisis, mensaje, resultado, probabilidad, indicadores, fecha = self.registros_historial[fila]
        lista_indicadores = "\n".join(
            f"  • {indicador}" for indicador in indicadores.split(" | ") if indicador
        ) or "  Ninguno"
        QMessageBox.information(
            self,
            f"Análisis #{id_analisis}",
            f"Fecha: {fecha}\nResultado: {resultado} ({probabilidad:.1f} %)\n\n"
            f"Mensaje:\n{mensaje}\n\nIndicadores:\n{lista_indicadores}",
        )

    def borrar_historial(self):
        respuesta = QMessageBox.question(
            self, "Borrar historial",
            "¿Está seguro de que desea eliminar todo el historial de análisis?",
        )
        if respuesta == QMessageBox.StandardButton.Yes:
            self.analizador.borrar_historial()
            self.cargar_historial()
            self.statusBar().showMessage("Historial eliminado.", 5000)

    def cargar_estadisticas(self):
        estadisticas = self.analizador.obtener_estadisticas()
        total = estadisticas["Total"]

        for clave, etiqueta in self.etiquetas_totales.items():
            etiqueta.setText(str(estadisticas.get(clave, 0)))

        for nombre_clase, barra in self.barras_distribucion.items():
            cantidad = estadisticas.get(nombre_clase, 0)
            porcentaje = cantidad / total * 100 if total else 0
            barra.setValue(round(porcentaje))
            palabra = "mensaje" if cantidad == 1 else "mensajes"
            barra.setFormat(f"{cantidad} {palabra}  ({porcentaje:.1f} %)")

        self.texto_reporte.setPlainText(self.analizador.obtener_reporte_modelo())
