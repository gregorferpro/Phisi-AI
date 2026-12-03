from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app import __version__
from app.config import Settings
from app.database import get_db
from app.dependencies import get_model_state, get_settings
from app.schemas.system import HealthResponse
from app.services.model_service import ModelState

router = APIRouter(prefix="/api", tags=["Sistema"])


@router.get("/health", response_model=HealthResponse, summary="Estado del servicio")
def health(
    db: Session = Depends(get_db),
    model_state: ModelState = Depends(get_model_state),
    settings: Settings = Depends(get_settings),
):
    try:
        db.execute(text("SELECT 1"))
        database = "ok"
    except Exception:
        database = "error"
    return HealthResponse(
        status="ok" if database == "ok" else "degraded",
        version=__version__,
        database=database,
        model_loaded=model_state.loaded,
        model_name=model_state.predictor.model_name if model_state.predictor else None,
        model_error=model_state.error,
        store_email_body_default=settings.store_email_body_default,
    )
