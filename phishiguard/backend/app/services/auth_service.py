"""
Autenticación del administrador con tokens firmados (HMAC-SHA256) y caducidad.

Formato del token: base64url(JSON {"sub", "exp"}) + "." + base64url(firma).
"""

import base64
import hashlib
import hmac
import json
import time
from collections import defaultdict, deque

MAX_FAILED_ATTEMPTS = 5
LOCKOUT_SECONDS = 300


def _b64encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def _b64decode(value: str) -> bytes:
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


def _sign(body: str, secret: bytes) -> str:
    return _b64encode(hmac.new(secret, body.encode(), hashlib.sha256).digest())


def create_token(username: str, secret: bytes, hours: int) -> tuple[str, int]:
    expires_at = int(time.time()) + hours * 3600
    body = _b64encode(json.dumps({"sub": username, "exp": expires_at}).encode())
    return f"{body}.{_sign(body, secret)}", expires_at


def verify_token(token: str, secret: bytes) -> str | None:
    """Devuelve el usuario si la firma es válida y el token no ha caducado."""
    try:
        body, signature = token.split(".", 1)
        if not hmac.compare_digest(signature, _sign(body, secret)):
            return None
        payload = json.loads(_b64decode(body))
    except (ValueError, json.JSONDecodeError):
        return None
    if int(payload.get("exp", 0)) < time.time():
        return None
    return payload.get("sub")


def check_credentials(username: str, password: str, expected_user: str, expected_password: str) -> bool:
    user_ok = hmac.compare_digest(username.encode(), expected_user.encode())
    password_ok = hmac.compare_digest(password.encode(), expected_password.encode())
    return user_ok and password_ok


class LoginThrottle:
    """Bloquea temporalmente un cliente tras varios intentos fallidos seguidos."""

    def __init__(self):
        self._failures: dict[str, deque] = defaultdict(deque)

    def _recent(self, client: str) -> deque:
        failures = self._failures[client]
        while failures and failures[0] < time.time() - LOCKOUT_SECONDS:
            failures.popleft()
        return failures

    def is_locked(self, client: str) -> bool:
        return len(self._recent(client)) >= MAX_FAILED_ATTEMPTS

    def register_failure(self, client: str) -> None:
        self._recent(client).append(time.time())

    def reset(self, client: str) -> None:
        self._failures.pop(client, None)
