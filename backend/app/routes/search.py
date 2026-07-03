from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.config import settings
from app.db import get_db
from app.rag_service import search
from app.schemas import DebugSearchResponse, SearchRequest, SearchResponse
from app.security import require_admin_or_service_api_key, require_service_api_key
from app.services.embedding import EmbeddingServiceError
from app.services.rerank import RerankServiceError
from app.settings_service import get_app_settings

router = APIRouter(prefix="", tags=["search"])


@router.post("/search", response_model=SearchResponse)
def route_search(payload: SearchRequest, _: None = Depends(require_service_api_key), db: Session = Depends(get_db)):
    return run_search_or_raise(db, payload)


@router.post("/debug-search", response_model=DebugSearchResponse)
def route_debug_search(
    payload: SearchRequest, _: None = Depends(require_admin_or_service_api_key), db: Session = Depends(get_db)
):
    response = run_search_or_raise(db, payload)
    app_settings = get_app_settings(db)
    return DebugSearchResponse(
        query=response.query,
        knowledge_base_id=response.knowledge_base_id,
        results=response.results,
        embedding_model=app_settings.embedding_model,
        qdrant_collection=settings.qdrant_collection,
    )


def run_search_or_raise(db: Session, payload: SearchRequest) -> SearchResponse:
    try:
        return search(db, payload)
    except EmbeddingServiceError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    except RerankServiceError as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=f"Qdrant search failed: {exc}") from exc
