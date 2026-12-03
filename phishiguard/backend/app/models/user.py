"""Usuarios de PhishiGuard: administrador, cuentas registradas con correo y cuentas de Google."""

from datetime import datetime

from sqlalchemy import Boolean, DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from app.models.analysis import utc_now


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    # Correo en minúsculas (para el administrador, su nombre de usuario: «admin»)
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(120))
    # Hash scrypt; nulo si la cuenta solo usa Google (o es el administrador definido en .env)
    password_hash: Mapped[str | None] = mapped_column(String(300))
    # Identificador estable de la cuenta de Google («sub»)
    google_sub: Mapped[str | None] = mapped_column(String(100), unique=True, index=True)
    is_admin: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)
