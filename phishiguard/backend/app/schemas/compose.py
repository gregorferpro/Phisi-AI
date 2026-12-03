import re
from datetime import UTC, datetime

from pydantic import BaseModel, ConfigDict, Field, field_serializer, field_validator, model_validator

from app.schemas.analysis import Explanation

_ADDRESS = re.compile(r"^[\w.+-]+@[\w-]+(?:\.[\w-]+)+$")
MAX_RECIPIENTS = 20


def _parse_addresses(value: str | list[str] | None, field_name: str, required: bool) -> list[str]:
    if value is None:
        items = []
    elif isinstance(value, str):
        items = [part.strip() for part in re.split(r"[,;]", value)]
    else:
        items = [str(part).strip() for part in value]
    items = [item for item in items if item]
    unique = []
    for item in items:  # sin repetidos (sin distinguir mayúsculas)
        if item.lower() not in {u.lower() for u in unique}:
            unique.append(item)
    items = unique
    if required and not items:
        raise ValueError(f"Indique al menos un destinatario en «{field_name}».")
    if len(items) > MAX_RECIPIENTS:
        raise ValueError(f"Máximo {MAX_RECIPIENTS} direcciones en «{field_name}».")
    for item in items:
        if not _ADDRESS.match(item):
            raise ValueError(f"«{item}» no es una dirección de correo válida.")
    return items


class ComposeCheckRequest(BaseModel):
    subject: str = Field("", max_length=300)
    body: str = Field(min_length=1, max_length=50_000)

    @field_validator("subject")
    @classmethod
    def no_line_breaks(cls, value: str) -> str:
        if "\n" in value or "\r" in value:
            raise ValueError("El asunto no puede contener saltos de línea.")
        return value.strip()

    @field_validator("body")
    @classmethod
    def body_not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Escriba el mensaje.")
        return value


class ComposeSendRequest(ComposeCheckRequest):
    to: list[str]
    cc: list[str] = []
    acknowledge_risk: bool = Field(False, description="Confirmar el envío aunque el modelo lo considere phishing")

    @field_validator("to", mode="before")
    @classmethod
    def validate_to(cls, value):
        return _parse_addresses(value, "Para", required=True)

    @field_validator("cc", mode="before")
    @classmethod
    def validate_cc(cls, value):
        return _parse_addresses(value, "CC", required=False)

    @model_validator(mode="after")
    def remove_cc_already_in_to(self):
        to = {address.lower() for address in self.to}
        self.cc = [address for address in self.cc if address.lower() not in to]
        return self


class ComposeCheckResponse(BaseModel):
    result: str
    label: str
    phishing_probability: float
    risk_level: str
    explanation: Explanation
    language: str
    reliable: bool
    requires_confirmation: bool


class SentMessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    to_addresses: str
    subject: str | None
    phishing_probability: float
    risk_level: str
    risk_acknowledged: bool
    gmail_message_id: str
    created_at: datetime

    @field_serializer("created_at")
    def serialize_created_at(self, value: datetime) -> str:
        return (value if value.tzinfo else value.replace(tzinfo=UTC)).isoformat()
