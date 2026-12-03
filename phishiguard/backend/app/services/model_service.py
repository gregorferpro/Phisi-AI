"""Estado del modelo cargado al iniciar la API (se carga una vez, no por cada análisis)."""

import logging
from dataclasses import dataclass
from pathlib import Path

from app.ml.model_store import ModelIntegrityError, ModelUnavailableError
from app.ml.predictor import PhishingPredictor

logger = logging.getLogger("phishiguard.model")


@dataclass
class ModelState:
    model_dir: Path
    predictor: PhishingPredictor | None = None
    error: str | None = None

    @property
    def loaded(self) -> bool:
        return self.predictor is not None


def load_model_state(model_dir: Path) -> ModelState:
    state = ModelState(model_dir=model_dir)
    try:
        state.predictor = PhishingPredictor.from_directory(model_dir)
        logger.info("Modelo cargado: %s", state.predictor.model_name)
    except (ModelUnavailableError, ModelIntegrityError) as error:
        state.error = str(error)
        logger.warning("Modelo no disponible: %s", error)
    except Exception as error:  # archivo corrupto o incompatible
        state.error = "No se pudo cargar el modelo (archivo incompatible o dañado)."
        logger.error("Error al cargar el modelo: %s", type(error).__name__)
    return state
