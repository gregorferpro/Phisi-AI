"""Cálculo de métricas de clasificación y generación de la matriz de confusión."""

from pathlib import Path

import numpy as np
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)

from app.ml import LABEL_LEGITIMATE, LABEL_PHISHING

LABELS = [LABEL_LEGITIMATE, LABEL_PHISHING]
TARGET_NAMES = ["legitimo", "phishing"]


def compute_metrics(y_true, y_pred, y_proba=None) -> dict:
    matrix = confusion_matrix(y_true, y_pred, labels=LABELS)
    tn, fp, fn, tp = (int(v) for v in matrix.ravel())
    metrics = {
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "precision": round(float(precision_score(y_true, y_pred, pos_label=LABEL_PHISHING, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, pos_label=LABEL_PHISHING, zero_division=0)), 4),
        "f1": round(float(f1_score(y_true, y_pred, pos_label=LABEL_PHISHING, zero_division=0)), 4),
        "confusion_matrix": {
            "labels": TARGET_NAMES,
            "matrix": matrix.tolist(),
            "true_negatives": tn,
            "false_positives": fp,
            "false_negatives": fn,
            "true_positives": tp,
        },
        "false_positives": fp,
        "false_negatives": fn,
        "false_positive_rate": round(fp / (fp + tn), 4) if (fp + tn) else 0.0,
        "false_negative_rate": round(fn / (fn + tp), 4) if (fn + tp) else 0.0,
        "classification_report": classification_report(
            y_true, y_pred, labels=LABELS, target_names=TARGET_NAMES, output_dict=True, zero_division=0
        ),
        "support": {"legitimo": tn + fp, "phishing": fn + tp},
    }
    if y_proba is not None and len(np.unique(y_true)) == 2:
        metrics["roc_auc"] = round(float(roc_auc_score(y_true, y_proba)), 4)
    return metrics


def save_confusion_matrix_png(matrix: list[list[int]], path: Path, title: str) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    values = np.array(matrix)
    figure, axis = plt.subplots(figsize=(5.5, 4.6), dpi=150)
    image = axis.imshow(values, cmap="Blues")
    figure.colorbar(image, ax=axis, fraction=0.046, pad=0.04)
    axis.set_xticks([0, 1], labels=["Legítimo", "Phishing"])
    axis.set_yticks([0, 1], labels=["Legítimo", "Phishing"])
    axis.set_xlabel("Predicción del modelo")
    axis.set_ylabel("Etiqueta real")
    axis.set_title(title, fontsize=10)
    threshold = values.max() / 2
    for row in range(2):
        for col in range(2):
            axis.text(
                col, row, f"{values[row, col]:,}", ha="center", va="center", fontsize=13,
                color="white" if values[row, col] > threshold else "#0f172a",
            )
    figure.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(path)
    plt.close(figure)
