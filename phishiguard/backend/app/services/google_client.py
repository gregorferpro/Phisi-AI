"""
Cliente mínimo de Google OAuth 2.0 y de la Gmail API (solo biblioteca estándar).

Permisos solicitados:
    gmail.modify -> leer correos y añadirles etiquetas (perfil, listar, leer, crear y añadir etiqueta).
    gmail.send   -> enviar los correos que el usuario redacta en PhishiGuard.
    PhishiGuard nunca borra, archiva ni marca como leído ningún correo.

El "transporte" HTTP es inyectable para poder probar todo sin conectarse a Google.
"""

import base64
import hashlib
import json
import re
import secrets
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass

from app.config import Settings

AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"
REVOKE_URL = "https://oauth2.googleapis.com/revoke"
GMAIL_URL = "https://gmail.googleapis.com/gmail/v1/users/me"
USERINFO_URL = "https://openidconnect.googleapis.com/v1/userinfo"
GMAIL_SCOPE = "https://www.googleapis.com/auth/gmail.modify"
GMAIL_SEND_SCOPE = "https://www.googleapis.com/auth/gmail.send"
SCOPES = (GMAIL_SCOPE, GMAIL_SEND_SCOPE)
# Iniciar sesión con Google: solo nombre y correo (no requiere verificación de la app ni usuarios de prueba)
LOGIN_SCOPES = ("openid", "email", "profile")
STATE_TTL_SECONDS = 600

# (método, url, cabeceras, cuerpo) -> (código HTTP, cuerpo)
Transport = Callable[[str, str, dict, bytes | None], tuple[int, bytes]]


class GoogleApiError(RuntimeError):
    pass


class GoogleAuthExpiredError(GoogleApiError):
    """El usuario revocó el permiso o caducó (en modo de prueba, a los 7 días)."""


def urllib_transport(method: str, url: str, headers: dict, body: bytes | None) -> tuple[int, bytes]:
    request = urllib.request.Request(url, data=body, method=method, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as error:
        return error.code, error.read()
    except urllib.error.URLError as error:
        raise GoogleApiError(f"No se pudo conectar con Google ({type(error.reason).__name__}).")


def _json(body: bytes) -> dict:
    try:
        return json.loads(body or b"{}")
    except json.JSONDecodeError:
        return {}


def _forbidden_message(data: dict) -> str:
    """Traduce el 403 de la Gmail API a un mensaje con la causa concreta."""
    error = data.get("error") if isinstance(data.get("error"), dict) else {}
    reasons = {item.get("reason") for item in error.get("errors", []) if isinstance(item, dict)}
    reasons |= {d.get("reason") for d in error.get("details", []) if isinstance(d, dict)}
    text = str(error.get("message", ""))
    if reasons & {"accessNotConfigured", "SERVICE_DISABLED"} or "has not been used in project" in text or "is disabled" in text:
        project = re.search(r"project (\d+)", text)
        link = "https://console.cloud.google.com/apis/library/gmail.googleapis.com"
        if project:
            link += f"?project={project.group(1)}"
        return (
            "La Gmail API no está habilitada en su proyecto de Google Cloud. Ábrala en "
            f"{link} , pulse «Habilitar», espere 1-2 minutos y vuelva a intentarlo."
        )
    if reasons & {"insufficientPermissions", "ACCESS_TOKEN_SCOPE_INSUFFICIENT"}:
        return "No se concedió el permiso de Gmail. Vuelva a vincular y marque las casillas de Gmail en la ventana de Google."
    detail = f" Detalle de Google: {text[:200]}" if text else ""
    return f"Google denegó el acceso a Gmail (403).{detail}"


def new_pkce_pair() -> tuple[str, str]:
    verifier = secrets.token_urlsafe(64)
    challenge = base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).rstrip(b"=").decode()
    return verifier, challenge


@dataclass
class OAuthState:
    verifier: str
    purpose: str  # "login" (iniciar sesión) o "gmail" (vincular el Gmail de un usuario)
    user_id: int | None
    expires_at: float


class OAuthStateStore:
    """Estados de un solo uso (anti-CSRF) con su code_verifier PKCE; caducan a los 10 minutos."""

    def __init__(self):
        self._states: dict[str, OAuthState] = {}

    def create(self, purpose: str = "gmail", user_id: int | None = None) -> tuple[str, str]:
        now = time.time()
        self._states = {k: v for k, v in self._states.items() if v.expires_at > now}
        state = secrets.token_urlsafe(32)
        verifier, challenge = new_pkce_pair()
        self._states[state] = OAuthState(verifier, purpose, user_id, now + STATE_TTL_SECONDS)
        return state, challenge

    def consume(self, state: str | None) -> OAuthState | None:
        """Devuelve el estado si es válido; ya no se puede reutilizar."""
        if not state:
            return None
        entry = self._states.pop(state, None)
        if entry is None or entry.expires_at < time.time():
            return None
        return entry


class GoogleOAuth:
    def __init__(self, settings: Settings, transport: Transport):
        self.settings = settings
        self.transport = transport

    def authorization_url(self, state: str, code_challenge: str, login: bool = False) -> str:
        params = {
            "client_id": self.settings.google_client_id,
            "redirect_uri": self.settings.google_redirect_uri,
            "response_type": "code",
            "state": state,
            "code_challenge": code_challenge,
            "code_challenge_method": "S256",
        }
        if login:
            params.update({"scope": " ".join(LOGIN_SCOPES), "prompt": "select_account"})
        else:
            params.update({
                "scope": " ".join(SCOPES), "access_type": "offline", "prompt": "consent",
                "include_granted_scopes": "true",
            })
        return f"{AUTH_URL}?{urllib.parse.urlencode(params)}"

    def user_info(self, access_token: str) -> dict:
        status, raw = self.transport("GET", USERINFO_URL, {"Authorization": f"Bearer {access_token}"}, None)
        data = _json(raw)
        if status != 200 or not data.get("sub") or not data.get("email"):
            raise GoogleApiError("No se pudieron obtener los datos de la cuenta de Google.")
        if data.get("email_verified") is False:
            raise GoogleApiError("El correo de esa cuenta de Google no está verificado.")
        return data

    def _token_request(self, fields: dict) -> dict:
        body = urllib.parse.urlencode({
            "client_id": self.settings.google_client_id,
            "client_secret": self.settings.google_client_secret,
            **fields,
        }).encode()
        status, raw = self.transport(
            "POST", TOKEN_URL, {"Content-Type": "application/x-www-form-urlencoded"}, body
        )
        data = _json(raw)
        if status == 400 and data.get("error") == "invalid_grant":
            raise GoogleAuthExpiredError("El permiso de Google caducó o fue revocado.")
        if status != 200 or "access_token" not in data:
            raise GoogleApiError(f"Google rechazó la solicitud de token ({data.get('error', status)}).")
        return data

    def exchange_code(self, code: str, code_verifier: str) -> dict:
        return self._token_request({
            "code": code,
            "code_verifier": code_verifier,
            "grant_type": "authorization_code",
            "redirect_uri": self.settings.google_redirect_uri,
        })

    def verify_client_credentials(self) -> None:
        """
        Comprueba el ID y el secreto sin intervención del usuario: se canjea un código ficticio.
        Google responde 'invalid_client' si las credenciales son incorrectas e 'invalid_grant'
        (código no válido) si son correctas.
        """
        body = urllib.parse.urlencode({
            "client_id": self.settings.google_client_id,
            "client_secret": self.settings.google_client_secret,
            "code": "phishiguard-verificacion",
            "grant_type": "authorization_code",
            "redirect_uri": self.settings.google_redirect_uri,
        }).encode()
        status, raw = self.transport("POST", TOKEN_URL, {"Content-Type": "application/x-www-form-urlencoded"}, body)
        error = _json(raw).get("error")
        if error == "invalid_grant":
            return
        if error in {"invalid_client", "unauthorized_client"}:
            raise GoogleApiError("Google no reconoce ese ID de cliente o el secreto es incorrecto. Revise que los copió completos.")
        if error == "redirect_uri_mismatch":
            raise GoogleApiError(
                "La URI de redireccionamiento no coincide. En Google Cloud debe estar registrada exactamente: "
                f"{self.settings.google_redirect_uri}"
            )
        raise GoogleApiError(f"No se pudieron comprobar las credenciales ({error or status}).")

    def refresh_access_token(self, refresh_token: str) -> str:
        return self._token_request({"refresh_token": refresh_token, "grant_type": "refresh_token"})["access_token"]

    def revoke(self, token: str) -> None:
        try:
            self.transport(
                "POST", REVOKE_URL, {"Content-Type": "application/x-www-form-urlencoded"},
                urllib.parse.urlencode({"token": token}).encode(),
            )
        except GoogleApiError:
            pass  # si no hay conexión, la cuenta se desvincula igualmente en PhishiGuard


class GmailApi:
    def __init__(self, access_token: str, transport: Transport):
        self.access_token = access_token
        self.transport = transport

    def _call(self, method: str, path: str, payload: dict | None = None, params: dict | None = None) -> dict:
        url = f"{GMAIL_URL}{path}"
        if params:
            url += "?" + urllib.parse.urlencode(params)
        headers = {"Authorization": f"Bearer {self.access_token}"}
        body = None
        if payload is not None:
            headers["Content-Type"] = "application/json"
            body = json.dumps(payload).encode()
        status, raw = self.transport(method, url, headers, body)
        if status == 401:
            raise GoogleAuthExpiredError("El permiso de Google caducó o fue revocado.")
        if status == 403:
            raise GoogleApiError(_forbidden_message(_json(raw)))
        if status >= 400:
            raise GoogleApiError(f"La Gmail API respondió con el código {status}.")
        return _json(raw)

    def email_address(self) -> str:
        return self._call("GET", "/profile")["emailAddress"]

    def list_message_ids(self, query: str, max_results: int) -> list[str]:
        data = self._call("GET", "/messages", params={"q": query, "maxResults": max_results})
        return [message["id"] for message in data.get("messages", [])]

    def get_raw_message(self, message_id: str) -> bytes:
        raw = self._call("GET", f"/messages/{message_id}", params={"format": "raw"})["raw"]
        return base64.urlsafe_b64decode(raw + "=" * (-len(raw) % 4))

    def get_or_create_label(self, name: str) -> str:
        labels = {label["name"]: label["id"] for label in self._call("GET", "/labels").get("labels", [])}
        # Gmail muestra "A/B" anidada bajo "A": se crea primero la etiqueta padre si falta.
        parts = name.split("/")
        for depth in range(1, len(parts) + 1):
            current = "/".join(parts[:depth])
            if current not in labels:
                created = self._call("POST", "/labels", {
                    "name": current, "labelListVisibility": "labelShow", "messageListVisibility": "show",
                })
                labels[current] = created["id"]
        return labels[name]

    def add_label(self, message_id: str, label_id: str) -> None:
        self._call("POST", f"/messages/{message_id}/modify", {"addLabelIds": [label_id]})

    def send_raw(self, raw_message: bytes) -> str:
        encoded = base64.urlsafe_b64encode(raw_message).decode()
        return self._call("POST", "/messages/send", {"raw": encoded})["id"]
