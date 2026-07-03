from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    username: str
    password: str


class AuthUser(BaseModel):
    username: str
    role: str = "admin"


class KnowledgeBaseCreate(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    description: str = ""


class KnowledgeBaseUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=160)
    description: Optional[str] = None


class KnowledgeBasePublic(BaseModel):
    id: str
    name: str
    description: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class WebImportRequest(BaseModel):
    url: str = Field(min_length=1, max_length=1000)
    title: Optional[str] = Field(default=None, max_length=300)


class DocumentPublic(BaseModel):
    id: str
    knowledge_base_id: str
    title: str
    source_type: str
    source_url: Optional[str]
    status: str
    error_message: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class DocumentContentChunk(BaseModel):
    id: str
    chunk_index: int
    heading: Optional[str] = None
    page: Optional[int] = None
    content: str


class DocumentContentResponse(BaseModel):
    document: DocumentPublic
    source_available: bool
    source_message: str = ""
    source_content: str = ""
    chunks: list[DocumentContentChunk]


class TaskPublic(BaseModel):
    id: str
    document_id: str
    status: str
    progress: int
    error_message: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class SearchRequest(BaseModel):
    query: str = Field(min_length=1)
    knowledge_base_id: str
    top_k: int = Field(default=5, ge=1, le=20)


class SearchResult(BaseModel):
    chunk_id: str
    document_id: str
    document_title: str
    source_type: str
    source_url: Optional[str] = None
    page: Optional[int] = None
    score: float
    vector_score: float
    rerank_score: Optional[float] = None
    content: str


class SearchResponse(BaseModel):
    query: str
    knowledge_base_id: str
    results: list[SearchResult]


class DebugSearchResponse(SearchResponse):
    embedding_model: str
    qdrant_collection: str


class SettingsPublic(BaseModel):
    embedding_base_url: str
    embedding_model: str
    embedding_dimensions: int
    chunk_size: int
    chunk_overlap: int
    has_embedding_api_key: bool
    has_rag_api_key: bool
    rerank_enabled: bool
    rerank_base_url: str
    rerank_model: str
    has_rerank_api_key: bool


class SettingsUpdate(BaseModel):
    embedding_base_url: Optional[str] = None
    embedding_api_key: Optional[str] = None
    embedding_model: Optional[str] = None
    embedding_dimensions: Optional[int] = Field(default=None, ge=1)
    chunk_size: Optional[int] = Field(default=None, ge=100)
    chunk_overlap: Optional[int] = Field(default=None, ge=0)
    rag_api_key: Optional[str] = None
    rerank_enabled: Optional[bool] = None
    rerank_base_url: Optional[str] = None
    rerank_api_key: Optional[str] = None
    rerank_model: Optional[str] = None


class EmbeddingTestResponse(BaseModel):
    ok: bool
    base_url: str
    model: str
    configured_dimensions: int
    actual_dimensions: Optional[int] = None
    error_message: str = ""


class RerankTestResponse(BaseModel):
    ok: bool
    base_url: str
    model: str
    returned_results: int = 0
    error_message: str = ""
