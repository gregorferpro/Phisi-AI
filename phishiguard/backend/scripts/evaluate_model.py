"""
Evalúa el modelo guardado sobre el conjunto de prueba y guarda los resultados.

Genera en trained_models/:
    metrics.json           -> accuracy, precision, recall, F1, FP, FN, matriz, classification report
    confusion_matrix.png   -> matriz de confusión como imagen

Uso (desde la carpeta backend):
    python -m scripts.evaluate_model
    python -m scripts.evaluate_model --test-csv data/processed/otro_test.csv
"""

import argparse
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

from app.config import BACKEND_DIR
from app.ml.evaluation import compute_metrics, save_confusion_matrix_png
from app.ml.model_store import (
    CONFUSION_MATRIX_FILENAME,
    METRICS_FILENAME,
    load_verified_model,
    write_json,
)
from app.ml.predictor import DECISION_THRESHOLD
from scripts.paths import MODEL_DIR, TEST_SPLIT


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--test-csv", help="CSV con columnas text,label (por defecto, la partición de prueba)")
    args = parser.parse_args(argv)

    test_path = Path(args.test_csv) if args.test_csv else TEST_SPLIT
    if not test_path.is_absolute():
        test_path = BACKEND_DIR / test_path
    if not test_path.exists():
        raise SystemExit("ERROR: no existe el conjunto de prueba. Ejecute 'python -m scripts.train_model'.")

    pipeline, metadata = load_verified_model(MODEL_DIR)
    test = pd.read_csv(test_path, encoding="utf-8")
    test["text"] = test["text"].fillna("").astype(str)

    phishing_index = list(pipeline.classes_).index(1)
    probabilities = pipeline.predict_proba(test["text"])[:, phishing_index]
    predictions = (probabilities >= DECISION_THRESHOLD).astype(int)
    metrics = compute_metrics(test["label"], predictions, probabilities)

    result = {
        "generated_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "model_key": metadata.get("model_key"),
        "model_name": metadata.get("model_display_name"),
        "model_sha256": metadata.get("sha256"),
        "trained_at": metadata.get("trained_at"),
        "test_set": {
            "file": test_path.name,
            "records": int(len(test)),
            "class_distribution": {
                "legitimo": int((test["label"] == 0).sum()),
                "phishing": int((test["label"] == 1).sum()),
            },
        },
        "decision_threshold": DECISION_THRESHOLD,
        "positive_class": "phishing",
        **metrics,
    }
    write_json(MODEL_DIR / METRICS_FILENAME, result)
    save_confusion_matrix_png(
        metrics["confusion_matrix"]["matrix"],
        MODEL_DIR / CONFUSION_MATRIX_FILENAME,
        f"{metadata.get('model_display_name')} — prueba ({len(test):,} correos)",
    )

    print(f"\nEvaluación de {metadata.get('model_display_name')} sobre {len(test):,} correos de prueba")
    for name in ("accuracy", "precision", "recall", "f1", "roc_auc"):
        if name in metrics:
            print(f"  {name:<10}: {metrics[name]:.4f}")
    print(f"  Falsos positivos: {metrics['false_positives']} | Falsos negativos: {metrics['false_negatives']}")
    print(f"Resultados en {MODEL_DIR / METRICS_FILENAME}")


if __name__ == "__main__":
    main()
