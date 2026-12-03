"""Correos enviados desde PhishiGuard con el Gmail vinculado."""

from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from app.models.analysis import utc_now


class SentMessage(Base):
    __tablename__ = "sent_messages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int | None] = mapped_column(Integer, index=True)
    to_addresses: Mapped[str] = mapped_column(String(2000))
    subject: Mapped[str | None] = mapped_column(String(500))
    phishing_probability: Mapped[float] = mapped_column(Float)
    risk_level: Mapped[str] = mapped_column(String(10))
    # True si el modelo lo consideró phishing y el usuario confirmó enviarlo igualmente
    risk_acknowledged: Mapped[bool] = mapped_column(Boolean, default=False)
    gmail_message_id: Mapped[str] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=utc_now, index=True)
