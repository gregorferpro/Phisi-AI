import re
from datetime import UTC, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, computed_field, field_serializer, field_validator, model_validator

from app.ml.language import is_supported

MAX_BODY_CHARS = 50_000
MAX_RAW_EMAIL_CHARS = 200_000
MIN_BODY_CHARS = 10

_EMAIL_ADDRESS = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")

ResultLabel = Literal["phishing", "legitimo"]
RiskLevel = Literal["bajo", "medio", "alto"]


def _as_utc(value: datetime) -> str:
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)
    return value.isoformat()


class AnalyzeRequest(BaseModel):
    sender: str | None = Field(None, max_length=320, description="Dirección del remitente")
    subject: str | None = Field(None, max_length=500, description="Asunto del correo")
    body: str | None = Field(None, max_length=MAX_BODY_CHARS, description="Contenido del correo")
    raw_email: str | None = Field(
        None, max_length=MAX_RAW_EMAIL_CHARS,
        description="Correo completo con cabeceras (alternativa a sender/subject/body)",
    )
    store_body: bool | None = Field(
        None, description="Guardar el cuerpo completo en el historial (por defecto, según el servidor)"
    )

    @field_validator("sender", "subject", "body", "raw_email", mode="before")
    @classmethod
    def strip_text(cls, value):
        if isinstance(value, str):
            value = value.strip()
            return value or None
        return value

    @field_validator("sender")
    @classmethod
    def validate_sender(cls, value: str | None) -> str | None:
        if value is not None and not _EMAIL_ADDRESS.search(value):
            raise ValueError("La dirección del remitente no tiene un formato de correo válido.")
        return value

    @model_validator(mode="after")
    def require_content(self):
        if self.raw_email is None:
            if self.body is None:
                raise ValueError("Debe indicar el contenido del correo o pegar el correo completo.")
            if len(self.body) < MIN_BODY_CHARS:
                raise ValueError(f"El contenido del correo debe tener al menos {MIN_BODY_CHARS} caracteres.")
        return self


class Term(BaseModel):
    term: str
    weight: float


class Explanation(BaseModel):
    summary: str
    method: str
    phishing_terms: list[Term]
    legitimate_terms: list[Term]
    recognized_terms: int
    decision_threshold: float
    disclaimer: str
    language: str | None = None
    reliable: bool = True


class AnalysisSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    sender: str | None
    subject: str | None
    result: ResultLabel
    phishing_probability: float
    risk_level: RiskLevel
    body_stored: bool
    source: Literal["manual", "gmail"] = "manual"
    language: str | None = None
    created_at: datetime

    @computed_field
    @property
    def reliable(self) -> bool:
        """False si el correo no está en inglés (idioma de entrenamiento del modelo)."""
        return self.language is None or is_supported(self.language)

    @field_serializer("created_at")
    def serialize_created_at(self, value: datetime) -> str:
        return _as_utc(value)


class AnalysisDetail(AnalysisSummary):
    body: str | None
    body_length: int
    model_name: str
    explanation: Explanation | None
    provenance: dict | None = None


class AnalyzeResponse(AnalysisDetail):
    label: str = Field(description="Etiqueta para mostrar: PHISHING o LEGÍTIMO")


class PaginatedAnalyses(BaseModel):
    items: list[AnalysisSummary]
    total: int
    page: int
    page_size: int
    pages: int
