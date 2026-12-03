"""
Capa de lógica / servicios de PhishGuard AI.

Responsabilidades:
    - validar el mensaje recibido desde la interfaz;
    - pedir la predicción al módulo de inteligencia artificial;
    - detectar indicadores de riesgo con un sistema de reglas (solo para EXPLICAR);
    - construir una respuesta entendible para el usuario;
    - guardar el análisis en la base de datos.
"""

import re
from dataclasses import dataclass, field

from datos.database import BaseDatos
from ia.predictor import Predictor
from ia.preprocesamiento import detectar_urls, normalizar

LONGITUD_MINIMA = 5
LONGITUD_MAXIMA = 5000

# Sistema de reglas: cada indicador tiene una lista de patrones (expresiones regulares).
# Los patrones se aplican sobre el texto en minúsculas y sin tildes.
# \w* permite capturar variantes: "bloque\w*" -> bloqueada, bloqueo, bloquearemos...
REGLAS_INDICADORES = {
    "Lenguaje de urgencia": [
        r"\burgente\w*", r"\binmediat\w*", r"\bahora\b", r"\bhoy mismo\b",
        r"\bultimo aviso\b", r"\b24 horas\b", r"\bcuanto antes\b",
    ],
    "Solicitud de credenciales o datos personales": [
        r"\bcontrasena\w*", r"\bclave\w*", r"\bpin\b", r"\busuario\b",
        r"\btarjeta\w*", r"\bcodigo\w*", r"\bcvv\b", r"\bcredencial\w*",
        r"\bdatos personales\b", r"\bdatos bancarios\b", r"\bnumero de cuenta\b",
    ],
    "Amenaza de bloqueo o suspensión de cuenta": [
        r"\bsuspend\w*", r"\bbloque\w*", r"\bdesactiv\w*", r"\binhabilit\w*",
        r"\brestringid\w*", r"\bcierre\b", r"\bcerrad[oa]\b", r"\beliminad[oa]\b",
        r"\bexpir\w*",
    ],
    "Promesa de premios o recompensas": [
        r"\bganaste\b", r"\bpremi\w*", r"\bganador\w*", r"\brecompensa\w*",
        r"\bgratis\b", r"\bsorteo\w*", r"\bregalo\w*",
    ],
    "Solicitud de verificar o confirmar la cuenta": [
        r"\bverifi\w* (su|tu|sus|tus) (cuenta|identidad|datos|informacion)",
        r"\bconfirm\w* (su|tu|sus|tus) (cuenta|identidad|datos|usuario|contrasena)",
        r"\bvalid\w* (su|tu) (cuenta|identidad)",
        r"\bactualic\w* (sus|tus) datos\b", r"\binici\w* sesion\b",
        r"\bhaga clic\b", r"\bhaz clic\b", r"\bclic aqui\b",
    ],
}

# Características de un enlace que lo vuelven sospechoso
DOMINIOS_SOSPECHOSOS = (".xyz", ".info", ".top", ".online", ".site", "bit.ly")
PALABRAS_ENLACE_SOSPECHOSO = ("login", "verific", "seguro", "seguridad", "pago", "cuenta", "desbloqueo")

NIVEL_RIESGO = {"Legítimo": "Bajo", "Spam": "Medio", "Phishing": "Alto"}

RECOMENDACIONES = {
    "Legítimo": "El mensaje parece seguro. Aun así, no comparta datos sensibles por este medio.",
    "Spam": "Mensaje publicitario no deseado. Evite responder o hacer clic en sus enlaces.",
    "Phishing": "¡Posible fraude! No haga clic en enlaces ni entregue contraseñas, PIN o códigos.",
}


@dataclass
class ResultadoAnalisis:
    """Respuesta completa que se envía a la interfaz."""
    mensaje: str
    etiqueta: str
    probabilidad: float
    probabilidades: dict
    indicadores: list = field(default_factory=list)
    nivel_riesgo: str = ""
    recomendacion: str = ""


def detectar_indicadores(mensaje):
    """Aplica las reglas y devuelve una lista de indicadores con las palabras encontradas."""
    texto = normalizar(mensaje)
    # Para mostrar las palabras con sus tildes originales (si las longitudes coinciden)
    texto_para_mostrar = mensaje.lower() if len(texto) == len(mensaje) else texto
    indicadores = []

    for nombre_indicador, patrones in REGLAS_INDICADORES.items():
        coincidencias = []
        for patron in patrones:
            for encontrado in re.finditer(patron, texto):
                palabra = texto_para_mostrar[encontrado.start():encontrado.end()]
                if palabra not in coincidencias:
                    coincidencias.append(palabra)
        if coincidencias:
            indicadores.append(f"{nombre_indicador}: {', '.join(coincidencias)}")

    urls = detectar_urls(mensaje)
    if urls:
        indicadores.append(f"Contiene enlace(s): {', '.join(urls)}")

        enlaces_sospechosos = [url for url in urls if es_enlace_sospechoso(url)]
        if enlaces_sospechosos:
            indicadores.append(f"Enlace con características sospechosas: {', '.join(enlaces_sospechosos)}")

    return indicadores


def es_enlace_sospechoso(url):
    """Un enlace es sospechoso si no usa HTTPS, usa acortadores/dominios raros o imita a un banco."""
    url = url.lower()
    sin_https = url.startswith("http://")
    dominio_raro = any(dominio in url for dominio in DOMINIOS_SOSPECHOSOS)
    imita_servicio = any(palabra in url for palabra in PALABRAS_ENLACE_SOSPECHOSO)
    return sin_https or dominio_raro or imita_servicio


class Analizador:
    """Coordina la interfaz, el modelo de IA y la base de datos."""

    def __init__(self, predictor=None, base_datos=None):
        self.predictor = predictor or Predictor()
        self.base_datos = base_datos or BaseDatos()

    @property
    def nombre_modelo(self):
        return self.predictor.nombre_modelo

    def validar_mensaje(self, mensaje):
        """Lanza ValueError con un texto claro si el mensaje no es válido."""
        mensaje = (mensaje or "").strip()
        if not mensaje:
            raise ValueError("Debe ingresar un mensaje para analizar.")
        if len(mensaje) < LONGITUD_MINIMA:
            raise ValueError(f"El mensaje es demasiado corto (mínimo {LONGITUD_MINIMA} caracteres).")
        if len(mensaje) > LONGITUD_MAXIMA:
            raise ValueError(f"El mensaje es demasiado largo (máximo {LONGITUD_MAXIMA} caracteres).")
        if not re.search(r"[a-zA-ZáéíóúÁÉÍÓÚñÑ]", mensaje):
            raise ValueError("El mensaje debe contener texto, no solo números o símbolos.")
        return mensaje

    def analizar(self, mensaje):
        """Proceso completo: validar -> predecir -> explicar -> guardar -> responder."""
        mensaje = self.validar_mensaje(mensaje)

        prediccion = self.predictor.predecir(mensaje)
        indicadores = detectar_indicadores(mensaje)
        etiqueta = prediccion["etiqueta"]

        recomendacion = RECOMENDACIONES[etiqueta]
        if etiqueta == "Legítimo" and indicadores:
            recomendacion = (
                "El modelo lo considera legítimo, pero se detectaron algunos indicadores "
                "de riesgo. Revíselo con precaución."
            )

        resultado = ResultadoAnalisis(
            mensaje=mensaje,
            etiqueta=etiqueta,
            probabilidad=prediccion["probabilidad"],
            probabilidades=prediccion["probabilidades"],
            indicadores=indicadores,
            nivel_riesgo=NIVEL_RIESGO[etiqueta],
            recomendacion=recomendacion,
        )

        self.base_datos.guardar_analisis(
            mensaje=mensaje,
            resultado=etiqueta,
            probabilidad=resultado.probabilidad,
            indicadores=" | ".join(indicadores),
        )
        return resultado

    def obtener_historial(self, limite=100):
        return self.base_datos.obtener_historial(limite)

    def obtener_estadisticas(self):
        return self.base_datos.obtener_estadisticas()

    def borrar_historial(self):
        self.base_datos.borrar_historial()

    def obtener_reporte_modelo(self):
        return self.predictor.obtener_reporte()


if __name__ == "__main__":
    from datos.database import CARPETA_PROYECTO

    base_prueba = BaseDatos(CARPETA_PROYECTO / "database" / "prueba_servicios.db")
    analizador = Analizador(base_datos=base_prueba)

    ejemplo = ("URGENTE: su cuenta será suspendida. Ingrese al siguiente enlace "
               "http://banco-verificacion.com para verificar sus datos y su contraseña.")
    resultado = analizador.analizar(ejemplo)
    print(f"Resultado    : {resultado.etiqueta.upper()}")
    print(f"Probabilidad : {resultado.probabilidad} %")
    print(f"Riesgo       : {resultado.nivel_riesgo}")
    print("Indicadores  :")
    for indicador in resultado.indicadores:
        print("   -", indicador)
    print("Recomendación:", resultado.recomendacion)

    for mensaje_invalido in ["", "   ", "123", "12345 6789"]:
        try:
            analizador.analizar(mensaje_invalido)
        except ValueError as error:
            print(f"Validación OK ({mensaje_invalido!r}): {error}")

    print("Estadísticas :", analizador.obtener_estadisticas())
    base_prueba.ruta_base_datos.unlink()
