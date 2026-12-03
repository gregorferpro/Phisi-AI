"""
Entrenamiento de los modelos de PhishGuard AI.

Flujo:
    dataset CSV -> preprocesamiento -> división 80/20 -> TF-IDF
    -> entrenamiento (Logistic Regression y Naive Bayes)
    -> evaluación -> selección del mejor -> guardado con joblib

Ejecutar desde la carpeta raíz del proyecto:
    python -m ia.entrenamiento
"""

from pathlib import Path

import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_recall_fscore_support,
)
from sklearn.model_selection import train_test_split
from sklearn.naive_bayes import MultinomialNB

from ia.preprocesamiento import limpiar_texto

CARPETA_PROYECTO = Path(__file__).resolve().parent.parent
RUTA_DATASET = CARPETA_PROYECTO / "dataset" / "mensajes.csv"
CARPETA_MODELO = CARPETA_PROYECTO / "modelo"
RUTA_MODELO = CARPETA_MODELO / "modelo_phishing.joblib"
RUTA_VECTORIZADOR = CARPETA_MODELO / "vectorizador_tfidf.joblib"
RUTA_REPORTE = CARPETA_MODELO / "reporte_entrenamiento.txt"

NOMBRES_CLASES = ["Legítimo", "Spam", "Phishing"]
CLASE_PHISHING = 2


def cargar_dataset(ruta=RUTA_DATASET):
    """Lee el CSV y devuelve los textos limpios y sus clases."""
    datos = pd.read_csv(ruta, encoding="utf-8")
    datos = datos.dropna(subset=["texto", "clase"])
    textos_limpios = datos["texto"].apply(limpiar_texto)
    clases = datos["clase"].astype(int)
    return textos_limpios, clases


def evaluar_modelo(nombre, modelo, x_prueba, y_prueba):
    """Calcula las métricas del modelo y devuelve un diccionario con ellas."""
    predicciones = modelo.predict(x_prueba)

    precision, recall, f1, _ = precision_recall_fscore_support(
        y_prueba, predicciones, labels=[0, 1, 2], zero_division=0
    )

    return {
        "nombre": nombre,
        "modelo": modelo,
        "accuracy": accuracy_score(y_prueba, predicciones),
        "f1_macro": f1_score(y_prueba, predicciones, average="macro", zero_division=0),
        "precision_phishing": precision[CLASE_PHISHING],
        "recall_phishing": recall[CLASE_PHISHING],
        "f1_phishing": f1[CLASE_PHISHING],
        "matriz_confusion": confusion_matrix(y_prueba, predicciones, labels=[0, 1, 2]),
        "reporte": classification_report(
            y_prueba, predicciones, labels=[0, 1, 2],
            target_names=NOMBRES_CLASES, zero_division=0,
        ),
    }


def formatear_resultados(resultado):
    """Convierte las métricas de un modelo en texto legible."""
    matriz = resultado["matriz_confusion"]
    lineas = [
        "=" * 60,
        f"MODELO: {resultado['nombre']}",
        "=" * 60,
        f"Accuracy           : {resultado['accuracy']:.2%}",
        f"F1-score (macro)   : {resultado['f1_macro']:.2%}",
        "",
        "Rendimiento en la clase PHISHING:",
        f"  Precision        : {resultado['precision_phishing']:.2%}",
        f"  Recall           : {resultado['recall_phishing']:.2%}",
        f"  F1-score         : {resultado['f1_phishing']:.2%}",
        "",
        "Reporte por clase:",
        resultado["reporte"],
        "Matriz de confusión (filas = real, columnas = predicho):",
        f"{'':>12}" + "".join(f"{nombre:>12}" for nombre in NOMBRES_CLASES),
    ]
    for nombre_fila, fila in zip(NOMBRES_CLASES, matriz):
        lineas.append(f"{nombre_fila:>12}" + "".join(f"{valor:>12}" for valor in fila))
    lineas.append("")
    return "\n".join(lineas)


def entrenar_y_guardar(mostrar=True):
    """Entrena ambos modelos, elige el mejor y lo guarda junto al vectorizador."""
    textos, clases = cargar_dataset()

    # 80 % entrenamiento, 20 % prueba. 'stratify' mantiene la proporción de clases.
    x_entrenamiento, x_prueba, y_entrenamiento, y_prueba = train_test_split(
        textos, clases, test_size=0.2, random_state=42, stratify=clases
    )

    # TF-IDF: el vectorizador SOLO se ajusta con los datos de entrenamiento.
    # ngram_range=(1, 2) usa palabras sueltas y pares de palabras ("su cuenta").
    vectorizador = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)
    x_entrenamiento_tfidf = vectorizador.fit_transform(x_entrenamiento)
    x_prueba_tfidf = vectorizador.transform(x_prueba)

    modelos = {
        "Logistic Regression": LogisticRegression(C=10, max_iter=1000),
        "Naive Bayes": MultinomialNB(alpha=0.1),
    }

    resultados = []
    for nombre, modelo in modelos.items():
        modelo.fit(x_entrenamiento_tfidf, y_entrenamiento)
        resultados.append(evaluar_modelo(nombre, modelo, x_prueba_tfidf, y_prueba))

    # Criterio: mayor F1 en phishing; en caso de empate, mayor F1 macro.
    # Si siguen empatados, max() conserva el primero (Logistic Regression, modelo principal).
    mejor = max(resultados, key=lambda r: (r["f1_phishing"], r["f1_macro"]))

    resumen = (
        f"MODELO SELECCIONADO: {mejor['nombre']} "
        f"(F1 phishing = {mejor['f1_phishing']:.2%}, accuracy = {mejor['accuracy']:.2%})\n"
        f"Dataset: {len(textos)} mensajes | Entrenamiento: {len(x_entrenamiento)}"
        f" | Prueba: {len(x_prueba)}\n\n"
    )
    texto_reporte = resumen + "\n".join(formatear_resultados(r) for r in resultados)

    CARPETA_MODELO.mkdir(parents=True, exist_ok=True)
    joblib.dump(mejor["modelo"], RUTA_MODELO)
    joblib.dump(vectorizador, RUTA_VECTORIZADOR)
    RUTA_REPORTE.write_text(texto_reporte, encoding="utf-8")

    if mostrar:
        print(texto_reporte)
        print(f"Modelo guardado en      : {RUTA_MODELO}")
        print(f"Vectorizador guardado en: {RUTA_VECTORIZADOR}")
        print(f"Reporte guardado en     : {RUTA_REPORTE}")

    return mejor


if __name__ == "__main__":
    entrenar_y_guardar()
