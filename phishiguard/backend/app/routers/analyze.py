from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.config import Settings
from app.database import get_db
from app.dependencies import get_predictor, get_settings, require_user
from app.ml.predictor import PhishingPredictor
from app.models.user import User
from app.schemas.analysis import AnalyzeRequest, AnalyzeResponse
from app.services.analysis_service import InvalidEmailError, analyze_email, to_detail_dict

router = APIRouter(prefix="/api", tags=["Análisis"])


@router.post(
    "/analyze",
    response_model=AnalyzeResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Analizar un correo con el modelo de IA y guardarlo en el historial",
)
def analyze(
    request: AnalyzeRequest,
    http_request: Request,
    db: Session = Depends(get_db),
    predictor: PhishingPredictor = Depends(get_predictor),
    settings: Settings = Depends(get_settings),
    user: User = Depends(require_user),
):
    try:
        analysis = analyze_email(
            db, predictor, request, settings.store_email_body_default, user.id, http_request.app.state.lookups
        )
    except InvalidEmailError as error:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(error))
    return to_detail_dict(analysis)
