"""
Limpieza de texto compartida por el entrenamiento y la inferencia.

`clean_text` se usa como `preprocessor` del TfidfVectorizer dentro del Pipeline,
por lo que el modelo guardado aplica exactamente la misma transformación al
entrenar y al predecir.
"""

import html
import re

MAX_TEXT_CHARS = 20_000

_HTML_TAG = re.compile(r"<[^>]+>")
_URL = re.compile(r"(?:https?://|www\.)\S+", re.IGNORECASE)
_EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b")
_NUMBER = re.compile(r"\b\d+(?:[.,]\d+)*\b")
_NON_WORD = re.compile(r"[^a-z0-9áéíóúñü\s]")
_SPACES = re.compile(r"\s+")


def clean_text(text: object) -> str:
    """Normaliza un texto de correo para la vectorización TF-IDF."""
    if text is None:
        return ""
    value = str(text)[:MAX_TEXT_CHARS]
    value = html.unescape(value)
    value = _HTML_TAG.sub(" ", value)
    value = value.lower()
    value = _URL.sub(" urltoken ", value)
    value = _EMAIL.sub(" emailtoken ", value)
    value = _NUMBER.sub(" numtoken ", value)
    value = _NON_WORD.sub(" ", value)
    return _SPACES.sub(" ", value).strip()


def build_model_input(subject: str | None, body: str | None) -> str:
    """Texto que recibe el modelo: asunto + cuerpo (el dataset de entrenamiento no tiene remitente)."""
    parts = [part.strip() for part in (subject, body) if part and part.strip()]
    return "\n".join(parts)
