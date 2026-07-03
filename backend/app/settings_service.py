from sqlalchemy.orm import Session
from sqlalchemy import text

from app.config import settings
from app.models import AppSettings
from app.schemas import SettingsPublic, SettingsUpdate


def ensure_app_settings_columns(db: Session) -> None:
    dialect = db.bind.dialect.name if db.bind is not None else ""
    if dialect == "postgresql":
        statements = [
            "ALTER TABLE app_settings ADD COLUMN IF NOT EXISTS rerank_enabled BOOLEAN NOT NULL DEFAULT FALSE",
            "ALTER TABLE app_settings ADD COLUMN IF NOT EXISTS rerank_base_url VARCHAR(1000) NOT NULL DEFAULT ''",
            "ALTER TABLE app_settings ADD COLUMN IF NOT EXISTS rerank_api_key TEXT NOT NULL DEFAULT ''",
            "ALTER TABLE app_settings ADD COLUMN IF NOT EXISTS rerank_model VARCHAR(200) NOT NULL DEFAULT ''",
        ]
    else:
        existing = {
            row[1]
            for row in db.execute(text("PRAGMA table_info(app_settings)")).all()
        }
        statements = []
        if "rerank_enabled" not in existing:
            statements.append("ALTER TABLE app_settings ADD COLUMN rerank_enabled BOOLEAN NOT NULL DEFAULT FALSE")
        if "rerank_base_url" not in existing:
            statements.append("ALTER TABLE app_settings ADD COLUMN rerank_base_url VARCHAR(1000) NOT NULL DEFAULT ''")
        if "rerank_api_key" not in existing:
            statements.append("ALTER TABLE app_settings ADD COLUMN rerank_api_key TEXT NOT NULL DEFAULT ''")
        if "rerank_model" not in existing:
            statements.append("ALTER TABLE app_settings ADD COLUMN rerank_model VARCHAR(200) NOT NULL DEFAULT ''")
    for statement in statements:
        db.execute(text(statement))
    db.commit()


def get_app_settings(db: Session) -> AppSettings:
    app_settings = db.get(AppSettings, 1)
    if app_settings:
        return app_settings
    app_settings = AppSettings(
        id=1,
        embedding_base_url=settings.embedding_base_url,
        embedding_api_key=settings.embedding_api_key,
        embedding_model=settings.embedding_model,
        embedding_dimensions=settings.embedding_dimensions,
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
        rag_api_key=settings.rag_api_key,
        rerank_enabled=settings.rerank_enabled,
        rerank_base_url=settings.rerank_base_url,
        rerank_api_key=settings.rerank_api_key,
        rerank_model=settings.rerank_model,
    )
    db.add(app_settings)
    db.commit()
    db.refresh(app_settings)
    return app_settings


def settings_to_public(app_settings: AppSettings) -> SettingsPublic:
    return SettingsPublic(
        embedding_base_url=app_settings.embedding_base_url,
        embedding_model=app_settings.embedding_model,
        embedding_dimensions=app_settings.embedding_dimensions,
        chunk_size=app_settings.chunk_size,
        chunk_overlap=app_settings.chunk_overlap,
        has_embedding_api_key=bool(app_settings.embedding_api_key),
        has_rag_api_key=bool(app_settings.rag_api_key),
        rerank_enabled=bool(app_settings.rerank_enabled),
        rerank_base_url=app_settings.rerank_base_url,
        rerank_model=app_settings.rerank_model,
        has_rerank_api_key=bool(app_settings.rerank_api_key),
    )


def update_app_settings(db: Session, payload: SettingsUpdate) -> SettingsPublic:
    app_settings = get_app_settings(db)
    data = payload.model_dump(exclude_unset=True)
    for key, value in data.items():
        if value is not None:
            setattr(app_settings, key, value)
    if app_settings.chunk_overlap >= app_settings.chunk_size:
        app_settings.chunk_overlap = max(0, app_settings.chunk_size // 5)
    db.commit()
    db.refresh(app_settings)
    return settings_to_public(app_settings)
