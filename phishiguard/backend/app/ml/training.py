"""Definición de los pipelines (TF-IDF + clasificador) y selección del mejor modelo."""

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_validate
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline

from app.ml.preprocessing import clean_text

RANDOM_STATE = 42
CV_FOLDS = 5
# Si el F1 de phishing de ambos modelos difiere menos que esto, se elige el de mayor precisión
# (menos falsos positivos).
F1_TIE_TOLERANCE = 0.005

MODEL_DISPLAY_NAMES = {
    "multinomial_nb": "Multinomial Naive Bayes",
    "logistic_regression": "Regresión Logística",
}


def _vectorizer() -> TfidfVectorizer:
    return TfidfVectorizer(
        preprocessor=clean_text,
        stop_words="english",
        ngram_range=(1, 2),
        min_df=2,
        max_df=0.95,
        max_features=50_000,
        sublinear_tf=True,
    )


def build_pipelines() -> dict[str, Pipeline]:
    return {
        "multinomial_nb": Pipeline([
            ("tfidf", _vectorizer()),
            ("clf", MultinomialNB(alpha=0.1)),
        ]),
        "logistic_regression": Pipeline([
            ("tfidf", _vectorizer()),
            ("clf", LogisticRegression(C=10, max_iter=2000, solver="liblinear", random_state=RANDOM_STATE)),
        ]),
    }


def cross_validate_pipeline(pipeline: Pipeline, texts, labels, folds: int = CV_FOLDS) -> dict:
    """Validación cruzada SOLO sobre el conjunto de entrenamiento (el Pipeline evita fugas)."""
    splitter = StratifiedKFold(n_splits=folds, shuffle=True, random_state=RANDOM_STATE)
    scores = cross_validate(
        pipeline, texts, labels, cv=splitter,
        scoring={"accuracy": "accuracy", "precision": "precision", "recall": "recall", "f1": "f1"},
        n_jobs=-1,
    )
    summary = {"folds": folds}
    for metric in ("accuracy", "precision", "recall", "f1"):
        values = scores[f"test_{metric}"]
        summary[metric] = {"mean": round(float(values.mean()), 4), "std": round(float(values.std()), 4)}
    return summary


def select_best(cv_results: dict[str, dict]) -> tuple[str, str]:
    """Elige por F1 de phishing en validación cruzada; ante empate, mayor precisión."""
    ranked = sorted(cv_results.items(), key=lambda item: item[1]["f1"]["mean"], reverse=True)
    best_key, best = ranked[0]
    reason = f"Mayor F1 de phishing en validación cruzada ({best['f1']['mean']:.4f})."
    if len(ranked) > 1:
        second_key, second = ranked[1]
        if abs(best["f1"]["mean"] - second["f1"]["mean"]) < F1_TIE_TOLERANCE:
            if second["precision"]["mean"] > best["precision"]["mean"]:
                best_key, best = second_key, second
            reason = (
                f"F1 de phishing prácticamente empatado (diferencia < {F1_TIE_TOLERANCE}); "
                f"se eligió el de mayor precisión ({best['precision']['mean']:.4f}) "
                "para reducir falsos positivos."
            )
    return best_key, reason
