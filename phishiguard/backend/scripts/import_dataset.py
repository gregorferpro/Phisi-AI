"""
Importa y prepara un CSV de correos etiquetados ubicado en backend/data/raw/.

Pasos: validación de columnas, eliminación de textos vacíos, normalización de
etiquetas, eliminación de duplicados (incluidos los contradictorios).

Uso (desde la carpeta backend):
    python -m scripts.import_dataset
    python -m scripts.import_dataset --input data/raw/otro.csv --text-column body --label-column label \
        --source-name "Mi dataset" --source-url https://... --license "CC BY 4.0"
"""

import argparse
from datetime import UTC, datetime
from pathlib import Path

from app.config import BACKEND_DIR
from app.ml.dataset import DatasetError, prepare_dataset, read_csv
from app.ml.model_store import sha256_file, write_json
from scripts.paths import CLEAN_DATASET, DATASET_REPORT, DEFAULT_DATASET, RAW_DIR


def find_input(explicit: str | None) -> Path:
    if explicit:
        path = Path(explicit)
        return path if path.is_absolute() else (BACKEND_DIR / path)
    default = RAW_DIR / DEFAULT_DATASET["file_name"]
    if default.exists():
        return default
    csv_files = sorted(RAW_DIR.glob("*.csv"))
    if len(csv_files) == 1:
        return csv_files[0]
    raise DatasetError(
        "No se encontró un CSV en backend/data/raw/. Descárguelo con "
        "'python -m scripts.download_dataset' o indique --input."
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--input")
    parser.add_argument("--text-column")
    parser.add_argument("--label-column")
    parser.add_argument("--source-name")
    parser.add_argument("--source-url")
    parser.add_argument("--license")
    args = parser.parse_args()

    input_path = find_input(args.input)
    print(f"Leyendo {input_path} ...")
    raw = read_csv(input_path)
    clean, report = prepare_dataset(raw, args.text_column, args.label_column)

    is_default = input_path.name == DEFAULT_DATASET["file_name"] and not args.source_name
    source = dict(DEFAULT_DATASET) if is_default else {
        "file_name": input_path.name,
        "name": args.source_name or input_path.stem,
        "original_url": args.source_url or "No indicada",
        "license": args.license or "No indicada",
    }
    source["sha256"] = sha256_file(input_path)

    report = {"source": source, "imported_at": datetime.now(UTC).isoformat(timespec="seconds"), **report}

    CLEAN_DATASET.parent.mkdir(parents=True, exist_ok=True)
    clean.to_csv(CLEAN_DATASET, index=False, encoding="utf-8")
    write_json(DATASET_REPORT, report)

    removed = report["removed"]
    print(f"Registros originales : {report['original_records']:,}")
    print(f"  - texto vacío      : {removed['empty_text']:,}")
    print(f"  - etiqueta inválida: {removed['unknown_label']:,}")
    print(f"  - duplicados contradictorios: {removed['conflicting_duplicates']:,}")
    print(f"  - duplicados       : {removed['duplicates']:,}")
    print(f"Registros finales    : {report['final_records']:,}")
    print(f"Distribución         : {report['class_distribution']} ({report['class_percentage']} %)")
    print(f"Dataset limpio       : {CLEAN_DATASET}")
    print(f"Informe              : {DATASET_REPORT}")


if __name__ == "__main__":
    try:
        main()
    except DatasetError as error:
        raise SystemExit(f"ERROR: {error}")
