from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.config import Settings
from app.database import get_db
from app.dependencies import get_effective_settings, get_settings, require_user
from app.models.user import User
from app.schemas.auth import (
    AuthProviders,
    CurrentUser,
    GoogleStartResponse,
    LoginRequest,
    LoginResponse,
    RegisterRequest,
    UserOut,
)
from app.services.auth_service import LOCKOUT_SECONDS, create_token
from app.services.google_client import GoogleOAuth
from app.services.user_service import UserError, authenticate, register_user

router = APIRouter(prefix="/api/auth", tags=["Autenticación"])


def user_out(user: User) -> UserOut:
    return UserOut(
        id=user.id, name=user.name, email=user.email, is_admin=user.is_admin,
        has_password=bool(user.password_hash), google_linked=bool(user.google_sub),
    )


def session_for(user: User, settings: Settings) -> LoginResponse:
    token, expires_at = create_token(str(user.id), settings.secret_key, settings.session_hours)
    return LoginResponse(access_token=token, expires_at=expires_at, user=user_out(user))


def _client(request: Request) -> str:
    return request.client.host if request.client else "desconocido"


def _check_throttle(request: Request) -> None:
    if request.app.state.login_throttle.is_locked(_client(request)):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Demasiados intentos fallidos. Espere {LOCKOUT_SECONDS // 60} minutos e inténtelo de nuevo.",
        )


@router.get("/providers", response_model=AuthProviders, summary="Formas de iniciar sesión disponibles")
def providers(settings: Settings = Depends(get_effective_settings)):
    return AuthProviders(google=settings.google_oauth_configured)


@router.post("/login", response_model=LoginResponse, summary="Iniciar sesión con correo y contraseña")
def login(payload: LoginRequest, request: Request, settings: Settings = Depends(get_settings), db: Session = Depends(get_db)):
    _check_throttle(request)
    user = authenticate(db, settings, payload.username, payload.password)
    if user is None:
        request.app.state.login_throttle.register_failure(_client(request))
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Usuario o contraseña incorrectos.")
    request.app.state.login_throttle.reset(_client(request))
    return session_for(user, settings)


@router.post("/register", response_model=LoginResponse, status_code=status.HTTP_201_CREATED, summary="Crear una cuenta")
def register(payload: RegisterRequest, request: Request, settings: Settings = Depends(get_settings), db: Session = Depends(get_db)):
    _check_throttle(request)
    try:
        user = register_user(db, settings, payload.name, payload.email, payload.password)
    except UserError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error))
    return session_for(user, settings)


@router.post("/google/start", response_model=GoogleStartResponse, summary="URL para «Continuar con Google»")
def google_start(request: Request, settings: Settings = Depends(get_effective_settings)):
    if not settings.google_oauth_configured:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El inicio de sesión con Google aún no está configurado. Use su correo y contraseña.",
        )
    state, challenge = request.app.state.oauth_states.create(purpose="login")
    oauth = GoogleOAuth(settings, request.app.state.google_transport)
    return GoogleStartResponse(authorization_url=oauth.authorization_url(state, challenge, login=True))


@router.get("/me", response_model=CurrentUser, summary="Usuario de la sesión actual")
def me(user: User = Depends(require_user), settings: Settings = Depends(get_settings)):
    return CurrentUser(
        **user_out(user).model_dump(),
        default_credentials=user.is_admin and settings.admin_username == "admin" and settings.admin_password == "admin",
    )
