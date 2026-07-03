from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.db import get_db
from app.rag_service import delete_document, get_document, get_document_content
from app.schemas import DocumentContentResponse, DocumentPublic
from app.security import require_admin

router = APIRouter(prefix="/documents", tags=["documents"], dependencies=[Depends(require_admin)])


@router.get("/{document_id}", response_model=DocumentPublic)
def show(document_id: str, db: Session = Depends(get_db)):
    return get_document(db, document_id)


@router.get("/{document_id}/content", response_model=DocumentContentResponse)
def content(document_id: str, db: Session = Depends(get_db)):
    return get_document_content(db, document_id)


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT, response_class=Response, response_model=None)
def destroy(document_id: str, db: Session = Depends(get_db)):
    delete_document(db, document_id)
