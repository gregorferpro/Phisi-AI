"""Rutas compartidas por los scripts de línea de comandos."""

from app.config import BACKEND_DIR, load_settings

DATA_DIR = BACKEND_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
CLEAN_DATASET = PROCESSED_DIR / "emails_clean.csv"
DATASET_REPORT = PROCESSED_DIR / "dataset_report.json"
TEST_SPLIT = PROCESSED_DIR / "test_split.csv"
MODEL_DIR = load_settings().model_dir

DEFAULT_DATASET = {
    "file_name": "Phishing_Email.csv",
    "name": "Phishing Email Detection (Phishing_Email.csv)",
    "author": "Usuario 'Cyber Cop' (subhajournal) en Kaggle",
    "original_url": "https://www.kaggle.com/datasets/subhajournal/phishingemails",
    "download_url": (
        "https://huggingface.co/datasets/zefang-liu/phishing-email-dataset/resolve/main/Phishing_Email.csv"
    ),
    "mirror": "https://huggingface.co/datasets/zefang-liu/phishing-email-dataset",
    "license": "GNU LGPL 3.0 (según la ficha del espejo en Hugging Face)",
    "language": "Inglés",
}
