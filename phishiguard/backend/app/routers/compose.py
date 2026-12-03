from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.config import Settings
from app.database import get_db
from app.dependencies import get_effective_settings, get_predictor, require_user
from app.ml.predictor import PhishingPredictor
from app.models.user import User
from app.schemas.compose import ComposeCheckRequest, ComposeCheckResponse, ComposeSendRequest, SentMessageOut
from app.services.compose_service import ComposeError, RiskConfirmationRequired, check_message, list_sent, send_message

router = APIRouter(prefix="/api/compose", tags=["Redactar y enviar"])


@router.post("/check", response_model=ComposeCheckResponse, summary="Analizar con la IA un correo antes de enviarlo")
def check(payload: ComposeCheckRequest, predictor: PhishingPredictor = Depends(get_predictor)):
    return check_message(predictor, payload.subject, payload.body)


@router.post(
    "/send",
    response_model=SentMessageOut,
    status_code=status.HTTP_201_CREATED,
    summary="Enviar un correo con el Gmail vinculado (requiere confirmación si parece phishing)",
)
def send(
    payload: ComposeSendRequest,
    request: Request,
    predictor: PhishingPredictor = Depends(get_predictor),
    settings: Settings = Depends(get_effective_settings),
    db: Session = Depends(get_db),
    user: User = Depends(require_user),
):
    try:
        return send_message(
            db, predictor, settings, request.app.state.google_transport,
            payload.to, payload.cc, payload.subject, payload.body, payload.acknowledge_risk, user.id,
        )
    except RiskConfirmationRequired as error:
        return JSONResponse(
            status_code=status.HTTP_409_CONFLICT,
            content={"detail": str(error), "check": check_message(predictor, payload.subject, payload.body)},
        )
    except ComposeError as error:
        raise HTTPException(status_code=error.status_code, detail=str(error))


@router.get("/sent", response_model=list[SentMessageOut], summary="Últimos correos enviados desde PhishiGuard")
def sent(limit: int = Query(10, ge=1, le=50), db: Session = Depends(get_db), user: User = Depends(require_user)):
    return list_sent(db, user.id, limit)
