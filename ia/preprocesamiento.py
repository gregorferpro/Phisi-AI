"""
Preprocesamiento de texto para PhishGuard AI.

Transforma un mensaje "crudo" en un texto limpio y homogéneo
que luego será convertido a números con TF-IDF.

Pasos:
    1. Conversión a minúsculas.
    2. Eliminación de tildes (contraseña -> contrasena).
    3. Reemplazo de correos, URLs y números por palabras clave.
    4. Eliminación de signos de puntuación y caracteres especiales.
    5. Eliminación de palabras vacías (stopwords) muy comunes.
"""

import re
import unicodedata

# Detecta enlaces: http://..., https://..., www.... y dominios como bit.ly/abc
PATRON_URL = re.compile(
    r"(https?://\S+|www\.\S+|\b[a-z0-9-]+\.(?:com|net|org|info|xyz|ly|io|co|biz|top|online|site)(?:/\S*)?)",
    re.IGNORECASE,
)
PATRON_CORREO = re.compile(r"\b[\w.-]+@[\w-]+\.[\w.]+\b")
PATRON_NUMERO = re.compile(r"\d+")
PATRON_NO_LETRAS = re.compile(r"[^a-z\s]")

# Palabras muy frecuentes que no aportan significado para clasificar
PALABRAS_VACIAS = {
    "el", "la", "los", "las", "un", "una", "unos", "unas", "de", "del", "al",
    "a", "en", "y", "o", "que", "por", "para", "con", "se", "es", "lo", "le",
    "les", "me", "te", "mi", "ya", "como", "pero", "mas", "este", "esta",
    "estos", "estas", "ese", "esa", "hay", "son", "fue", "ha", "he",
}


def quitar_tildes(texto):
    """Elimina tildes y diacríticos: 'verificación' -> 'verificacion'."""
    texto_normalizado = unicodedata.normalize("NFKD", texto)
    return "".join(c for c in texto_normalizado if not unicodedata.combining(c))


def detectar_urls(texto):
    """Devuelve la lista de URLs encontradas en el texto original (sin contar correos)."""
    texto_sin_correos = PATRON_CORREO.sub(" ", texto)
    return [url.rstrip(".,;:!?)") for url in PATRON_URL.findall(texto_sin_correos)]


def normalizar(texto):
    """Minúsculas y sin tildes. Se usa también en el sistema de reglas."""
    return quitar_tildes(str(texto).lower())


def limpiar_texto(texto):
    """Aplica todo el preprocesamiento y devuelve el texto listo para TF-IDF."""
    texto = normalizar(texto)

    # Se reemplazan por una palabra clave para que el modelo aprenda
    # que "hay un enlace", sin depender del enlace concreto.
    texto = PATRON_CORREO.sub(" tokencorreo ", texto)
    texto = PATRON_URL.sub(" tokenurl ", texto)
    texto = PATRON_NUMERO.sub(" tokennumero ", texto)

    texto = PATRON_NO_LETRAS.sub(" ", texto)

    palabras = [
        palabra for palabra in texto.split()
        if palabra not in PALABRAS_VACIAS and len(palabra) > 1
    ]
    return " ".join(palabras)


if __name__ == "__main__":
    ejemplos = [
        "URGENTE: su cuenta será suspendida. Ingrese a http://banco-seguro.com para verificar sus datos.",
        "Reunión programada para mañana a las 10:00 en la sala 3.",
        "¡¡Ganaste un PREMIO!! Escribe a premios@ofertas.com o visita www.ganador.net",
    ]
    for ejemplo in ejemplos:
        print("Original :", ejemplo)
        print("Limpio   :", limpiar_texto(ejemplo))
        print("URLs     :", detectar_urls(ejemplo))
        print("-" * 60)
