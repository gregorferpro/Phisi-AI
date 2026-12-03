"""Tabla 'analyses': historial de correos analizados."""

from datetime import UTC, datetime

from sqlalchemy import Boolean, DateTime, Float, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


def utc_now() -> datetime:
    # SQLite no guarda zona horaria: se almacena siempre en UTC sin tzinfo.
    return datetime.now(UTC).replace(tzinfo=None)


class Analysis(Base):
    __tablename__ = "analyses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    # Cada usuario ve solo sus propios análisis
    user_id: Mapped[int | None] = mapped_column(Integer, index=True)
    sender: Mapped[str | None] = mapped_column(String(320))
    subject: Mapped[str | None] = mapped_column(String(500))
    body: Mapped[str | None] = mapped_column(Text)
    body_stored: Mapped[bool] = mapped_column(Boolean, default=True)
    body_length: Mapped[int] = mapped_column(Integer, default=0)
    result: Mapped[str] = mapped_column(String(20), index=True)
    phishing_probability: Mapped[float] = mapped_column(Float)
    risk_level: Mapped[str] = mapped_column(String(10), index=True)
    model_name: Mapped[str] = mapped_column(String(100))
    explanation: Mapped[str | None] = mapped_column(Text)
    # "manual" (formulario web) o "gmail" (Gmail vinculado con «Continuar con Google»)
    source: Mapped[str] = mapped_column(String(20), default="manual", server_default="manual", index=True)
    # Message-ID del correo importado, para no analizarlo dos veces
    message_id: Mapped[str | None] = mapped_column(String(500), index=True)
    # Idioma detectado; si no es inglés (idioma del entrenamiento) el resultado se marca como poco fiable
    language: Mapped[str | None] = mapped_column(String(15))
    # Procedencia y señales de estafa (JSON): remitente, autenticación, servidor de origen, enlaces…
    provenance: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now, index=True)
