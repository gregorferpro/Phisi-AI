"""
Entrena y compara Multinomial Naive Bayes y Regresión Logística.

1. Divide el dataset limpio en 80 % entrenamiento / 20 % prueba (estratificado, random_state=42).
2. Validación cruzada estratificada de 5 particiones SOLO sobre entrenamiento.
3. Selecciona el modelo con mayor F1 de phishing (ante empate, mayor precisión).
4. Entrena ambos con todo el conjunto de entrenamiento y los evalúa en prueba (informativo).
5. Guarda el modelo seleccionado (.joblib + SHA-256) y ejecuta la evaluación.

Uso (desde la carpeta backend):
    python -m scripts.train_model
"""

import time
from datetime import UTC, datetime

import pandas as pd
from sklearn.model_selection import train_test_split

from app.ml.evaluation import compute_metrics
from app.ml.model_store import TRAINING_REPORT_FILENAME, read_json, save_model, write_json
from app.ml.training import (
    CV_FOLDS,
    MODEL_DISPLAY_NAMES,
    RANDOM_STATE,
    build_pipelines,
    cross_validate_pipeline,
    select_best,
)
from scripts import evaluate_model
from scripts.paths import CLEAN_DATASET, DATASET_REPORT, MODEL_DIR, TEST_SPLIT

TEST_SIZE = 0.2


def class_counts(labels) -> dict:
    return {"legitimo": int((labels == 0).sum()), "phishing": int((labels == 1).sum())}


def main() -> None:
    if not CLEAN_DATASET.exists():
        raise SystemExit("ERROR: no existe data/processed/emails_clean.csv. Ejecute 'python -m scripts.import_dataset'.")

    data = pd.read_csv(CLEAN_DATASET, encoding="utf-8")
    dataset_report = read_json(DATASET_REPORT) or {}
    x_train, x_test, y_train, y_test = train_test_split(
        data["text"], data["label"], test_size=TEST_SIZE, stratify=data["label"], random_state=RANDOM_STATE
    )
    pd.DataFrame({"text": x_test, "label": y_test}).to_csv(TEST_SPLIT, index=False, encoding="utf-8")
    print(f"Entrenamiento: {len(x_train):,} | Prueba: {len(x_test):,}")

    pipelines = build_pipelines()
    cv_results, test_results, fitted, timings = {}, {}, {}, {}
    for key, pipeline in pipelines.items():
        name = MODEL_DISPLAY_NAMES[key]
        print(f"\n[{name}] validación cruzada ({CV_FOLDS} particiones)...")
        start = time.perf_counter()
        cv_results[key] = cross_validate_pipeline(pipeline, x_train, y_train)
        cv_seconds = time.perf_counter() - start
        print(f"  F1 phishing CV: {cv_results[key]['f1']['mean']:.4f} ± {cv_results[key]['f1']['std']:.4f}")

        start = time.perf_counter()
        pipeline.fit(x_train, y_train)
        fit_seconds = time.perf_counter() - start
        probabilities = pipeline.predict_proba(x_test)[:, list(pipeline.classes_).index(1)]
        test_results[key] = compute_metrics(y_test, (probabilities >= 0.5).astype(int), probabilities)
        fitted[key] = pipeline
        timings[key] = {"cross_validation_seconds": round(cv_seconds, 1), "fit_seconds": round(fit_seconds, 1)}
        print(f"  Prueba -> accuracy {test_results[key]['accuracy']:.4f} | F1 {test_results[key]['f1']:.4f} "
              f"| FP {test_results[key]['false_positives']} | FN {test_results[key]['false_negatives']}")

    best_key, reason = select_best(cv_results)
    best_pipeline = fitted[best_key]
    trained_at = datetime.now(UTC).isoformat(timespec="seconds")

    metadata = save_model(best_pipeline, MODEL_DIR, {
        "model_key": best_key,
        "model_display_name": MODEL_DISPLAY_NAMES[best_key],
        "algorithm": type(best_pipeline.named_steps["clf"]).__name__,
        "trained_at": trained_at,
        "random_state": RANDOM_STATE,
        "test_size": TEST_SIZE,
        "train_size": int(len(x_train)),
        "test_size_records": int(len(x_test)),
        "train_class_distribution": class_counts(y_train),
        "test_class_distribution": class_counts(y_test),
        "classes": {"0": "legitimo", "1": "phishing"},
        "vocabulary_size": int(len(best_pipeline.named_steps["tfidf"].vocabulary_)),
        "vectorizer_params": {
            k: v for k, v in best_pipeline.named_steps["tfidf"].get_params().items()
            if k in {"ngram_range", "min_df", "max_df", "max_features", "sublinear_tf", "stop_words"}
        },
        "classifier_params": {
            k: v for k, v in best_pipeline.named_steps["clf"].get_params().items()
            if isinstance(v, (int, float, str, bool)) or v is None
        },
        "selection_reason": reason,
        "dataset": {
            "name": dataset_report.get("source", {}).get("name"),
            "url": dataset_report.get("source", {}).get("original_url"),
            "license": dataset_report.get("source", {}).get("license"),
            "original_records": dataset_report.get("original_records"),
            "removed": dataset_report.get("removed"),
            "records": dataset_report.get("final_records"),
            "class_distribution": dataset_report.get("class_distribution"),
        },
    })

    write_json(MODEL_DIR / TRAINING_REPORT_FILENAME, {
        "trained_at": trained_at,
        "selection_criterion": (
            "Mayor F1 de la clase phishing en validación cruzada estratificada de 5 particiones "
            "sobre el conjunto de entrenamiento; si la diferencia es < 0.005 se prefiere la mayor "
            "precisión (menos falsos positivos). El conjunto de prueba no se usa para elegir."
        ),
        "selected_model": best_key,
        "selection_reason": reason,
        "split": {
            "train_size": int(len(x_train)), "test_size": int(len(x_test)),
            "train_class_distribution": class_counts(y_train),
            "test_class_distribution": class_counts(y_test),
        },
        "models": {
            key: {
                "display_name": MODEL_DISPLAY_NAMES[key],
                "cross_validation": cv_results[key],
                "test": {k: v for k, v in test_results[key].items() if k != "classification_report"},
                "timing": timings[key],
            }
            for key in pipelines
        },
    })

    print(f"\nModelo seleccionado: {MODEL_DISPLAY_NAMES[best_key]} — {reason}")
    print(f"Guardado en {MODEL_DIR} (SHA-256 {metadata['sha256'][:16]}...)")
    evaluate_model.main([])


if __name__ == "__main__":
    main()
