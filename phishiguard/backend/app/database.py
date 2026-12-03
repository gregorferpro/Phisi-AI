"""Conexión a SQLite mediante SQLAlchemy."""

from collections.abc import Iterator
from pathlib import Path

from fastapi import Request
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker


class Base(DeclarativeBase):
    pass


def create_session_factory(database_url: str) -> tuple[Engine, sessionmaker[Session]]:
    connect_args = {}
    if database_url.startswith("sqlite"):
        connect_args["check_same_thread"] = False
        db_path = database_url.removeprefix("sqlite:///")
        if db_path and db_path != ":memory:":
            Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    engine = create_engine(database_url, connect_args=connect_args)
    session_factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    return engine, session_factory


# Columnas añadidas después de crear cada tabla: se agregan a bases de datos existentes.
_ADDED_COLUMNS = {
    "analyses": {
        "source": "VARCHAR(20) NOT NULL DEFAULT 'manual'",
        "message_id": "VARCHAR(500)",
        "user_id": "INTEGER",
        "language": "VARCHAR(15)",
        "provenance": "TEXT",
    },
    "gmail_accounts": {
        "scopes": "TEXT NOT NULL DEFAULT ''",
        "user_id": "INTEGER",
    },
    "sent_messages": {
        "user_id": "INTEGER",
    },
}


def init_db(engine: Engine) -> None:
    import app.models  # noqa: F401  (registra todas las tablas en Base.metadata)

    Base.metadata.create_all(engine)
    inspector = inspect(engine)
    with engine.begin() as connection:
        # Versión anterior: contraseñas de aplicación de Gmail. Se eliminan al pasar a OAuth.
        connection.execute(text("DROP TABLE IF EXISTS mailbox_accounts"))
        for table, columns in _ADDED_COLUMNS.items():
            existing = {column["name"] for column in inspector.get_columns(table)}
            for name, definition in columns.items():
                if name not in existing:
                    connection.execute(text(f"ALTER TABLE {table} ADD COLUMN {name} {definition}"))
    _backfill_languages(engine)


def _backfill_languages(engine: Engine) -> None:
    """Detecta el idioma de los análisis guardados antes de existir la columna 'language'."""
    from app.ml.language import detect_language
    from app.ml.preprocessing import build_model_input

    with engine.begin() as connection:
        rows = connection.execute(text("SELECT id, subject, body FROM analyses WHERE language IS NULL")).all()
        for row_id, subject, body in rows:
            language = detect_language(build_model_input(subject, body))
            connection.execute(text("UPDATE analyses SET language = :l WHERE id = :i"), {"l": language, "i": row_id})


def get_db(request: Request) -> Iterator[Session]:
    db = request.app.state.session_factory()
    try:
        yield db
    finally:
        db.close()
