"""
Configuración inicial: credenciales de Google (ID y secreto del cliente OAuth) guardadas desde la interfaz.

El secreto se guarda cifrado con Fernet. Si se configuraron desde la interfaz, tienen prioridad sobre
GOOGLE_CLIENT_ID / GOOGLE_CLIENT_SECRET del archivo .env.
"""

import dataclasses
import re

from cryptography.fernet import Fernet, InvalidToken
from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.config import Settings
from app.models.app_setting import AppSetting

CLIENT_ID_KEY = "google_client_id"
CLIENT_SECRET_KEY = "google_client_secret"
CLIENT_ID_PATTERN = re.compile(r"^[\w-]+\.apps\.googleusercontent\.com$")


def _get(db: Session, key: str) -> str | None:
    setting = db.get(AppSetting, key)
    return setting.value if setting else None


def stored_google_credentials(settings: Settings, db: Session) -> tuple[str, str] | None:
    client_id, encrypted = _get(db, CLIENT_ID_KEY), _get(db, CLIENT_SECRET_KEY)
    if not client_id or not encrypted:
        return None
    try:
        return client_id, Fernet(settings.secret_key).decrypt(encrypted.encode()).decode()
    except InvalidToken:
        return None


def effective_settings(settings: Settings, db: Session) -> Settings:
    stored = stored_google_credentials(settings, db)
    if stored is None:
        return settings
    return dataclasses.replace(settings, google_client_id=stored[0], google_client_secret=stored[1])


def google_credentials_source(settings: Settings, db: Session) -> str | None:
    if stored_google_credentials(settings, db):
        return "interfaz"
    if settings.google_oauth_configured:
        return "env"
    return None


def save_google_credentials(settings: Settings, db: Session, client_id: str, client_secret: str) -> None:
    db.execute(delete(AppSetting).where(AppSetting.key.in_([CLIENT_ID_KEY, CLIENT_SECRET_KEY])))
    db.add(AppSetting(key=CLIENT_ID_KEY, value=client_id))
    db.add(AppSetting(key=CLIENT_SECRET_KEY, value=Fernet(settings.secret_key).encrypt(client_secret.encode()).decode()))
    db.commit()


def delete_google_credentials(db: Session) -> None:
    db.execute(delete(AppSetting).where(AppSetting.key.in_([CLIENT_ID_KEY, CLIENT_SECRET_KEY])))
    db.commit()


def mask_client_id(client_id: str | None) -> str | None:
    if not client_id:
        return None
    prefix = client_id.split(".apps.")[0]
    return f"{prefix[:8]}…{prefix[-4:]}.apps.googleusercontent.com" if len(prefix) > 14 else client_id
