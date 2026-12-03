from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import require_user
from app.models.user import User
from app.schemas.stats import StatsResponse
from app.services.stats_service import compute_stats

router = APIRouter(prefix="/api", tags=["Estadísticas"])


@router.get("/stats", response_model=StatsResponse, summary="Estadísticas del historial")
def stats(
    days: int = Query(30, ge=1, le=365, description="Días incluidos en la serie temporal"),
    tz_offset: int = Query(0, ge=-840, le=840, description="Desfase horario del cliente (getTimezoneOffset)"),
    db: Session = Depends(get_db),
    user: User = Depends(require_user),
):
    return compute_stats(db, days, tz_offset, user.id)
