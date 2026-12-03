"""
Gestión de usuarios: registro con correo y contraseña, inicio de sesión con Google y administrador.

Las contraseñas se guardan con scrypt (sal aleatoria de 16 bytes). Nunca se guardan en texto plano.
"""

import base64
import hashlib
import hmac
import secrets

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.config import Settings
from app.models.analysis import Analysis
from app.models.mailbox_account import GmailAccount
from app.models.sent_message import SentMessage
from app.models.user import User

_SCRYPT = {"n": 2**14, "r": 8, "p": 1}


class UserError(ValueError):
    pass


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, dklen=32, **_SCRYPT)
    return f"scrypt${base64.b64encode(salt).decode()}${base64.b64encode(digest).decode()}"


def verify_password(password: str, stored: str | None) -> bool:
    if not stored or not stored.startswith("scrypt$"):
        return False
    _, salt_b64, digest_b64 = stored.split("$")
    digest = hashlib.scrypt(password.encode(), salt=base64.b64decode(salt_b64), dklen=32, **_SCRYPT)
    return hmac.compare_digest(digest, base64.b64decode(digest_b64))


def ensure_admin(db: Session, settings: Settings) -> User:
    """Crea el usuario administrador y le asigna los datos de versiones anteriores (sin usuario)."""
    admin = db.scalar(select(User).where(User.is_admin.is_(True)).order_by(User.id).limit(1))
    if admin is None:
        admin = User(email=settings.admin_username.lower(), name="Administrador", is_admin=True)
        db.add(admin)
        db.flush()
    elif admin.email != settings.admin_username.lower():
        admin.email = settings.admin_username.lower()
    for model in (Analysis, GmailAccount, SentMessage):
        db.execute(update(model).where(model.user_id.is_(None)).values(user_id=admin.id))
    db.commit()
    return admin


def get_user(db: Session, user_id: int) -> User | None:
    return db.get(User, user_id)


def register_user(db: Session, settings: Settings, name: str, email: str, password: str) -> User:
    email = email.strip().lower()
    if email == settings.admin_username.lower():
        raise UserError("Ese nombre de usuario está reservado.")
    if db.scalar(select(User.id).where(User.email == email)) is not None:
        raise UserError("Ya existe una cuenta con ese correo. Inicie sesión o use «Continuar con Google».")
    user = User(email=email, name=name.strip(), password_hash=hash_password(password))
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def authenticate(db: Session, settings: Settings, username: str, password: str) -> User | None:
    """Administrador (credenciales de .env) o cuenta registrada (correo + contraseña)."""
    username = username.strip().lower()
    expected_user = settings.admin_username.lower()
    if hmac.compare_digest(username.encode(), expected_user.encode()):
        if hmac.compare_digest(password.encode(), settings.admin_password.encode()):
            return ensure_admin(db, settings)
        return None
    user = db.scalar(select(User).where(User.email == username))
    if user is None:
        verify_password(password, hash_password("tiempo-constante"))  # evita revelar si el correo existe
        return None
    return user if verify_password(password, user.password_hash) else None


def login_with_google(db: Session, google_sub: str, email: str, name: str | None) -> User:
    """Busca la cuenta por su identificador de Google o por correo; si no existe, la crea."""
    email = email.strip().lower()
    user = db.scalar(select(User).where(User.google_sub == google_sub))
    if user is None:
        user = db.scalar(select(User).where(User.email == email, User.is_admin.is_(False)))
        if user is None:
            user = User(email=email, name=(name or email.split("@")[0])[:120])
            db.add(user)
        user.google_sub = google_sub
        db.commit()
        db.refresh(user)
    return user
