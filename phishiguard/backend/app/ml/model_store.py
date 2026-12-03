"""
Guardado y carga verificada del modelo entrenado.

joblib usa pickle, que puede ejecutar código al deserializar. Por eso el backend
solo carga el archivo del directorio configurado y únicamente si su hash SHA-256
coincide con el registrado por el script de entrenamiento en model_metadata.json.
"""

import hashlib
import json
from pathlib import Path

import joblib

MODEL_FILENAME = "phishing_model.joblib"
METADATA_FILENAME = "model_metadata.json"
METRICS_FILENAME = "metrics.json"
TRAINING_REPORT_FILENAME = "training_report.json"
CONFUSION_MATRIX_FILENAME = "confusion_matrix.png"


class ModelUnavailableError(RuntimeError):
    pass


class ModelIntegrityError(RuntimeError):
    pass


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read_json(path: Path) -> dict | None:
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def save_model(pipeline, model_dir: Path, metadata: dict) -> dict:
    model_dir.mkdir(parents=True, exist_ok=True)
    model_path = model_dir / MODEL_FILENAME
    joblib.dump(pipeline, model_path, compress=3)
    full_metadata = {
        **metadata,
        "model_file": MODEL_FILENAME,
        "sha256": sha256_file(model_path),
        "size_bytes": model_path.stat().st_size,
    }
    write_json(model_dir / METADATA_FILENAME, full_metadata)
    return full_metadata


def load_verified_model(model_dir: Path):
    model_path = model_dir / MODEL_FILENAME
    metadata = read_json(model_dir / METADATA_FILENAME)
    if not model_path.exists() or metadata is None:
        raise ModelUnavailableError(
            "No hay un modelo entrenado. Ejecute 'python -m scripts.train_model' en la carpeta backend."
        )
    if metadata.get("model_file") != MODEL_FILENAME:
        raise ModelIntegrityError("Los metadatos no corresponden al archivo de modelo esperado.")
    if sha256_file(model_path) != metadata.get("sha256"):
        raise ModelIntegrityError(
            "El hash SHA-256 del modelo no coincide con model_metadata.json; no se cargará."
        )
    return joblib.load(model_path), metadata
