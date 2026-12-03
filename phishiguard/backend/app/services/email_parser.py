"""
Extracción de remitente, asunto y cuerpo desde un correo completo pegado por el usuario.

El correo se trata como datos no confiables: no se siguen enlaces, no se procesan
adjuntos y el HTML se convierte a texto plano.
"""

import html
import re
from dataclasses import dataclass
from email import policy
from email.message import EmailMessage
from email.parser import BytesParser, Parser

_HTML_TAG = re.compile(r"<[^>]+>")
_SCRIPT_STYLE = re.compile(r"<(script|style)[^>]*>.*?</\1>", re.IGNORECASE | re.DOTALL)
_BLANK_LINES = re.compile(r"\n\s*\n\s*\n+")


@dataclass
class ParsedEmail:
    sender: str | None
    subject: str | None
    body: str


def html_to_text(value: str) -> str:
    value = _SCRIPT_STYLE.sub(" ", value)
    value = re.sub(r"<br\s*/?>|</p>|</div>", "\n", value, flags=re.IGNORECASE)
    value = html.unescape(_HTML_TAG.sub(" ", value))
    return _BLANK_LINES.sub("\n\n", value).strip()


def parse_raw_email(raw: str) -> ParsedEmail:
    return parse_raw_email_with_message(raw)[0]


def parse_raw_email_with_message(raw: str) -> tuple[ParsedEmail, EmailMessage | None]:
    message = Parser(policy=policy.default).parsestr(raw)
    has_headers = any(message.get(h) for h in ("From", "Subject", "To", "Date"))
    if not has_headers:
        return ParsedEmail(sender=None, subject=None, body=raw.strip()), None
    return parse_message(message), message


def parse_raw_bytes(raw: bytes) -> tuple[ParsedEmail, EmailMessage]:
    message = BytesParser(policy=policy.default).parsebytes(raw)
    return parse_message(message), message


def parse_message(message: EmailMessage) -> ParsedEmail:
    plain_parts, html_parts = [], []
    for part in message.walk() if message.is_multipart() else [message]:
        if part.is_multipart() or part.get_content_disposition() == "attachment":
            continue
        content_type = part.get_content_type()
        if content_type not in {"text/plain", "text/html"}:
            continue
        try:
            content = part.get_content()
        except (LookupError, UnicodeDecodeError, AssertionError):
            payload = part.get_payload(decode=True) or b""
            content = payload.decode("utf-8", errors="replace")
        (plain_parts if content_type == "text/plain" else html_parts).append(str(content))

    if plain_parts:
        body = "\n".join(plain_parts).strip()
    else:
        body = html_to_text("\n".join(html_parts))

    sender = str(message.get("From")) if message.get("From") else None
    subject = str(message.get("Subject")) if message.get("Subject") else None
    return ParsedEmail(sender=sender, subject=subject, body=body)
