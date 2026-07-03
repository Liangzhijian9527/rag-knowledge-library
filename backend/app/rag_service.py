from __future__ import annotations

from pathlib import Path

from fastapi import HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.models import Document, DocumentChunk, IngestionTask, KnowledgeBase
from app.schemas import (
    DocumentContentChunk,
    DocumentContentResponse,
    KnowledgeBaseCreate,
    KnowledgeBaseUpdate,
    SearchRequest,
    SearchResponse,
    SearchResult,
)
from app.services.embedding import embed_texts
from app.services.ids import new_id
from app.services.parsers import parse_pdf
from app.services.qdrant_store import delete_document_points, delete_knowledge_base_points, search_chunks
from app.services.rerank import is_rerank_configured, rerank_documents
from app.settings_service import get_app_settings
from app.tasks import queue_ingestion, safe_filename


def list_knowledge_bases(db: Session) -> list[KnowledgeBase]:
    return list(db.scalars(select(KnowledgeBase).order_by(KnowledgeBase.created_at.desc())))


def create_knowledge_base(db: Session, payload: KnowledgeBaseCreate) -> KnowledgeBase:
    kb = KnowledgeBase(id=new_id("kb"), name=payload.name, description=payload.description)
    db.add(kb)
    db.commit()
    db.refresh(kb)
    return kb


def get_knowledge_base(db: Session, knowledge_base_id: str) -> KnowledgeBase:
    kb = db.get(KnowledgeBase, knowledge_base_id)
    if not kb:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Knowledge base not found")
    return kb


def update_knowledge_base(db: Session, knowledge_base_id: str, payload: KnowledgeBaseUpdate) -> KnowledgeBase:
    kb = get_knowledge_base(db, knowledge_base_id)
    data = payload.model_dump(exclude_unset=True)
    for key, value in data.items():
        if value is not None:
            setattr(kb, key, value)
    db.commit()
    db.refresh(kb)
    return kb


def delete_knowledge_base(db: Session, knowledge_base_id: str) -> None:
    kb = get_knowledge_base(db, knowledge_base_id)
    delete_knowledge_base_points(knowledge_base_id)
    db.delete(kb)
    db.commit()


def list_documents(db: Session, knowledge_base_id: str) -> list[Document]:
    get_knowledge_base(db, knowledge_base_id)
    return list(
        db.scalars(
            select(Document)
            .where(Document.knowledge_base_id == knowledge_base_id)
            .order_by(Document.created_at.desc())
        )
    )


def get_document(db: Session, document_id: str) -> Document:
    document = db.get(Document, document_id)
    if not document:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found")
    return document


def write_web_snapshot(knowledge_base_id: str, document_id: str, content: str) -> str:
    target_dir = Path(settings.storage_dir) / "web" / knowledge_base_id
    target_dir.mkdir(parents=True, exist_ok=True)
    target_path = target_dir / f"{document_id}.txt"
    target_path.write_text(content, encoding="utf-8")
    return str(target_path)


def read_document_source(document: Document) -> tuple[bool, str, str]:
    if document.source_type == "web" and not document.file_path:
        return False, "该历史记录没有保存网页快照", ""
    if not document.file_path:
        return False, "该文档没有可查看的原始内容", ""

    path = Path(document.file_path)
    if not path.exists():
        return False, "原始内容文件不存在", ""

    if document.source_type in {"markdown", "web"}:
        return True, "", path.read_text(encoding="utf-8", errors="ignore")
    if document.source_type == "pdf":
        sections = parse_pdf(str(path))
        content = "\n\n".join(
            f"第 {section.page} 页\n{section.content}" if section.page else section.content for section in sections
        )
        if not content.strip():
            return False, "未解析到可查看的 PDF 文本", ""
        return True, "", content
    return False, "该文档类型暂不支持查看原始内容", ""


def get_document_content(db: Session, document_id: str) -> DocumentContentResponse:
    document = get_document(db, document_id)
    source_available, source_message, source_content = read_document_source(document)
    chunks = sorted(
        list(db.scalars(select(DocumentChunk).where(DocumentChunk.document_id == document.id))),
        key=lambda chunk: chunk.chunk_index,
    )
    return DocumentContentResponse(
        document=document,
        source_available=source_available,
        source_message=source_message,
        source_content=source_content,
        chunks=[
            DocumentContentChunk(
                id=chunk.id,
                chunk_index=chunk.chunk_index,
                heading=chunk.heading,
                page=chunk.page,
                content=chunk.content,
            )
            for chunk in chunks
        ],
    )


def delete_document(db: Session, document_id: str) -> None:
    document = get_document(db, document_id)
    delete_document_points(document.id)
    db.delete(document)
    db.commit()


def create_upload_document(db: Session, knowledge_base_id: str, file: UploadFile) -> tuple[Document, IngestionTask]:
    get_knowledge_base(db, knowledge_base_id)
    filename = safe_filename(file.filename or "document")
    suffix = Path(filename).suffix.lower()
    if suffix == ".pdf":
        source_type = "pdf"
    elif suffix in {".md", ".markdown"}:
        source_type = "markdown"
    else:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only PDF and Markdown files are supported")

    upload_dir = Path(settings.storage_dir) / "uploads" / knowledge_base_id
    upload_dir.mkdir(parents=True, exist_ok=True)
    document_id = new_id("doc")
    target_path = upload_dir / f"{document_id}_{filename}"
    with target_path.open("wb") as out:
        while chunk := file.file.read(1024 * 1024):
            out.write(chunk)

    document = Document(
        id=document_id,
        knowledge_base_id=knowledge_base_id,
        title=Path(filename).stem,
        source_type=source_type,
        file_path=str(target_path),
        status="queued",
    )
    task = IngestionTask(id=new_id("task"), document_id=document.id, status="queued", progress=0)
    db.add_all([document, task])
    db.commit()
    queue_ingestion(document.id, task.id)
    db.refresh(document)
    db.refresh(task)
    return document, task


def create_web_document(db: Session, knowledge_base_id: str, url: str, title: str | None) -> tuple[Document, IngestionTask]:
    get_knowledge_base(db, knowledge_base_id)
    document = Document(
        id=new_id("doc"),
        knowledge_base_id=knowledge_base_id,
        title=title or url,
        source_type="web",
        source_url=url,
        status="queued",
    )
    task = IngestionTask(id=new_id("task"), document_id=document.id, status="queued", progress=0)
    db.add_all([document, task])
    db.commit()
    queue_ingestion(document.id, task.id)
    db.refresh(document)
    db.refresh(task)
    return document, task


def get_task(db: Session, task_id: str) -> IngestionTask:
    task = db.get(IngestionTask, task_id)
    if not task:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Task not found")
    return task


def retry_task(db: Session, task_id: str) -> IngestionTask:
    task = get_task(db, task_id)
    task.status = "queued"
    task.progress = 0
    task.error_message = ""
    task.document.status = "queued"
    task.document.error_message = ""
    db.commit()
    queue_ingestion(task.document_id, task.id)
    db.refresh(task)
    return task


def search(db: Session, payload: SearchRequest) -> SearchResponse:
    get_knowledge_base(db, payload.knowledge_base_id)
    app_settings = get_app_settings(db)
    query_vector = embed_texts([payload.query], app_settings)[0]
    hits = search_chunks(payload.knowledge_base_id, query_vector, payload.top_k)
    results = []
    for hit in hits:
        source = hit["payload"]
        document_id = str(source.get("document_id", ""))
        if not document_id or not db.get(Document, document_id):
            continue
        results.append(
            SearchResult(
                chunk_id=str(source.get("chunk_id", "")),
                document_id=document_id,
                document_title=str(source.get("document_title", "")),
                source_type=str(source.get("source_type", "")),
                source_url=source.get("source_url"),
                page=source.get("page"),
                score=hit["score"],
                vector_score=hit["score"],
                content=str(source.get("content", "")),
            )
        )
        if len(results) >= payload.top_k:
            break
    if is_rerank_configured(app_settings) and results:
        rerank_items = rerank_documents(payload.query, [result.content for result in results], app_settings)
        indexed_results = {index: result for index, result in enumerate(results)}
        reranked_results = []
        for item in sorted(rerank_items, key=lambda value: value.score, reverse=True):
            result = indexed_results.get(item.index)
            if not result:
                continue
            result.rerank_score = item.score
            result.score = item.score
            reranked_results.append(result)
        results = reranked_results[: payload.top_k]
    return SearchResponse(query=payload.query, knowledge_base_id=payload.knowledge_base_id, results=results)
