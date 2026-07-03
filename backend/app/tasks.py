from __future__ import annotations

from pathlib import Path

from sqlalchemy import delete

from app.celery_app import celery_app
from app.db import SessionLocal
from app.models import Document, DocumentChunk, IngestionTask
from app.services.chunking import chunk_sections
from app.services.embedding import embed_texts, normalize_embedding_error
from app.services.ids import new_id, new_uuid
from app.services.parsers import parse_markdown, parse_pdf, parse_web
from app.services.qdrant_store import upsert_chunks
from app.settings_service import get_app_settings


def stage_error_message(stage: str, exc: Exception) -> str:
    if stage == "Embedding":
        return normalize_embedding_error(exc)
    message = str(exc).strip() or exc.__class__.__name__
    if stage == "Web fetch" and "404" in message:
        return "Web fetch failed: URL returned 404"
    return f"{stage} failed: {message}"


@celery_app.task(name="app.tasks.ingest_document")
def ingest_document(document_id: str, task_id: str) -> None:
    with SessionLocal() as db:
        task = db.get(IngestionTask, task_id)
        document = db.get(Document, document_id)
        if not task or not document:
            return
        try:
            task.status = "processing"
            task.progress = 5
            document.status = "processing"
            db.commit()

            app_settings = get_app_settings(db)
            try:
                if document.source_type == "pdf":
                    sections = parse_pdf(document.file_path or "")
                elif document.source_type == "markdown":
                    sections = parse_markdown(document.file_path or "")
                elif document.source_type == "web":
                    title, sections = parse_web(document.source_url or "")
                    if not document.title or document.title == document.source_url:
                        document.title = title
                    if sections:
                        from app.rag_service import write_web_snapshot

                        document.file_path = write_web_snapshot(
                            document.knowledge_base_id, document.id, sections[0].content
                        )
                else:
                    raise ValueError(f"Unsupported source type: {document.source_type}")
            except Exception as exc:
                stage = "Web fetch" if document.source_type == "web" else "Document parse"
                raise RuntimeError(stage_error_message(stage, exc)) from exc

            task.progress = 25
            db.execute(delete(DocumentChunk).where(DocumentChunk.document_id == document.id))
            parsed_chunks = chunk_sections(sections, app_settings.chunk_size, app_settings.chunk_overlap)
            if not parsed_chunks:
                raise RuntimeError("No text extracted")
            chunks: list[DocumentChunk] = []
            for index, parsed in enumerate(parsed_chunks):
                chunk = DocumentChunk(
                    id=new_id("chunk"),
                    knowledge_base_id=document.knowledge_base_id,
                    document_id=document.id,
                    content=parsed.content,
                    chunk_index=index,
                    page=parsed.page,
                    heading=parsed.heading,
                    qdrant_point_id=new_uuid(),
                )
                db.add(chunk)
                chunks.append(chunk)
            db.commit()

            task.progress = 55
            try:
                vectors = embed_texts([chunk.content for chunk in chunks], app_settings)
            except Exception as exc:
                raise RuntimeError(stage_error_message("Embedding", exc)) from exc
            task.progress = 80
            try:
                upsert_chunks(document, chunks, vectors)
            except Exception as exc:
                raise RuntimeError(stage_error_message("Qdrant upsert", exc)) from exc

            task.status = "completed"
            task.progress = 100
            task.error_message = ""
            document.status = "completed"
            document.error_message = ""
            db.commit()
        except Exception as exc:
            task.status = "failed"
            task.error_message = str(exc)
            document.status = "failed"
            document.error_message = str(exc)
            db.commit()
            raise


def queue_ingestion(document_id: str, task_id: str) -> None:
    ingest_document.delay(document_id, task_id)


def safe_filename(filename: str) -> str:
    return Path(filename).name.replace("/", "_").replace("\\", "_")
