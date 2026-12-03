import logging
import urllib.parse

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.config import Settings
from app.database import get_db
from app.dependencies import get_effective_settings, get_predictor, require_user
from app.ml.predictor import PhishingPredictor
from app.models.user import User
from app.schemas.mailbox import GoogleStartResponse, MailboxStatus, MailboxSyncResult
from app.services.auth_service import create_token
from app.services.google_client import GMAIL_SCOPE, GMAIL_SEND_SCOPE, GmailApi, GoogleApiError, GoogleOAuth, OAuthState
from app.services.mailbox_account_service import (
    StoredTokenError,
    decrypt_refresh_token,
    delete_account,
    get_account,
    save_account,
)
from app.services.mailbox_service import MailboxError, MailboxNotLinkedError, mask_address, sync_mailbox
from app.services.user_service import get_user, login_with_google

logger = logging.getLogger("phishiguard.mailbox")

# Requiere sesión (la dependencia se añade en main.py)
router = APIRouter(prefix="/api/mailbox", tags=["Gmail vinculado"])
# Pública: Google redirige aquí el navegador; se protege con el parámetro state de un solo uso
public_router = APIRouter(prefix="/api/mailbox", tags=["Gmail vinculado"])


def _status(request: Request, settings: Settings, db: Session, user: User) -> MailboxStatus:
    account = get_account(db, user.id)
    return MailboxStatus(
        google_configured=settings.google_oauth_configured,
        linked=account is not None,
        needs_reauth=bool(account and account.needs_reauth),
        can_send=bool(account and GMAIL_SEND_SCOPE in (account.scopes or "").split()),
        user=mask_address(account.email) if account else None,
        label=settings.mailbox_label,
        apply_label=settings.mailbox_apply_label,
        lookback_days=settings.mailbox_lookback_days,
        max_messages=settings.mailbox_max_messages,
        auto_sync_minutes=settings.mailbox_sync_interval_minutes,
        store_body=settings.store_email_body_default,
        last_sync=request.app.state.mailbox_last_sync.get(user.id),
        last_error=request.app.state.mailbox_last_error.get(user.id),
    )


def _reset_sync_state(request: Request, user_id: int) -> None:
    request.app.state.mailbox_last_sync.pop(user_id, None)
    request.app.state.mailbox_last_error.pop(user_id, None)


@router.get("/status", response_model=MailboxStatus, summary="Gmail vinculado del usuario y última sincronización")
def mailbox_status(
    request: Request,
    settings: Settings = Depends(get_effective_settings),
    db: Session = Depends(get_db),
    user: User = Depends(require_user),
):
    return _status(request, settings, db, user)


@router.post("/google/start", response_model=GoogleStartResponse, summary="URL de «Vincular Gmail»")
def google_start(
    request: Request, settings: Settings = Depends(get_effective_settings), user: User = Depends(require_user)
):
    if not settings.google_oauth_configured:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="La conexión con Google aún no está configurada. El administrador debe hacer la configuración inicial.",
        )
    state, challenge = request.app.state.oauth_states.create(purpose="gmail", user_id=user.id)
    oauth = GoogleOAuth(settings, request.app.state.google_transport)
    return GoogleStartResponse(authorization_url=oauth.authorization_url(state, challenge))


def _login_callback(request: Request, settings: Settings, db: Session, entry: OAuthState, code: str | None, error: str | None):
    def back_to_login(reason: str) -> RedirectResponse:
        return RedirectResponse(f"{settings.frontend_url}/login?{urllib.parse.urlencode({'error': reason})}")

    if error:
        return back_to_login("Se canceló el inicio de sesión con Google.")
    if not code:
        return back_to_login("Google no devolvió un código de autorización.")
    transport = request.app.state.google_transport
    try:
        oauth = GoogleOAuth(settings, transport)
        tokens = oauth.exchange_code(code, entry.verifier)
        profile = oauth.user_info(tokens["access_token"])
    except GoogleApiError as exc:
        logger.warning("Fallo al iniciar sesión con Google: %s", exc)
        return back_to_login(str(exc))

    user = login_with_google(db, profile["sub"], profile["email"], profile.get("name"))
    token, expires_at = create_token(str(user.id), settings.secret_key, settings.session_hours)
    logger.info("Inicio de sesión con Google: usuario %s", user.id)
    # El token va en el fragmento (#): el navegador no lo envía a ningún servidor ni queda en los registros.
    fragment = urllib.parse.urlencode({"token": token, "expires": expires_at})
    return RedirectResponse(f"{settings.frontend_url}/auth/google#{fragment}")


@public_router.get("/google/callback", include_in_schema=False)
def google_callback(
    request: Request,
    code: str | None = None,
    state: str | None = None,
    error: str | None = None,
    settings: Settings = Depends(get_effective_settings),
    db: Session = Depends(get_db),
):
    def back(result: str, reason: str | None = None) -> RedirectResponse:
        query = {"gmail": result, **({"motivo": reason} if reason else {})}
        return RedirectResponse(f"{settings.frontend_url}/configuracion?{urllib.parse.urlencode(query)}")

    entry = request.app.state.oauth_states.consume(state)
    if entry is None:
        return back("error", "La solicitud caducó o no es válida. Vuelva a intentarlo.")
    if entry.purpose == "login":
        return _login_callback(request, settings, db, entry, code, error)

    user = get_user(db, entry.user_id) if entry.user_id else None
    if user is None:
        return back("error", "La sesión ya no es válida. Inicie sesión e inténtelo de nuevo.")
    if error:
        return back("error", "Se canceló el permiso en la ventana de Google.")
    if not code:
        return back("error", "Google no devolvió un código de autorización.")

    transport = request.app.state.google_transport
    try:
        tokens = GoogleOAuth(settings, transport).exchange_code(code, entry.verifier)
        granted = tokens.get("scope", "").split()
        if GMAIL_SCOPE not in granted:
            return back("error", "No se concedió el permiso de Gmail. Marque la casilla de Gmail en la ventana de Google.")
        if not tokens.get("refresh_token"):
            return back(
                "error",
                "Google no entregó un permiso permanente. Quite PhishiGuard en myaccount.google.com/permissions "
                "y vuelva a intentarlo.",
            )
        email = GmailApi(tokens["access_token"], transport).email_address()
    except GoogleApiError as exc:
        logger.warning("Fallo al vincular Gmail: %s", exc)
        return back("error", str(exc))

    save_account(db, settings, user.id, email, tokens["refresh_token"], " ".join(granted))
    _reset_sync_state(request, user.id)
    logger.info("Gmail vinculado para el usuario %s: %s", user.id, mask_address(email))
    # El permiso de envío es opcional: sin él se puede analizar la bandeja, pero no enviar correos.
    return back("vinculado" if GMAIL_SEND_SCOPE in granted else "vinculado_sin_envio")


@router.delete("/account", status_code=status.HTTP_204_NO_CONTENT, summary="Desvincular Gmail y revocar el permiso")
def unlink_account(
    request: Request,
    settings: Settings = Depends(get_effective_settings),
    db: Session = Depends(get_db),
    user: User = Depends(require_user),
):
    account = delete_account(db, user.id)
    if account is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No hay una cuenta de Gmail vinculada.")
    try:
        GoogleOAuth(settings, request.app.state.google_transport).revoke(decrypt_refresh_token(settings, account))
    except StoredTokenError:
        pass
    _reset_sync_state(request, user.id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/sync", response_model=MailboxSyncResult, summary="Analizar ahora los correos recientes de Gmail")
def mailbox_sync(
    request: Request,
    settings: Settings = Depends(get_effective_settings),
    predictor: PhishingPredictor = Depends(get_predictor),
    user: User = Depends(require_user),
):
    try:
        result = sync_mailbox(
            request.app.state.session_factory, predictor, settings, request.app.state.google_transport, user.id,
            request.app.state.lookups,
        )
    except MailboxNotLinkedError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    except MailboxError as exc:
        request.app.state.mailbox_last_error[user.id] = str(exc)
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc))
    request.app.state.mailbox_last_sync[user.id] = result
    request.app.state.mailbox_last_error.pop(user.id, None)
    return result
