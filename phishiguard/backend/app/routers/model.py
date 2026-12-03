from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse

from app.dependencies import get_model_state
from app.ml.model_store import (
    CONFUSION_MATRIX_FILENAME,
    METADATA_FILENAME,
    METRICS_FILENAME,
    TRAINING_REPORT_FILENAME,
    read_json,
)
from app.ml.predictor import DECISION_THRESHOLD, RISK_THRESHOLDS
from app.schemas.system import ModelInfoResponse, ModelMetricsResponse
from app.services.model_service import ModelState

router = APIRouter(prefix="/api/model", tags=["Modelo de IA"])


@router.get("/info", response_model=ModelInfoResponse, summary="Información del modelo cargado")
def model_info(model_state: ModelState = Depends(get_model_state)):
    metadata = model_state.predictor.metadata if model_state.predictor else read_json(
        model_state.model_dir / METADATA_FILENAME
    )
    return ModelInfoResponse(
        loaded=model_state.loaded,
        error=model_state.error,
        metadata=metadata,
        decision_threshold=DECISION_THRESHOLD,
        risk_thresholds=RISK_THRESHOLDS,
    )


@router.get("/metrics", response_model=ModelMetricsResponse, summary="Métricas reales de evaluación")
def model_metrics(model_state: ModelState = Depends(get_model_state)):
    evaluation = read_json(model_state.model_dir / METRICS_FILENAME)
    if evaluation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No hay métricas. Ejecute 'python -m scripts.train_model' en la carpeta backend.",
        )
    training = read_json(model_state.model_dir / TRAINING_REPORT_FILENAME)
    metadata = read_json(model_state.model_dir / METADATA_FILENAME) or {}
    return ModelMetricsResponse(evaluation=evaluation, training=training, dataset=metadata.get("dataset"))


@router.get("/confusion-matrix.png", summary="Matriz de confusión como imagen")
def confusion_matrix_image(model_state: ModelState = Depends(get_model_state)):
    path = model_state.model_dir / CONFUSION_MATRIX_FILENAME
    if not path.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Imagen no generada.")
    return FileResponse(path, media_type="image/png")
