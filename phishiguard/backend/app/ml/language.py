"""
Detección sencilla del idioma de un correo (inglés / español / otro).

El modelo se entrenó con correos en inglés: con otros idiomas aprendió a asociar palabras comunes
(«por», «se», «este»…) con spam, por lo que sus resultados no son fiables. Este detector cuenta palabras
vacías muy frecuentes de cada idioma; es suficiente para avisar al usuario y no etiquetar en Gmail.
"""

import re

SUPPORTED_LANGUAGE = "en"
LANGUAGE_NAMES = {"en": "inglés", "es": "español", "otro": "otro idioma", "desconocido": "idioma no determinado"}

_ENGLISH = {
    "the", "and", "to", "of", "you", "your", "is", "in", "for", "this", "that", "it", "on", "with", "are",
    "be", "we", "have", "please", "from", "at", "will", "can", "our", "not", "or", "if", "has", "was",
    "an", "as", "by", "my", "do", "all", "account", "would", "there", "been", "they", "what",
}
_SPANISH = {
    "el", "la", "los", "las", "de", "del", "que", "y", "en", "un", "una", "por", "para", "con", "su",
    "sus", "es", "se", "no", "lo", "al", "como", "más", "pero", "este", "esta", "le", "te", "usted",
    "tu", "ha", "son", "ya", "si", "muy", "también", "aquí", "nuestro", "hola", "gracias", "saludos",
}
_WORD = re.compile(r"[a-záéíóúñü]+")
MIN_WORDS = 6


def detect_language(text: str | None) -> str:
    words = _WORD.findall((text or "").lower()[:20_000])
    if len(words) < MIN_WORDS:
        return "desconocido"
    english = sum(word in _ENGLISH for word in words)
    spanish = sum(word in _SPANISH for word in words)
    if max(english, spanish) / len(words) < 0.05:
        return "otro"
    return "en" if english >= spanish else "es"


def is_supported(language: str) -> bool:
    # Con muy poco texto no se puede decidir: se confía en el modelo.
    return language in {SUPPORTED_LANGUAGE, "desconocido"}
