from pydantic import BaseModel, Field, field_validator

from app.services.setup_service import CLIENT_ID_PATTERN


class SetupStatus(BaseModel):
    google_configured: bool
    source: str | None = Field(description="'interfaz', 'env' o null")
    client_id: str | None = Field(description="ID de cliente enmascarado")
    redirect_uri: str
    javascript_origin: str
    gmail_linked: bool
    can_configure: bool = Field(False, description="El usuario actual es administrador")


class GoogleCredentialsRequest(BaseModel):
    client_id: str = Field(max_length=200)
    client_secret: str = Field(max_length=200)

    @field_validator("client_id")
    @classmethod
    def validate_client_id(cls, value: str) -> str:
        value = value.strip()
        if not CLIENT_ID_PATTERN.match(value):
            raise ValueError(
                "El ID de cliente debe terminar en .apps.googleusercontent.com (cópielo completo desde Google Cloud)."
            )
        return value

    @field_validator("client_secret")
    @classmethod
    def validate_client_secret(cls, value: str) -> str:
        value = value.strip()
        if len(value) < 10 or " " in value:
            raise ValueError("El secreto del cliente no parece válido (suele empezar por GOCSPX-).")
        return value
