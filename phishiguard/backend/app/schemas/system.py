from typing import Any

from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str
    version: str
    database: str
    model_loaded: bool
    model_name: str | None
    model_error: str | None
    store_email_body_default: bool


class ModelInfoResponse(BaseModel):
    loaded: bool
    error: str | None
    metadata: dict[str, Any] | None
    decision_threshold: float
    risk_thresholds: dict[str, float]


class ModelMetricsResponse(BaseModel):
    evaluation: dict[str, Any]
    training: dict[str, Any] | None
    dataset: dict[str, Any] | None
