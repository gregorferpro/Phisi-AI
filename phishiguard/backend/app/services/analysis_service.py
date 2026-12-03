"""Lógica de análisis de correos y gestión del historial."""

import json
import logging
import math
from email.message import EmailMessage

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.ml.predictor import PhishingPredictor
from app.models.analysis import Analysis
from app.schemas.analysis import MIN_BODY_CHARS, AnalyzeRequest
from app.services.email_parser import parse_raw_email_with_message
from app.services.provenance_service import Lookups, build_provenance

logger = logging.getLogger("phishiguard.analysis")

DISPLAY_LABELS = {"phishing": "PHISHING", "legitimo": "LEGÍTIMO"}


class InvalidEmailError(ValueError):
    pass


def analyze_email(
    db: Session,
    predictor: PhishingPredictor,
    request: AnalyzeRequest,
    store_body_default: bool,
    user_id: int,
    lookups: Lookups | None = None,
) -> Analysis:
    sender, subject, body = request.sender, request.subject, request.body
    message = None
    if request.raw_email:
        parsed, message = parse_raw_email_with_message(request.raw_email)
        sender = sender or parsed.sender
        subject = subject or parsed.subject
        body = parsed.body
        if len(body) < MIN_BODY_CHARS:
            raise InvalidEmailError(
                f"No se encontró un cuerpo de texto de al menos {MIN_BODY_CHARS} caracteres en el correo pegado."
            )

    store_body = store_body_default if request.store_body is None else request.store_body
    return save_analysis(
        db, predictor, sender, subject, body, store_body, user_id=user_id, message=message, lookups=lookups
    )


def save_analysis(
    db: Session,
    predictor: PhishingPredictor,
    sender: str | None,
    subject: str | None,
    body: str,
    store_body: bool,
    source: str = "manual",
    message_id: str | None = None,
    user_id: int | None = None,
    message: EmailMessage | None = None,
    lookups: Lookups | None = None,
) -> Analysis:
    """Ejecuta el modelo, analiza la procedencia del correo y guarda el resultado en el historial."""
    prediction = predictor.predict(subject, body)
    provenance = build_provenance(
        message, sender, body, lookups, model_phishing=prediction.result == "phishing", model_reliable=prediction.reliable
    )
    analysis = Analysis(
        user_id=user_id,
        sender=sender[:320] if sender else None,
        subject=subject[:500] if subject else None,
        body=body if store_body else None,
        body_stored=store_body,
        body_length=len(body),
        result=prediction.result,
        phishing_probability=prediction.phishing_probability,
        risk_level=prediction.risk_level,
        model_name=predictor.model_name,
        explanation=json.dumps(prediction.explanation, ensure_ascii=False),
        source=source,
        message_id=message_id,
        language=prediction.language,
        provenance=json.dumps(provenance, ensure_ascii=False),
    )
    db.add(analysis)
    db.commit()
    db.refresh(analysis)
    # Solo metadatos en el log: nunca el contenido del correo.
    logger.info("Análisis %s (%s): %s (p=%.3f)", analysis.id, source, analysis.result, analysis.phishing_probability)
    return analysis


def to_detail_dict(analysis: Analysis) -> dict:
    data = {column.name: getattr(analysis, column.name) for column in Analysis.__table__.columns}
    data["explanation"] = json.loads(analysis.explanation) if analysis.explanation else None
    data["provenance"] = json.loads(analysis.provenance) if analysis.provenance else None
    data["label"] = DISPLAY_LABELS[analysis.result]
    return data


def list_analyses(
    db: Session,
    page: int,
    page_size: int,
    search: str | None,
    result: str | None,
    risk_level: str | None,
    source: str | None = None,
    user_id: int | None = None,
) -> dict:
    query = select(Analysis).where(Analysis.user_id == user_id)
    if search:
        pattern = f"%{search.strip()}%"
        query = query.where(or_(
            Analysis.sender.ilike(pattern), Analysis.subject.ilike(pattern), Analysis.body.ilike(pattern)
        ))
    if result:
        query = query.where(Analysis.result == result)
    if risk_level:
        query = query.where(Analysis.risk_level == risk_level)
    if source:
        query = query.where(Analysis.source == source)

    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    items = db.scalars(
        query.order_by(Analysis.created_at.desc(), Analysis.id.desc())
        .offset((page - 1) * page_size).limit(page_size)
    ).all()
    return {
        "items": items, "total": total, "page": page, "page_size": page_size,
        "pages": math.ceil(total / page_size) if total else 0,
    }


def get_analysis(db: Session, analysis_id: int, user_id: int) -> Analysis | None:
    analysis = db.get(Analysis, analysis_id)
    return analysis if analysis is not None and analysis.user_id == user_id else None


def delete_analysis(db: Session, analysis_id: int, user_id: int) -> bool:
    analysis = get_analysis(db, analysis_id, user_id)
    if analysis is None:
        return False
    db.delete(analysis)
    db.commit()
    return True
