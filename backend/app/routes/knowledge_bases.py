from __future__ import annotations

from fastapi import APIRouter, Depends, File, Response, UploadFile, status
from sqlalchemy.orm import Session

from app.db import get_db
from app.rag_service import (
    create_knowledge_base,
    create_upload_document,
    create_web_document,
    delete_knowledge_base,
    get_knowledge_base,
    list_documents,
    list_knowledge_bases,
    update_knowledge_base,
)
from app.schemas import DocumentPublic, KnowledgeBaseCreate, KnowledgeBasePublic, KnowledgeBaseUpdate, WebImportRequest
from app.security import require_admin, require_admin_or_service_api_key

router = APIRouter(prefix="/knowledge-bases", tags=["knowledge-bases"])


@router.get("", response_model=list[KnowledgeBasePublic])
def index(_: None = Depends(require_admin_or_service_api_key), db: Session = Depends(get_db)):
    return list_knowledge_bases(db)


@router.post("", response_model=KnowledgeBasePublic, status_code=status.HTTP_201_CREATED)
def create(payload: KnowledgeBaseCreate, _: None = Depends(require_admin), db: Session = Depends(get_db)):
    return create_knowledge_base(db, payload)


@router.get("/{knowledge_base_id}", response_model=KnowledgeBasePublic)
def show(knowledge_base_id: str, _: None = Depends(require_admin), db: Session = Depends(get_db)):
    return get_knowledge_base(db, knowledge_base_id)


@router.put("/{knowledge_base_id}", response_model=KnowledgeBasePublic)
def update(
    knowledge_base_id: str, payload: KnowledgeBaseUpdate, _: None = Depends(require_admin), db: Session = Depends(get_db)
):
    return update_knowledge_base(db, knowledge_base_id, payload)


@router.delete(
    "/{knowledge_base_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    response_model=None,
)
def destroy(knowledge_base_id: str, _: None = Depends(require_admin), db: Session = Depends(get_db)):
    delete_knowledge_base(db, knowledge_base_id)


@router.get("/{knowledge_base_id}/documents", response_model=list[DocumentPublic])
def documents(knowledge_base_id: str, _: None = Depends(require_admin), db: Session = Depends(get_db)):
    return list_documents(db, knowledge_base_id)


@router.post("/{knowledge_base_id}/documents/upload", response_model=DocumentPublic, status_code=status.HTTP_201_CREATED)
def upload_document(
    knowledge_base_id: str,
    _: None = Depends(require_admin),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    document, _task = create_upload_document(db, knowledge_base_id, file)
    return document


@router.post("/{knowledge_base_id}/documents/web", response_model=DocumentPublic, status_code=status.HTTP_201_CREATED)
def web_document(
    knowledge_base_id: str, payload: WebImportRequest, _: None = Depends(require_admin), db: Session = Depends(get_db)
):
    document, _task = create_web_document(db, knowledge_base_id, payload.url, payload.title)
    return document
