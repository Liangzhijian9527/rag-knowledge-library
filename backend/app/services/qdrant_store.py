from __future__ import annotations

from qdrant_client import QdrantClient
from qdrant_client.http import models as qmodels

from app.config import settings
from app.models import Document, DocumentChunk


def get_qdrant_client() -> QdrantClient:
    return QdrantClient(url=settings.qdrant_url)


def ensure_collection(vector_size: int) -> None:
    client = get_qdrant_client()
    existing = [collection.name for collection in client.get_collections().collections]
    if settings.qdrant_collection in existing:
        return
    client.create_collection(
        collection_name=settings.qdrant_collection,
        vectors_config=qmodels.VectorParams(size=vector_size, distance=qmodels.Distance.COSINE),
    )


def upsert_chunks(document: Document, chunks: list[DocumentChunk], vectors: list[list[float]]) -> None:
    if not chunks or not vectors:
        return
    ensure_collection(len(vectors[0]))
    points = []
    for chunk, vector in zip(chunks, vectors, strict=False):
        points.append(
            qmodels.PointStruct(
                id=chunk.qdrant_point_id,
                vector=vector,
                payload={
                    "chunk_id": chunk.id,
                    "document_id": document.id,
                    "knowledge_base_id": document.knowledge_base_id,
                    "document_title": document.title,
                    "source_type": document.source_type,
                    "source_url": document.source_url,
                    "page": chunk.page,
                    "heading": chunk.heading,
                    "content": chunk.content,
                },
            )
        )
    get_qdrant_client().upsert(collection_name=settings.qdrant_collection, points=points)


def delete_document_points(document_id: str) -> None:
    get_qdrant_client().delete(
        collection_name=settings.qdrant_collection,
        points_selector=qmodels.FilterSelector(
            filter=qmodels.Filter(
                must=[
                    qmodels.FieldCondition(
                        key="document_id",
                        match=qmodels.MatchValue(value=document_id),
                    )
                ]
            )
        ),
    )


def delete_knowledge_base_points(knowledge_base_id: str) -> None:
    get_qdrant_client().delete(
        collection_name=settings.qdrant_collection,
        points_selector=qmodels.FilterSelector(
            filter=qmodels.Filter(
                must=[
                    qmodels.FieldCondition(
                        key="knowledge_base_id",
                        match=qmodels.MatchValue(value=knowledge_base_id),
                    )
                ]
            )
        ),
    )


def search_chunks(knowledge_base_id: str, vector: list[float], top_k: int) -> list[dict]:
    ensure_collection(len(vector))
    results = get_qdrant_client().search(
        collection_name=settings.qdrant_collection,
        query_vector=vector,
        limit=top_k,
        query_filter=qmodels.Filter(
            must=[
                qmodels.FieldCondition(
                    key="knowledge_base_id",
                    match=qmodels.MatchValue(value=knowledge_base_id),
                )
            ]
        ),
        with_payload=True,
    )
    return [
        {
            "score": float(item.score),
            "payload": item.payload or {},
        }
        for item in results
    ]
