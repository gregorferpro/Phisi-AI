import dataclasses

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.orm import Session

from app.config import Settings
from app.database import get_db
from app.dependencies import get_effective_settings, get_settings, require_admin, require_user
from app.models.user import User
from app.schemas.setup import GoogleCredentialsRequest, SetupStatus
from app.services.google_client import GoogleApiError, GoogleOAuth
from app.services.mailbox_account_service import get_account
from app.services.setup_service import (
    delete_google_credentials,
    google_credentials_source,
    mask_client_id,
    save_google_credentials,
)

router = APIRouter(prefix="/api/setup", tags=["Configuración inicial"])


def _status(base: Settings, current: Settings, db: Session, user: User) -> SetupStatus:
    return SetupStatus(
        google_configured=current.google_oauth_configured,
        source=google_credentials_source(base, db),
        client_id=mask_client_id(current.google_client_id),
        redirect_uri=current.google_redirect_uri,
        javascript_origin=current.frontend_url,
        gmail_linked=get_account(db, user.id) is not None,
        can_configure=user.is_admin,
    )


@router.get("/status", response_model=SetupStatus, summary="Estado de la configuración inicial")
def setup_status(
    base: Settings = Depends(get_settings),
    current: Settings = Depends(get_effective_settings),
    db: Session = Depends(get_db),
    user: User = Depends(require_user),
):
    return _status(base, current, db, user)


@router.post("/google", response_model=SetupStatus, summary="Comprobar y guardar las credenciales de Google")
def save_google(
    payload: GoogleCredentialsRequest,
    request: Request,
    base: Settings = Depends(get_settings),
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin),
):
    candidate = dataclasses.replace(base, google_client_id=payload.client_id, google_client_secret=payload.client_secret)
    try:
        GoogleOAuth(candidate, request.app.state.google_transport).verify_client_credentials()
    except GoogleApiError as error:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error))
    save_google_credentials(base, db, payload.client_id, payload.client_secret)
    return _status(base, candidate, db, admin)


@router.delete("/google", status_code=status.HTTP_204_NO_CONTENT, summary="Borrar las credenciales guardadas")
def delete_google(db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    delete_google_credentials(db)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
