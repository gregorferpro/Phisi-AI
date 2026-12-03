"""
Predicción con el modelo entrenado de PhishGuard AI.

Pipeline de predicción:
    mensaje -> preprocesamiento -> TF-IDF -> modelo -> probabilidades -> clase
"""

import joblib

from ia.entrenamiento import (
    NOMBRES_CLASES,
    RUTA_MODELO,
    RUTA_REPORTE,
    RUTA_VECTORIZADOR,
    entrenar_y_guardar,
)
from ia.preprocesamiento import limpiar_texto

NOMBRES_MODELOS = {
    "LogisticRegression": "Logistic Regression",
    "MultinomialNB": "Naive Bayes",
}


class Predictor:
    """Carga el modelo y el vectorizador guardados y clasifica mensajes."""

    def __init__(self):
        # Si todavía no existe un modelo entrenado, se entrena automáticamente.
        if not RUTA_MODELO.exists() or not RUTA_VECTORIZADOR.exists():
            print("No se encontró un modelo entrenado. Entrenando por primera vez...")
            entrenar_y_guardar(mostrar=False)

        self.modelo = joblib.load(RUTA_MODELO)
        self.vectorizador = joblib.load(RUTA_VECTORIZADOR)

        nombre_tecnico = type(self.modelo).__name__
        self.nombre_modelo = NOMBRES_MODELOS.get(nombre_tecnico, nombre_tecnico)

    def predecir(self, mensaje):
        """
        Clasifica un mensaje y devuelve un diccionario con:
            clase         -> 0, 1 o 2
            etiqueta      -> "Legítimo", "Spam" o "Phishing"
            probabilidad  -> confianza de la clase elegida (0-100)
            probabilidades-> probabilidad de cada clase (0-100)
        """
        texto_limpio = limpiar_texto(mensaje)
        vector_tfidf = self.vectorizador.transform([texto_limpio])
        probabilidades = self.modelo.predict_proba(vector_tfidf)[0]

        posicion_maxima = probabilidades.argmax()
        clase = int(self.modelo.classes_[posicion_maxima])
        return {
            "clase": clase,
            "etiqueta": NOMBRES_CLASES[clase],
            "probabilidad": round(float(probabilidades[posicion_maxima]) * 100, 2),
            "probabilidades": {
                NOMBRES_CLASES[int(c)]: round(float(p) * 100, 2)
                for c, p in zip(self.modelo.classes_, probabilidades)
            },
        }

    def obtener_reporte(self):
        """Devuelve el texto con las métricas del último entrenamiento."""
        if RUTA_REPORTE.exists():
            return RUTA_REPORTE.read_text(encoding="utf-8")
        return "No hay reporte disponible. Ejecute: python -m ia.entrenamiento"


if __name__ == "__main__":
    predictor = Predictor()
    print("Modelo cargado:", predictor.nombre_modelo)
    mensajes_prueba = [
        "URGENTE: su cuenta será suspendida. Ingrese al siguiente enlace para verificar sus datos.",
        "Felicidades, ganaste un viaje gratis, haz clic aquí para reclamar tu premio",
        "Hola, mañana tenemos reunión del proyecto a las 9 en la biblioteca",
    ]
    for mensaje in mensajes_prueba:
        resultado = predictor.predecir(mensaje)
        print(f"\n{mensaje}\n -> {resultado['etiqueta']} ({resultado['probabilidad']} %)")
        print("    ", resultado["probabilidades"])
