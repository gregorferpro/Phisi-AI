"""
Ejecuta los correos de demostración con el modelo real y muestra su predicción.

Uso (desde la carpeta backend):
    python -m scripts.demo_predictions [--output ../evidence/demo_predictions.json]
"""

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path

from app.ml.model_store import write_json
from app.ml.predictor import PhishingPredictor
from scripts.paths import DATA_DIR, MODEL_DIR

DEMO_FILE = DATA_DIR / "demo" / "demo_emails.json"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output")
    args = parser.parse_args()

    predictor = PhishingPredictor.from_directory(MODEL_DIR)
    emails = json.loads(DEMO_FILE.read_text(encoding="utf-8"))["emails"]
    results = []
    for email in emails:
        prediction = predictor.predict(email["subject"], email["body"])
        results.append({
            "id": email["id"],
            "expected": email["expected"],
            "predicted": prediction.result,
            "matches_expected": prediction.result == email["expected"],
            "phishing_probability": prediction.phishing_probability,
            "risk_level": prediction.risk_level,
            "top_phishing_terms": prediction.explanation["phishing_terms"],
            "top_legitimate_terms": prediction.explanation["legitimate_terms"],
        })
        print(f"{email['id']}: esperado={email['expected']} predicho={prediction.result} "
              f"p(phishing)={prediction.phishing_probability:.4f} riesgo={prediction.risk_level}")

    if args.output:
        write_json(Path(args.output), {
            "generated_at": datetime.now(UTC).isoformat(timespec="seconds"),
            "model": predictor.model_name,
            "model_sha256": predictor.metadata.get("sha256"),
            "note": "Correos sintéticos de demostración; no son métricas de rendimiento.",
            "results": results,
        })
        print(f"Guardado en {args.output}")


if __name__ == "__main__":
    main()
