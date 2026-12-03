"""Carga, validación y preparación de datasets CSV de correos etiquetados."""

from pathlib import Path

import pandas as pd

from app.ml import LABEL_LEGITIMATE, LABEL_PHISHING

TEXT_COLUMN_CANDIDATES = ["email text", "text", "body", "email", "content", "message", "texto"]
LABEL_COLUMN_CANDIDATES = ["email type", "label", "class", "type", "category", "clase", "etiqueta"]

LABEL_MAP = {
    "phishing email": LABEL_PHISHING,
    "phishing": LABEL_PHISHING,
    "malicious": LABEL_PHISHING,
    "fraud": LABEL_PHISHING,
    "1": LABEL_PHISHING,
    "safe email": LABEL_LEGITIMATE,
    "safe": LABEL_LEGITIMATE,
    "legitimate": LABEL_LEGITIMATE,
    "legitimo": LABEL_LEGITIMATE,
    "legítimo": LABEL_LEGITIMATE,
    "ham": LABEL_LEGITIMATE,
    "0": LABEL_LEGITIMATE,
}


class DatasetError(ValueError):
    pass


def read_csv(path: Path) -> pd.DataFrame:
    if not path.exists():
        raise DatasetError(f"No se encontró el archivo: {path}")
    return pd.read_csv(path, encoding="utf-8", encoding_errors="replace", low_memory=False)


def detect_column(columns: list[str], candidates: list[str], explicit: str | None, kind: str) -> str:
    if explicit:
        if explicit not in columns:
            raise DatasetError(f"La columna de {kind} '{explicit}' no existe. Columnas: {columns}")
        return explicit
    lowered = {column.strip().lower(): column for column in columns}
    for candidate in candidates:
        if candidate in lowered:
            return lowered[candidate]
    raise DatasetError(
        f"No se pudo detectar la columna de {kind}. Columnas disponibles: {columns}. "
        f"Indíquela con --{'text' if kind == 'texto' else 'label'}-column."
    )


def normalize_label(value: object) -> int | None:
    if pd.isna(value):
        return None
    key = str(value).strip().lower()
    if key.endswith(".0"):
        key = key[:-2]
    return LABEL_MAP.get(key)


def prepare_dataset(
    raw: pd.DataFrame, text_column: str | None = None, label_column: str | None = None
) -> tuple[pd.DataFrame, dict]:
    """
    Devuelve un DataFrame con columnas `text` y `label` (0 = legítimo, 1 = phishing)
    y un informe con los registros eliminados en cada paso.
    """
    columns = list(raw.columns)
    text_col = detect_column(columns, TEXT_COLUMN_CANDIDATES, text_column, "texto")
    label_col = detect_column(columns, LABEL_COLUMN_CANDIDATES, label_column, "etiqueta")

    report: dict = {
        "original_records": int(len(raw)),
        "original_columns": columns,
        "text_column": text_col,
        "label_column": label_col,
        "original_label_values": {
            str(k): int(v) for k, v in raw[label_col].value_counts(dropna=False).items()
        },
        "removed": {},
    }

    data = pd.DataFrame({"text": raw[text_col], "raw_label": raw[label_col]})

    empty_mask = data["text"].isna() | (data["text"].astype(str).str.strip() == "")
    report["removed"]["empty_text"] = int(empty_mask.sum())
    data = data[~empty_mask].copy()
    data["text"] = data["text"].astype(str).str.strip()

    data["label"] = data["raw_label"].map(normalize_label)
    unknown_mask = data["label"].isna()
    report["removed"]["unknown_label"] = int(unknown_mask.sum())
    report["unknown_label_values"] = sorted({str(v) for v in data.loc[unknown_mask, "raw_label"]})[:20]
    data = data[~unknown_mask].copy()
    data["label"] = data["label"].astype(int)

    # Textos idénticos con etiquetas contradictorias: se eliminan todas sus copias.
    labels_per_text = data.groupby("text")["label"].nunique()
    conflicting = labels_per_text[labels_per_text > 1].index
    conflict_mask = data["text"].isin(conflicting)
    report["removed"]["conflicting_duplicates"] = int(conflict_mask.sum())
    data = data[~conflict_mask]

    duplicate_mask = data.duplicated(subset=["text"], keep="first")
    report["removed"]["duplicates"] = int(duplicate_mask.sum())
    data = data[~duplicate_mask]

    clean = data[["text", "label"]].reset_index(drop=True)
    if clean.empty or clean["label"].nunique() < 2:
        raise DatasetError("El dataset preparado debe contener correos de ambas clases.")

    report["removed"]["total"] = int(sum(report["removed"].values()))
    report["final_records"] = int(len(clean))
    report["class_distribution"] = {
        "legitimo": int((clean["label"] == LABEL_LEGITIMATE).sum()),
        "phishing": int((clean["label"] == LABEL_PHISHING).sum()),
    }
    report["class_percentage"] = {
        name: round(count / len(clean) * 100, 2) for name, count in report["class_distribution"].items()
    }
    lengths = clean["text"].str.len()
    report["text_length_chars"] = {
        "min": int(lengths.min()),
        "median": int(lengths.median()),
        "mean": round(float(lengths.mean()), 1),
        "max": int(lengths.max()),
    }
    return clean, report
