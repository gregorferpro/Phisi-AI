from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.config import Settings
from app.database import get_db
from app.ml.predictor import PhishingPredictor
from app.models.user import User
from app.services.auth_service import verify_token
from app.services.model_service import ModelState
from app.services.setup_service import effective_settings
from app.services.user_service import get_user

bearer_scheme = HTTPBearer(auto_error=False, description="Token obtenido al iniciar sesión")


def require_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    subject = verify_token(credentials.credentials, request.app.state.settings.secret_key) if credentials else None
    user = get_user(db, int(subject)) if subject and subject.isdigit() else None
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Sesión no válida o caducada. Inicie sesión de nuevo.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


def require_admin(user: User = Depends(require_user)) -> User:
    if not user.is_admin:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Solo el administrador puede hacer esto.")
    return user


def get_settings(request: Request) -> Settings:
    return request.app.state.settings


def get_effective_settings(request: Request, db: Session = Depends(get_db)) -> Settings:
    """Settings con las credenciales de Google guardadas desde la interfaz, si las hay."""
    return effective_settings(request.app.state.settings, db)


def get_model_state(request: Request) -> ModelState:
    return request.app.state.model_state


def get_predictor(request: Request) -> PhishingPredictor:
    state: ModelState = request.app.state.model_state
    if state.predictor is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"El modelo de IA no está disponible. {state.error or ''}".strip(),
        )
    return state.predictor
