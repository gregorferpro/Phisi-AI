"""Inferencia con el Pipeline entrenado y explicación basada en los pesos del modelo."""

from dataclasses import dataclass
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.naive_bayes import MultinomialNB

from app.ml import LABEL_PHISHING
from app.ml.language import LANGUAGE_NAMES, detect_language, is_supported
from app.ml.model_store import load_verified_model
from app.ml.preprocessing import build_model_input

DECISION_THRESHOLD = 0.5
RISK_THRESHOLDS = {"medio": 0.30, "alto": 0.70}
TOP_TERMS = 6

DISCLAIMER = (
    "La probabilidad es una estimación estadística del modelo, no una certeza. "
    "Los términos listados son indicios estadísticos aprendidos del dataset de entrenamiento "
    "(peso del término en el modelo × su valor TF-IDF en este correo); no constituyen una "
    "explicación causal ni garantizan que el correo sea seguro o malicioso."
)


def risk_level_for(probability: float) -> str:
    if probability >= RISK_THRESHOLDS["alto"]:
        return "alto"
    if probability >= RISK_THRESHOLDS["medio"]:
        return "medio"
    return "bajo"


@dataclass
class Prediction:
    result: str
    phishing_probability: float
    risk_level: str
    explanation: dict
    language: str = "desconocido"
    # False si el idioma no es el del entrenamiento (inglés): el resultado no es fiable
    reliable: bool = True


class PhishingPredictor:
    def __init__(self, pipeline, metadata: dict):
        self.pipeline = pipeline
        self.metadata = metadata
        self.vectorizer = pipeline.named_steps["tfidf"]
        self.classifier = pipeline.named_steps["clf"]
        self.model_name = metadata.get("model_display_name", type(self.classifier).__name__)
        self.feature_names = self.vectorizer.get_feature_names_out()
        classes = list(self.classifier.classes_)
        self.phishing_index = classes.index(LABEL_PHISHING)
        self.term_weights, self.explanation_method = self._term_weights()

    @classmethod
    def from_directory(cls, model_dir: Path) -> "PhishingPredictor":
        pipeline, metadata = load_verified_model(model_dir)
        return cls(pipeline, metadata)

    def _term_weights(self) -> tuple[np.ndarray, str]:
        """Peso de cada término hacia phishing (positivo) o legítimo (negativo)."""
        legit_index = 1 - self.phishing_index
        if isinstance(self.classifier, LogisticRegression):
            weights = self.classifier.coef_[0]
            if self.phishing_index == 0:
                weights = -weights
            return weights, "Coeficientes de la Regresión Logística × valor TF-IDF del término"
        if isinstance(self.classifier, MultinomialNB):
            log_probs = self.classifier.feature_log_prob_
            weights = log_probs[self.phishing_index] - log_probs[legit_index]
            return weights, "Diferencia de log-probabilidades de Naive Bayes × valor TF-IDF del término"
        return np.zeros(len(self.feature_names)), "No disponible para este tipo de modelo"

    def predict(self, subject: str | None, body: str | None) -> Prediction:
        text = build_model_input(subject, body)
        phishing_probability = float(self.pipeline.predict_proba([text])[0][self.phishing_index])
        result = "phishing" if phishing_probability >= DECISION_THRESHOLD else "legitimo"
        risk = risk_level_for(phishing_probability)

        features = self.vectorizer.transform([text])
        contributions = features.data * self.term_weights[features.indices]
        order = np.argsort(contributions)
        terms = [
            {"term": str(self.feature_names[features.indices[i]]), "weight": round(float(contributions[i]), 4)}
            for i in order
        ]
        phishing_terms = [t for t in reversed(terms) if t["weight"] > 0][:TOP_TERMS]
        legitimate_terms = [t for t in terms if t["weight"] < 0][:TOP_TERMS]
        language = detect_language(text)
        reliable = is_supported(language)
        summary = self._summary(phishing_probability, result, risk, features.nnz)
        if not reliable:
            summary += (
                f" Atención: el correo parece estar en {LANGUAGE_NAMES[language]} y el modelo se entrenó con correos "
                "en inglés, por lo que este resultado es poco fiable."
            )

        return Prediction(
            result=result,
            phishing_probability=round(phishing_probability, 4),
            risk_level=risk,
            language=language,
            reliable=reliable,
            explanation={
                "summary": summary,
                "language": language,
                "reliable": reliable,
                "method": self.explanation_method,
                "phishing_terms": phishing_terms,
                "legitimate_terms": legitimate_terms,
                "recognized_terms": int(features.nnz),
                "decision_threshold": DECISION_THRESHOLD,
                "disclaimer": DISCLAIMER,
            },
        )

    def _summary(self, probability: float, result: str, risk: str, recognized: int) -> str:
        percent = f"{probability * 100:.1f} %".replace(".", ",")
        position = "por encima" if result == "phishing" else "por debajo"
        verdict = "phishing" if result == "phishing" else "legítimo"
        text = (
            f"El modelo {self.model_name} estima una probabilidad de phishing del {percent}, "
            f"{position} del umbral de decisión ({DECISION_THRESHOLD * 100:.0f} %), por lo que el "
            f"correo se clasifica como {verdict} con nivel de riesgo {risk}."
        )
        if recognized == 0:
            text += (
                " Ningún término del correo aparece en el vocabulario aprendido, así que la "
                "estimación se basa casi solo en la proporción de clases del entrenamiento y es poco fiable."
            )
        elif recognized < 5:
            text += (
                f" Solo {recognized} términos del correo están en el vocabulario del modelo; "
                "la estimación es poco fiable."
            )
        return text
