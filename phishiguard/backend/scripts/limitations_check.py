"""
Comprobaciones reproducibles de limitaciones conocidas del modelo y del dataset.

1. Muestra aleatoria (random_state=42) de textos de la clase phishing del dataset limpio.
2. Predicción del modelo real sobre dos correos sintéticos en español.

Uso (desde la carpeta backend):
    python -m scripts.limitations_check --output ../evidence/limitaciones.json
"""

import argparse
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

from app.ml.model_store import write_json
from app.ml.predictor import PhishingPredictor
from scripts.paths import CLEAN_DATASET, MODEL_DIR

SPANISH_EMAILS = {
    "es_sospechoso": (
        "URGENTE: su cuenta será suspendida",
        "Estimado cliente, su cuenta bancaria será bloqueada. Ingrese al siguiente enlace "
        "http://banco-verificacion.com para verificar sus datos y su contraseña.",
    ),
    "es_legitimo": (
        "Reunión del proyecto",
        "Hola equipo, la reunión del proyecto de inteligencia artificial se pasa al jueves "
        "a las 10 en el aula B-204.",
    ),
}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output")
    args = parser.parse_args()

    data = pd.read_csv(CLEAN_DATASET, encoding="utf-8")
    sample = data[data["label"] == 1].sample(10, random_state=42)
    sample_texts = [" ".join(str(text).split())[:160] for text in sample["text"]]
    print("Muestra de la clase phishing (primeros 160 caracteres):")
    for text in sample_texts:
        print(" -", text)

    predictor = PhishingPredictor.from_directory(MODEL_DIR)
    spanish = {}
    print("\nCorreos sintéticos en español:")
    for key, (subject, body) in SPANISH_EMAILS.items():
        prediction = predictor.predict(subject, body)
        spanish[key] = {
            "subject": subject,
            "predicted": prediction.result,
            "phishing_probability": prediction.phishing_probability,
            "risk_level": prediction.risk_level,
            "recognized_terms": prediction.explanation["recognized_terms"],
        }
        print(f" - {key}: {prediction.result} p={prediction.phishing_probability:.4f} "
              f"términos reconocidos={prediction.explanation['recognized_terms']}")

    if args.output:
        write_json(Path(args.output), {
            "generated_at": datetime.now(UTC).isoformat(timespec="seconds"),
            "phishing_class_sample_random_state_42": sample_texts,
            "spanish_synthetic_emails": spanish,
        })
        print(f"\nGuardado en {args.output}")


if __name__ == "__main__":
    main()
