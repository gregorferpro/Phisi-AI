"""Configuración de la aplicación a partir de variables de entorno (archivo .env opcional)."""

import os
from dataclasses import dataclass, field
from pathlib import Path

from cryptography.fernet import Fernet
from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent
SECRET_KEY_FILE = BACKEND_DIR / ".secret_key"
load_dotenv(BACKEND_DIR / ".env")


def load_or_create_secret_key() -> bytes:
    """SECRET_KEY del entorno o, si no existe, una clave aleatoria persistida en backend/.secret_key."""
    from_env = os.getenv("SECRET_KEY")
    if from_env:
        return from_env.strip().encode()
    if SECRET_KEY_FILE.exists():
        return SECRET_KEY_FILE.read_bytes().strip()
    key = Fernet.generate_key()
    SECRET_KEY_FILE.write_bytes(key)
    return key


def _env_bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "si", "sí", "on"}


def _env_list(name: str, default: list[str]) -> list[str]:
    value = os.getenv(name)
    if not value:
        return default
    return [item.strip() for item in value.split(",") if item.strip()]


def _resolve_path(value: str) -> Path:
    path = Path(value)
    return path if path.is_absolute() else (BACKEND_DIR / path).resolve()


@dataclass(frozen=True)
class Settings:
    database_url: str = f"sqlite:///{(BACKEND_DIR / 'phishiguard.db').as_posix()}"
    model_dir: Path = BACKEND_DIR / "trained_models"
    cors_origins: list[str] = field(
        default_factory=lambda: ["http://localhost:5173", "http://127.0.0.1:5173"]
    )
    store_email_body_default: bool = True
    log_level: str = "INFO"

    # Acceso a la aplicación (un único administrador)
    admin_username: str = "admin"
    admin_password: str = field(default="admin", repr=False)
    session_hours: int = 8
    # Clave Fernet: firma las sesiones y cifra el token de Google guardado
    secret_key: bytes = field(default_factory=lambda: Fernet.generate_key(), repr=False)

    # Vinculación de Gmail con «Continuar con Google» (OAuth 2.0). Credenciales de Google Cloud.
    google_client_id: str | None = None
    google_client_secret: str | None = field(default=None, repr=False)
    google_redirect_uri: str = "http://localhost:8000/api/mailbox/google/callback"
    frontend_url: str = "http://localhost:5173"
    mailbox_label: str = "PhishiGuard/Sospechoso"
    mailbox_apply_label: bool = True
    mailbox_lookback_days: int = 7
    mailbox_max_messages: int = 25
    mailbox_sync_interval_minutes: int = 5
    # Consultar ubicación de la IP de origen (ipwho.is) y antigüedad del dominio (RDAP)
    external_lookups: bool = True

    @property
    def google_oauth_configured(self) -> bool:
        return bool(self.google_client_id and self.google_client_secret)


def _env_int(name: str, default: int) -> int:
    value = os.getenv(name)
    return int(value) if value and value.strip().isdigit() else default


def load_settings() -> Settings:
    defaults = Settings()
    database_url = os.getenv("DATABASE_URL", defaults.database_url)
    if database_url.startswith("sqlite:///") and not database_url.startswith("sqlite:////"):
        relative = database_url.removeprefix("sqlite:///")
        if not Path(relative).is_absolute():
            database_url = f"sqlite:///{_resolve_path(relative).as_posix()}"

    return Settings(
        database_url=database_url,
        model_dir=_resolve_path(os.getenv("MODEL_DIR", str(defaults.model_dir))),
        cors_origins=_env_list("CORS_ORIGINS", defaults.cors_origins),
        store_email_body_default=_env_bool("STORE_EMAIL_BODY", defaults.store_email_body_default),
        log_level=os.getenv("LOG_LEVEL", defaults.log_level).upper(),
        admin_username=os.getenv("ADMIN_USERNAME", defaults.admin_username),
        admin_password=os.getenv("ADMIN_PASSWORD", defaults.admin_password),
        session_hours=_env_int("SESSION_HOURS", defaults.session_hours),
        secret_key=load_or_create_secret_key(),
        google_client_id=(os.getenv("GOOGLE_CLIENT_ID") or "").strip() or None,
        google_client_secret=(os.getenv("GOOGLE_CLIENT_SECRET") or "").strip() or None,
        google_redirect_uri=os.getenv("GOOGLE_REDIRECT_URI", defaults.google_redirect_uri),
        frontend_url=os.getenv("FRONTEND_URL", defaults.frontend_url).rstrip("/"),
        mailbox_label=os.getenv("MAILBOX_LABEL", defaults.mailbox_label),
        mailbox_apply_label=_env_bool("MAILBOX_APPLY_LABEL", defaults.mailbox_apply_label),
        mailbox_lookback_days=_env_int("MAILBOX_LOOKBACK_DAYS", defaults.mailbox_lookback_days),
        mailbox_max_messages=_env_int("MAILBOX_MAX_MESSAGES", defaults.mailbox_max_messages),
        mailbox_sync_interval_minutes=_env_int(
            "MAILBOX_SYNC_INTERVAL_MINUTES", defaults.mailbox_sync_interval_minutes
        ),
        external_lookups=_env_bool("EXTERNAL_LOOKUPS", defaults.external_lookups),
    )
