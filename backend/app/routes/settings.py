from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import get_db
from app.schemas import EmbeddingTestResponse, RerankTestResponse, SettingsPublic, SettingsUpdate
from app.security import require_admin
from app.services.embedding import test_embedding_connection
from app.services.rerank import test_rerank_connection
from app.settings_service import get_app_settings, settings_to_public, update_app_settings

router = APIRouter(prefix="/settings", tags=["settings"], dependencies=[Depends(require_admin)])


@router.get("", response_model=SettingsPublic)
def show(db: Session = Depends(get_db)):
    return settings_to_public(get_app_settings(db))


@router.put("", response_model=SettingsPublic)
def update(payload: SettingsUpdate, db: Session = Depends(get_db)):
    return update_app_settings(db, payload)


@router.post("/test-embedding", response_model=EmbeddingTestResponse)
def test_embedding(db: Session = Depends(get_db)):
    return test_embedding_connection(get_app_settings(db))


@router.post("/test-rerank", response_model=RerankTestResponse)
def test_rerank(db: Session = Depends(get_db)):
    return test_rerank_connection(get_app_settings(db))
