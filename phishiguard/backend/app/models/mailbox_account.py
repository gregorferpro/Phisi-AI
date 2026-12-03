"""Cuenta de Gmail vinculada con «Continuar con Google» (como máximo una por usuario)."""

from datetime import datetime

from sqlalchemy import Boolean, DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from app.models.analysis import utc_now


class GmailAccount(Base):
    __tablename__ = "gmail_accounts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int | None] = mapped_column(Integer, index=True)
    email: Mapped[str] = mapped_column(String(320))
    # Token de actualización de OAuth cifrado con Fernet (clave SECRET_KEY o backend/.secret_key)
    encrypted_refresh_token: Mapped[str] = mapped_column(Text)
    # True si Google rechazó el token (permiso revocado o caducado): hay que volver a conectar
    needs_reauth: Mapped[bool] = mapped_column(Boolean, default=False)
    # Permisos concedidos por el usuario en la ventana de Google (separados por espacios)
    scopes: Mapped[str] = mapped_column(Text, default="", server_default="")
    linked_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now)
