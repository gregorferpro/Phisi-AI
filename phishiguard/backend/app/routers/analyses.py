from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import require_user
from app.models.user import User
from app.schemas.analysis import AnalysisDetail, PaginatedAnalyses
from app.services.analysis_service import delete_analysis, get_analysis, list_analyses, to_detail_dict

router = APIRouter(prefix="/api/analyses", tags=["Historial"])


@router.get("", response_model=PaginatedAnalyses, summary="Listado paginado del historial del usuario")
def list_history(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    search: str | None = Query(None, max_length=200, description="Texto en remitente, asunto o cuerpo"),
    result: Literal["phishing", "legitimo"] | None = Query(None),
    risk_level: Literal["bajo", "medio", "alto"] | None = Query(None),
    source: Literal["manual", "gmail"] | None = Query(None, description="Origen del análisis"),
    db: Session = Depends(get_db),
    user: User = Depends(require_user),
):
    return list_analyses(db, page, page_size, search, result, risk_level, source, user_id=user.id)


@router.get("/{analysis_id}", response_model=AnalysisDetail, summary="Detalle de un análisis")
def get_detail(analysis_id: int, db: Session = Depends(get_db), user: User = Depends(require_user)):
    analysis = get_analysis(db, analysis_id, user.id)
    if analysis is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Análisis no encontrado.")
    return to_detail_dict(analysis)


@router.delete("/{analysis_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Eliminar un análisis")
def delete(analysis_id: int, db: Session = Depends(get_db), user: User = Depends(require_user)):
    if not delete_analysis(db, analysis_id, user.id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Análisis no encontrado.")
    return Response(status_code=status.HTTP_204_NO_CONTENT)
