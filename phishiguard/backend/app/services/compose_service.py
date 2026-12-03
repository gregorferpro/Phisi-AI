"""
Redacción y envío de correos con el Gmail vinculado.

Antes de enviar, el mensaje se analiza con el mismo modelo que los correos recibidos. Si el modelo lo
clasifica como phishing, el envío exige una confirmación explícita del usuario (acknowledge_risk).
"""

import logging
from email.message import EmailMessage
from email.utils import formatdate, make_msgid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import Settings
from app.ml.predictor import Prediction, PhishingPredictor
from app.models.sent_message import SentMessage
from app.services.analysis_service import DISPLAY_LABELS
from app.services.google_client import GMAIL_SEND_SCOPE, GmailApi, GoogleApiError, GoogleAuthExpiredError, GoogleOAuth, Transport
from app.services.mailbox_account_service import StoredTokenError, decrypt_refresh_token, get_account, mark_needs_reauth

logger = logging.getLogger("phishiguard.compose")


class ComposeError(RuntimeError):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.status_code = status_code


class RiskConfirmationRequired(ComposeError):
    def __init__(self, prediction: Prediction):
        super().__init__("El modelo considera que este mensaje parece phishing. Confirme si desea enviarlo igualmente.", 409)
        self.prediction = prediction


def check_message(predictor: PhishingPredictor, subject: str, body: str) -> dict:
    prediction = predictor.predict(subject, body)
    return {
        "result": prediction.result,
        "label": DISPLAY_LABELS[prediction.result],
        "phishing_probability": prediction.phishing_probability,
        "risk_level": prediction.risk_level,
        "explanation": prediction.explanation,
        "language": prediction.language,
        "reliable": prediction.reliable,
        # En otros idiomas el resultado no es fiable: se avisa, pero no se exige confirmación.
        "requires_confirmation": prediction.result == "phishing" and prediction.reliable,
    }


def build_message(sender: str, to: list[str], cc: list[str], subject: str, body: str) -> bytes:
    message = EmailMessage()
    message["From"] = sender
    message["To"] = ", ".join(to)
    if cc:
        message["Cc"] = ", ".join(cc)
    message["Subject"] = subject
    message["Date"] = formatdate(localtime=True)
    message["Message-ID"] = make_msgid(domain=sender.split("@")[-1])
    message.set_content(body)
    return message.as_bytes()


def send_message(
    db: Session,
    predictor: PhishingPredictor,
    settings: Settings,
    transport: Transport,
    to: list[str],
    cc: list[str],
    subject: str,
    body: str,
    acknowledge_risk: bool,
    user_id: int,
) -> SentMessage:
    account = get_account(db, user_id)
    if account is None:
        raise ComposeError("Vincule su Gmail con «Continuar con Google» para poder enviar correos.")
    if GMAIL_SEND_SCOPE not in (account.scopes or "").split():
        raise ComposeError(
            "Su Gmail se vinculó sin permiso para enviar correos. Vuelva a conectar con Google y marque la casilla de envío."
        )

    prediction = predictor.predict(subject, body)
    if prediction.result == "phishing" and prediction.reliable and not acknowledge_risk:
        raise RiskConfirmationRequired(prediction)

    try:
        refresh_token = decrypt_refresh_token(settings, account)
        access_token = GoogleOAuth(settings, transport).refresh_access_token(refresh_token)
        gmail_id = GmailApi(access_token, transport).send_raw(build_message(account.email, to, cc, subject, body))
    except StoredTokenError as error:
        raise ComposeError(str(error))
    except GoogleAuthExpiredError:
        mark_needs_reauth(db, user_id)
        raise ComposeError("Google ya no permite el acceso. Pulse «Continuar con Google» para volver a conectar.", 502)
    except GoogleApiError as error:
        raise ComposeError(str(error), 502)

    sent = SentMessage(
        user_id=user_id,
        to_addresses=", ".join(to + cc)[:2000],
        subject=subject[:500] or None,
        phishing_probability=prediction.phishing_probability,
        risk_level=prediction.risk_level,
        risk_acknowledged=prediction.result == "phishing" and prediction.reliable,
        gmail_message_id=gmail_id,
    )
    db.add(sent)
    db.commit()
    db.refresh(sent)
    # Sin destinatarios ni contenido en el log.
    logger.info("Correo enviado #%s (%s destinatarios, p=%.3f)", sent.id, len(to) + len(cc), prediction.phishing_probability)
    return sent


def list_sent(db: Session, user_id: int, limit: int = 10) -> list[SentMessage]:
    return list(db.scalars(select(SentMessage).where(SentMessage.user_id == user_id).order_by(SentMessage.created_at.desc(), SentMessage.id.desc()).limit(limit)))
