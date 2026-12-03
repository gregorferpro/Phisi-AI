"""
Procedencia y señales de estafa de un correo (análisis forense complementario al modelo de IA).

Revisa:
    - remitente real, «Responder a» y «Return-Path» (y si no coinciden);
    - autenticación que hizo el servidor receptor (SPF, DKIM, DMARC en Authentication-Results);
    - servidor de origen (primera IP pública de las cabeceras Received) y su ubicación (ipwho.is);
    - antigüedad del dominio del remitente (RDAP);
    - enlaces del cuerpo: dominios distintos del remitente y dominios que imitan a marcas conocidas;
    - frases típicas de estafa (dinero, credenciales, urgencia, premios).

Solo se envían a servicios externos la IP del servidor y el dominio; nunca el contenido del correo.
"""

import ipaddress
import json
import logging
import re
import threading
import urllib.error
import urllib.parse
import urllib.request
from datetime import UTC, datetime
from email.message import EmailMessage
from email.utils import parseaddr

logger = logging.getLogger("phishiguard.provenance")

_URL = re.compile(r"(?:https?://|www\.)[^\s<>\"')\]]+", re.IGNORECASE)
_IP_IN_BRACKETS = re.compile(r"\[(\d{1,3}(?:\.\d{1,3}){3}|[0-9a-fA-F:]{3,})\]")
_IP_PLAIN = re.compile(r"\b(\d{1,3}(?:\.\d{1,3}){3})\b")
_RECEIVED_FROM = re.compile(r"^\s*from\s+(\S+)", re.IGNORECASE)

FREE_MAIL = {"gmail.com", "googlemail.com", "hotmail.com", "outlook.com", "live.com", "yahoo.com", "yahoo.es",
             "icloud.com", "aol.com", "proton.me", "protonmail.com", "gmx.com", "mail.com", "yandex.com"}
SECOND_LEVEL = {"com", "net", "org", "gob", "gov", "edu", "co", "ac", "mil"}
# Marcas suplantadas con frecuencia y sus dominios oficiales
BRANDS = {
    "paypal": {"paypal.com"}, "google": {"google.com", "gmail.com", "youtube.com", "googleusercontent.com"},
    "microsoft": {"microsoft.com", "outlook.com", "live.com", "office.com", "office365.com"},
    "apple": {"apple.com", "icloud.com"}, "amazon": {"amazon.com", "amazon.es", "amazonaws.com"},
    "netflix": {"netflix.com"}, "facebook": {"facebook.com", "facebookmail.com", "meta.com"},
    "instagram": {"instagram.com"}, "whatsapp": {"whatsapp.com"}, "dhl": {"dhl.com"},
    "bcp": {"bcp.com.bo", "viabcp.com"}, "yape": {"yape.com.bo", "yape.com.pe", "bcp.com.bo"},
    "mercadolibre": {"mercadolibre.com", "mercadolibre.com.bo", "mercadopago.com"},
    "binance": {"binance.com"}, "tigo": {"tigo.com.bo"}, "entel": {"entel.bo"},
}
_LEET = str.maketrans({"0": "o", "1": "l", "3": "e", "4": "a", "5": "s", "7": "t", "@": "a"})

SCAM_PHRASES = {
    "Pide dinero, pagos o transferencias": [
        r"\b(transfi[eé]r[ae]|deposit[ae]|env[ií]a(?:me|nos)? (?:dinero|plata)|pago pendiente|pague|gift ?card|"
        r"tarjeta de regalo|bitcoin|cripto|western union|wire transfer|send (?:me )?money|pay (?:now|the fee))",
    ],
    "Pide contraseñas, códigos o datos de tarjeta": [
        r"\b(contrase[nñ]a|password|c[oó]digo de verificaci[oó]n|verification code|pin\b|cvv|"
        r"n[uú]mero de (?:tu |su )?tarjeta|card number|credenciales|credentials)",
    ],
    "Mete prisa o amenaza con bloquear la cuenta": [
        r"\b(urgente|urgent|inmediatamente|immediately|24 horas|24 hours|ser[aá] (?:suspendida|bloqueada|cerrada)|"
        r"will be (?:suspended|closed|locked)|[uú]ltimo aviso|final notice)",
    ],
    "Promete premios, herencias o dinero fácil": [
        r"\b(ganaste|ganador|has ganado|premio|you(?:'ve| have)? won|winner|lottery|loter[ií]a|herencia|inheritance|"
        r"dinero f[aá]cil|easy money)",
    ],
}


def registrable_domain(domain: str | None) -> str | None:
    if not domain:
        return None
    parts = domain.lower().strip(".").split(".")
    if len(parts) >= 3 and parts[-2] in SECOND_LEVEL and len(parts[-1]) == 2:
        return ".".join(parts[-3:])
    return ".".join(parts[-2:]) if len(parts) >= 2 else domain.lower()


def _address(value: str | None) -> tuple[str | None, str | None, str | None]:
    """(nombre visible, dirección, dominio)."""
    if not value:
        return None, None, None
    name, address = parseaddr(str(value))
    address = address.strip().lower() or None
    domain = address.split("@", 1)[1] if address and "@" in address else None
    return (name.strip() or None), address, domain


def _is_public_ip(value: str) -> bool:
    try:
        ip = ipaddress.ip_address(value)
    except ValueError:
        return False
    return not (ip.is_private or ip.is_loopback or ip.is_reserved or ip.is_link_local or ip.is_multicast)


def parse_authentication(message: EmailMessage) -> dict | None:
    headers = [str(h) for h in (message.get_all("Authentication-Results") or [])]
    if not headers:
        return None
    header = next((h for h in headers if "mx.google.com" in h), headers[0])

    def result(mechanism: str) -> str | None:
        match = re.search(rf"\b{mechanism}=(\w+)", header, re.IGNORECASE)
        return match.group(1).lower() if match else None

    dkim_domain = re.search(r"header\.(?:i=@|d=)([\w.-]+)", header, re.IGNORECASE)
    spf_domain = re.search(r"smtp\.mailfrom=(?:[^@\s;]*@)?([\w.-]+)", header, re.IGNORECASE)
    return {
        "spf": result("spf"), "dkim": result("dkim"), "dmarc": result("dmarc"),
        "dkim_domain": dkim_domain.group(1).lower() if dkim_domain else None,
        "spf_domain": spf_domain.group(1).lower() if spf_domain else None,
    }


def origin_server(message: EmailMessage) -> dict | None:
    """Primera IP pública en las cabeceras Received (de arriba abajo): el servidor que entregó el correo."""
    for header in message.get_all("Received") or []:
        header = str(header)
        candidates = _IP_IN_BRACKETS.findall(header) or _IP_PLAIN.findall(header)
        for ip in candidates:
            if _is_public_ip(ip):
                host = _RECEIVED_FROM.match(header)
                return {"ip": ip, "host": host.group(1).strip("()[]") if host else None}
    originating = message.get("X-Originating-IP")
    if originating:
        ip = str(originating).strip("[] ")
        if _is_public_ip(ip):
            return {"ip": ip, "host": None}
    return None


def lookalike_brand(domain: str | None) -> str | None:
    """Marca que el dominio parece imitar (p. ej. paypa1-support.com → paypal), o None."""
    if not domain:
        return None
    domain = domain.lower()
    normalized = registrable_domain(domain).translate(_LEET).replace("-", "")
    for brand, official in BRANDS.items():
        if any(domain == d or domain.endswith("." + d) for d in official):
            return None
        if brand in normalized:
            return brand
    return None


def link_domains(body: str) -> list[str]:
    domains = []
    for url in _URL.findall(body or "")[:200]:
        url = url if "://" in url else "http://" + url
        host = urllib.parse.urlparse(url).hostname
        if host and host not in domains:
            domains.append(host.lower())
    return domains[:20]


class Lookups:
    """Consultas externas (ubicación de IP y antigüedad del dominio) con caché y tiempo límite."""

    def __init__(self, enabled: bool = True, timeout: float = 4.0, fetch=None):
        self.enabled = enabled
        self.timeout = timeout
        self._fetch = fetch or self._urllib_fetch
        self._cache: dict[str, dict | None] = {}
        self._lock = threading.Lock()

    def _urllib_fetch(self, url: str) -> dict | None:
        request = urllib.request.Request(url, headers={"User-Agent": "PhishiGuard/0.2", "Accept": "application/json"})
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                return json.loads(response.read() or b"{}")
        except (urllib.error.URLError, TimeoutError, ValueError, OSError):
            return None

    def _cached(self, key: str, url: str) -> dict | None:
        if not self.enabled:
            return None
        with self._lock:
            if key in self._cache:
                return self._cache[key]
        data = self._fetch(url)
        with self._lock:
            self._cache[key] = data
        return data

    def ip_location(self, ip: str) -> dict | None:
        data = self._cached(f"ip:{ip}", f"https://ipwho.is/{ip}")
        if not data or not data.get("success", True) or not data.get("country"):
            return None
        connection = data.get("connection") or {}
        return {
            "country": data.get("country"), "country_code": data.get("country_code"),
            "city": data.get("city"), "region": data.get("region"),
            "isp": connection.get("isp") or connection.get("org"),
        }

    def domain_age_days(self, domain: str) -> int | None:
        data = self._cached(f"rdap:{domain}", f"https://rdap.org/domain/{domain}")
        for event in (data or {}).get("events", []) or []:
            if event.get("eventAction") == "registration" and event.get("eventDate"):
                try:
                    registered = datetime.fromisoformat(event["eventDate"].replace("Z", "+00:00"))
                except ValueError:
                    return None
                return max((datetime.now(UTC) - registered).days, 0)
        return None


def _signal(severity: str, text: str) -> dict:
    return {"severity": severity, "text": text}


def build_provenance(
    message: EmailMessage | None, sender: str | None, body: str, lookups: Lookups | None, model_phishing: bool = False,
    model_reliable: bool = True,
) -> dict:
    name, address, domain = _address(message.get("From") if message is not None else sender)
    _, reply_address, reply_domain = _address(message.get("Reply-To")) if message is not None else (None, None, None)
    _, return_address, return_domain = _address(message.get("Return-Path")) if message is not None else (None, None, None)
    auth = parse_authentication(message) if message is not None else None
    server = origin_server(message) if message is not None else None
    sender_root = registrable_domain(domain)

    if server and lookups:
        server["location"] = lookups.ip_location(server["ip"])
    domain_age = lookups.domain_age_days(sender_root) if (lookups and sender_root and sender_root not in FREE_MAIL) else None

    links = []
    for host in link_domains(body):
        root = registrable_domain(host)
        links.append({"domain": host, "same_as_sender": bool(sender_root and root == sender_root),
                      "imitates": lookalike_brand(host)})

    signals, positives = [], []
    if auth:
        passed = [m.upper() for m in ("spf", "dkim", "dmarc") if auth.get(m) == "pass"]
        failed = [m.upper() for m in ("spf", "dkim", "dmarc") if auth.get(m) in {"fail", "softfail", "permerror"}]
        aligned = sender_root and (registrable_domain(auth.get("dkim_domain")) == sender_root
                                   or registrable_domain(auth.get("spf_domain")) == sender_root)
        if auth.get("dmarc") == "pass" or (len(passed) >= 2 and aligned):
            positives.append(f"Gmail verificó que el correo viene realmente de {sender_root} ({', '.join(passed)} correctos).")
        if failed:
            signals.append(_signal("alta", f"La verificación del remitente falló ({', '.join(failed)}): puede estar suplantado."))
        elif not passed:
            signals.append(_signal("media", "El remitente no pudo verificarse (sin SPF, DKIM ni DMARC válidos)."))

    imitated = lookalike_brand(domain)
    if imitated:
        signals.append(_signal("alta", f"El dominio del remitente ({domain}) parece imitar a «{imitated}» sin ser oficial."))
    if reply_domain and sender_root and registrable_domain(reply_domain) != sender_root:
        severity = "alta" if reply_domain in FREE_MAIL and sender_root not in FREE_MAIL else "media"
        signals.append(_signal(severity, f"Las respuestas irían a otra dirección ({reply_address}), no al remitente."))
    if return_domain and sender_root and registrable_domain(return_domain) != sender_root and not (auth and auth.get("dmarc") == "pass"):
        signals.append(_signal("baja", f"El servidor de envío usa otra dirección de retorno ({return_domain})."))
    if domain_age is not None and domain_age < 180:
        signals.append(_signal("alta", f"El dominio {sender_root} se registró hace solo {domain_age} días."))
    for link in links:
        if link["imitates"]:
            signals.append(_signal("alta", f"Un enlace lleva a {link['domain']}, que imita a «{link['imitates']}»."))
    foreign = [link["domain"] for link in links if not link["same_as_sender"] and not link["imitates"]]
    if foreign and not positives:
        signals.append(_signal("baja", f"Contiene enlaces a otros dominios: {', '.join(foreign[:3])}."))

    lowered = (body or "").lower()
    for label, patterns in SCAM_PHRASES.items():
        if any(re.search(pattern, lowered) for pattern in patterns):
            signals.append(_signal("media", label + "."))

    high = sum(s["severity"] == "alta" for s in signals)
    medium = sum(s["severity"] == "media" for s in signals)
    model_flag = model_phishing and model_reliable
    if high or (medium >= 2 and not positives) or (model_flag and medium >= 1):
        verdict, verdict_text = "probable_estafa", "Probable estafa"
    elif medium or model_flag:
        verdict = "sospechoso"
        verdict_text = (
            "Remitente verificado, pero la IA considera sospechoso el contenido"
            if positives and not medium else "Sospechoso: revíselo con cuidado"
        )
    elif positives:
        verdict, verdict_text = "verificado", "Remitente verificado y sin señales de estafa"
    else:
        verdict, verdict_text = "sin_senales", "No se encontraron señales de estafa"

    return {
        "verdict": verdict,
        "verdict_text": verdict_text,
        "sender": {"name": name, "address": address, "domain": domain, "domain_age_days": domain_age},
        "reply_to": reply_address,
        "return_path": return_address,
        "authentication": auth,
        "origin": server,
        "links": links,
        "signals": signals,
        "positives": positives,
        "headers_available": message is not None,
        "external_lookups": bool(lookups and lookups.enabled),
    }
