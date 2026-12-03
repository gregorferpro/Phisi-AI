import re

from pydantic import BaseModel, Field, field_validator

_EMAIL = re.compile(r"^[\w.+-]+@[\w-]+(?:\.[\w-]+)+$")


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=320, description="Correo (o «admin» para el administrador)")
    password: str = Field(min_length=1, max_length=200)


class RegisterRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    email: str = Field(max_length=320)
    password: str = Field(max_length=200)

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Escriba su nombre.")
        return value

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        value = value.strip().lower()
        if not _EMAIL.match(value):
            raise ValueError("Escriba un correo válido, por ejemplo nombre@gmail.com.")
        return value

    @field_validator("password")
    @classmethod
    def validate_password(cls, value: str) -> str:
        if len(value) < 8:
            raise ValueError("La contraseña debe tener al menos 8 caracteres.")
        return value


class UserOut(BaseModel):
    id: int
    name: str
    email: str
    is_admin: bool
    has_password: bool
    google_linked: bool


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_at: int
    user: UserOut


class CurrentUser(UserOut):
    default_credentials: bool


class AuthProviders(BaseModel):
    google: bool = Field(description="Se puede iniciar sesión con Google (credenciales configuradas)")
    registration: bool = True


class GoogleStartResponse(BaseModel):
    authorization_url: str
