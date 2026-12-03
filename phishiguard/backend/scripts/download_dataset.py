"""
Descarga el dataset público por defecto en backend/data/raw/.

Uso (desde la carpeta backend):
    python -m scripts.download_dataset
"""

import urllib.request

from app.ml.model_store import sha256_file
from scripts.paths import DEFAULT_DATASET, RAW_DIR


def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    destination = RAW_DIR / DEFAULT_DATASET["file_name"]
    print(f"Descargando {DEFAULT_DATASET['name']}\n  desde {DEFAULT_DATASET['download_url']}")
    urllib.request.urlretrieve(DEFAULT_DATASET["download_url"], destination)
    print(f"Guardado en {destination} ({destination.stat().st_size:,} bytes)")
    print(f"SHA-256: {sha256_file(destination)}")


if __name__ == "__main__":
    main()
