"""
Sincronización del Gmail vinculado mediante la Gmail API.

Flujo de cada sincronización:
    1. Obtiene un token de acceso a partir del token de actualización guardado.
    2. Lista los correos de la bandeja de entrada de los últimos N días.
    3. Descarga cada correo (leerlo por la API no lo marca como leído).
    4. Omite los ya analizados (mismo Message-ID) y analiza el resto con el modelo.
    5. Si el modelo lo clasifica como phishing, le añade la etiqueta configurada.

No se abren enlaces, no se procesan adjuntos y nunca se borra, mueve ni envía ningún correo.
"""

import json
import logging
import threading
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.config import Settings
from app.ml.language import is_supported
from app.ml.predictor import PhishingPredictor
from app.models.analysis import Analysis
from app.schemas.analysis import MIN_BODY_CHARS
from app.services.analysis_service import save_analysis
from app.services.email_parser import parse_raw_bytes
from app.services.provenance_service import Lookups, build_provenance
from app.services.google_client import GmailApi, GoogleApiError, GoogleAuthExpiredError, GoogleOAuth, Transport
from app.services.mailbox_account_service import (
    StoredTokenError,
    decrypt_refresh_token,
    get_account,
    mark_needs_reauth,
)

logger = logging.getLogger("phishiguard.mailbox")

SOURCE = "gmail"
_sync_lock = threading.Lock()  # una sincronización a la vez (SQLite, prototipo)


class MailboxError(RuntimeError):
    pass


class MailboxNotLinkedError(MailboxError):
    pass


def mask_address(address: str | None) -> str | None:
    if not address or "@" not in address:
        return address
    user, domain = address.split("@", 1)
    return f"{user[:2]}{'*' * max(len(user) - 2, 1)}@{domain}"


def sync_mailbox(
    session_factory: sessionmaker[Session],
    predictor: PhishingPredictor,
    settings: Settings,
    transport: Transport,
    user_id: int,
    lookups: Lookups | None = None,
) -> dict:
    with session_factory() as db:
        account = get_account(db, user_id)
        if account is None:
            raise MailboxNotLinkedError("No hay una cuenta de Gmail vinculada. Pulse «Continuar con Google».")
        try:
            refresh_token = decrypt_refresh_token(settings, account)
        except StoredTokenError as error:
            raise MailboxError(str(error))

    if not _sync_lock.acquire(blocking=False):
        raise MailboxError("Ya hay una sincronización en curso.")

    started_at = datetime.now(UTC)
    summary = {"fetched": 0, "analyzed": 0, "skipped": 0, "phishing": 0, "labeled": 0, "unreliable": 0, "errors": []}
    try:
        try:
            access_token = GoogleOAuth(settings, transport).refresh_access_token(refresh_token)
            gmail = GmailApi(access_token, transport)
            message_ids = gmail.list_message_ids(
                f"in:inbox newer_than:{settings.mailbox_lookback_days}d", settings.mailbox_max_messages
            )
            summary["fetched"] = len(message_ids)
            label_id = None

            with session_factory() as db:
                for gmail_id in message_ids:
                    parsed, message = parse_raw_bytes(gmail.get_raw_message(gmail_id))
                    message_id = str(message.get("Message-ID") or "").strip()[:500] or f"gmail:{gmail_id}"
                    already = db.scalar(select(Analysis).where(Analysis.message_id == message_id, Analysis.user_id == user_id))
                    if already is not None and already.provenance is None:
                        # Análisis anterior al estudio de procedencia: se completa sin volver a clasificarlo.
                        already.provenance = json.dumps(build_provenance(
                            message, parsed.sender, parsed.body, lookups,
                            model_phishing=already.result == "phishing",
                            model_reliable=is_supported(already.language or "desconocido"),
                        ), ensure_ascii=False)
                        db.commit()
                    if already is not None or len(parsed.body) < MIN_BODY_CHARS:
                        summary["skipped"] += 1
                        continue

                    analysis = save_analysis(
                        db, predictor, parsed.sender, parsed.subject, parsed.body,
                        store_body=settings.store_email_body_default, source=SOURCE, message_id=message_id, user_id=user_id,
                        message=message, lookups=lookups,
                    )
                    summary["analyzed"] += 1
                    if not is_supported(analysis.language or "desconocido"):
                        # Idioma distinto del entrenamiento: resultado poco fiable, no se etiqueta en Gmail.
                        summary["unreliable"] += 1
                        continue
                    if analysis.result == "phishing":
                        summary["phishing"] += 1
                        if settings.mailbox_apply_label:
                            try:
                                label_id = label_id or gmail.get_or_create_label(settings.mailbox_label)
                                gmail.add_label(gmail_id, label_id)
                                summary["labeled"] += 1
                            except GoogleApiError:
                                summary["errors"].append(f"No se pudo etiquetar el análisis #{analysis.id}.")
        except GoogleAuthExpiredError:
            with session_factory() as db:
                mark_needs_reauth(db, user_id)
            raise MailboxError(
                "Google ya no permite el acceso (el permiso caducó o fue revocado). "
                "Pulse «Continuar con Google» para volver a conectar."
            )
        except GoogleApiError as error:
            raise MailboxError(str(error))
    finally:
        _sync_lock.release()

    logger.info(
        "Sincronización Gmail: %s descargados, %s analizados, %s omitidos, %s phishing, %s etiquetados",
        summary["fetched"], summary["analyzed"], summary["skipped"], summary["phishing"], summary["labeled"],
    )
    return {
        **summary,
        "started_at": started_at.isoformat(timespec="seconds"),
        "finished_at": datetime.now(UTC).isoformat(timespec="seconds"),
    }
