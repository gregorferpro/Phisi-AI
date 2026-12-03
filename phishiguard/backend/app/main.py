"""
PhishiGuard API.

Ejecutar desde la carpeta backend:
    uvicorn app.main:app --reload
Documentación Swagger: http://localhost:8000/docs
"""

import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app import __version__
from app.config import Settings, load_settings
from app.database import create_session_factory, init_db
from app.dependencies import require_user
from app.routers import analyses, analyze, auth, compose, health, mailbox, model, setup, stats
from app.services.auth_service import LoginThrottle
from app.services.mailbox_account_service import linked_user_ids
from app.services.provenance_service import Lookups
from app.services.setup_service import effective_settings
from app.services.user_service import ensure_admin
from app.services.google_client import OAuthStateStore, urllib_transport
from app.services.mailbox_service import MailboxError, MailboxNotLinkedError, sync_mailbox
from app.services.model_service import load_model_state

logger = logging.getLogger("phishiguard")


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or load_settings()
    logging.basicConfig(level=settings.log_level, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    async def periodic_mailbox_sync(app: FastAPI):
        while True:
            await asyncio.sleep(settings.mailbox_sync_interval_minutes * 60)
            if app.state.model_state.predictor is None:
                continue
            with app.state.session_factory() as db:
                current = effective_settings(settings, db)
                user_ids = linked_user_ids(db)
            for user_id in user_ids:
                try:
                    app.state.mailbox_last_sync[user_id] = await asyncio.to_thread(
                        sync_mailbox, app.state.session_factory, app.state.model_state.predictor,
                        current, app.state.google_transport, user_id, app.state.lookups,
                    )
                    app.state.mailbox_last_error.pop(user_id, None)
                except MailboxNotLinkedError:
                    continue
                except MailboxError as error:
                    app.state.mailbox_last_error[user_id] = str(error)
                    logger.warning("Sincronización automática fallida (usuario %s): %s", user_id, error)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        engine, session_factory = create_session_factory(settings.database_url)
        init_db(engine)
        with session_factory() as db:
            ensure_admin(db, settings)
        app.state.session_factory = session_factory
        app.state.model_state = load_model_state(settings.model_dir)
        # Última sincronización y último error de Gmail, por usuario
        app.state.mailbox_last_sync = {}
        app.state.mailbox_last_error = {}
        task = None
        if settings.mailbox_sync_interval_minutes > 0:
            task = asyncio.create_task(periodic_mailbox_sync(app))
        yield
        if task:
            task.cancel()
        engine.dispose()

    app = FastAPI(
        title="PhishiGuard API",
        description="Detección de correos phishing mediante TF-IDF y aprendizaje automático supervisado.",
        version=__version__,
        lifespan=lifespan,
    )
    app.state.settings = settings
    app.state.google_transport = urllib_transport
    app.state.oauth_states = OAuthStateStore()
    app.state.lookups = Lookups(enabled=settings.external_lookups)
    app.state.login_throttle = LoginThrottle()

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["GET", "POST", "DELETE"],
        allow_headers=["Content-Type", "Authorization"],
    )

    @app.exception_handler(RequestValidationError)
    async def validation_handler(_request: Request, exc: RequestValidationError):
        # No se devuelve el valor recibido para no reflejar el contenido del correo.
        errors = [
            {
                "field": ".".join(str(part) for part in error["loc"] if part not in ("body", "query")) or None,
                "message": str(error["msg"]).removeprefix("Value error, "),
            }
            for error in exc.errors()
        ]
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content={"detail": errors[0]["message"] if errors else "Datos no válidos.", "errors": errors},
        )

    @app.exception_handler(Exception)
    async def unhandled_handler(_request: Request, exc: Exception):
        logger.error("Error no controlado: %s", type(exc).__name__)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": "Error interno del servidor."},
        )

    # Públicas: estado del servicio, inicio de sesión y retorno desde Google. El resto requiere un token válido.
    app.include_router(health.router)
    app.include_router(auth.router)
    app.include_router(mailbox.public_router)
    for router in (analyze.router, analyses.router, stats.router, model.router, mailbox.router, compose.router, setup.router):
        app.include_router(router, dependencies=[Depends(require_user)])
    return app


app = create_app()
