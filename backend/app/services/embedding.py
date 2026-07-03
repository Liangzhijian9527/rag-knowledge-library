from __future__ import annotations

from dataclasses import dataclass

from openai import OpenAI

from app.config import settings
from app.models import AppSettings

EMBEDDING_BATCH_SIZE = 10


class EmbeddingServiceError(RuntimeError):
    pass


@dataclass
class EmbeddingDiagnostic:
    ok: bool
    base_url: str
    model: str
    configured_dimensions: int
    actual_dimensions: int | None
    error_message: str = ""


def normalize_embedding_error(exc: Exception) -> str:
    message = str(exc).strip() or exc.__class__.__name__
    if message.startswith("Embedding failed:"):
        return message
    lower_message = message.lower()
    if "404" in lower_message:
        return "Embedding failed: model endpoint returned 404"
    if "401" in lower_message or "unauthorized" in lower_message:
        return "Embedding failed: API key is invalid or unauthorized"
    if "403" in lower_message or "forbidden" in lower_message:
        return "Embedding failed: API key does not have permission"
    if "timeout" in lower_message:
        return "Embedding failed: request timed out"
    return f"Embedding failed: {message}"


def embed_texts(texts: list[str], app_settings: AppSettings | None = None) -> list[list[float]]:
    if not texts:
        return []
    base_url = app_settings.embedding_base_url if app_settings else settings.embedding_base_url
    api_key = app_settings.embedding_api_key if app_settings else settings.embedding_api_key
    model = app_settings.embedding_model if app_settings else settings.embedding_model
    try:
        client = OpenAI(api_key=api_key or "missing", base_url=base_url)
        vectors: list[list[float]] = []
        for start in range(0, len(texts), EMBEDDING_BATCH_SIZE):
            batch = texts[start : start + EMBEDDING_BATCH_SIZE]
            response = client.embeddings.create(model=model, input=batch)
            vectors.extend(item.embedding for item in response.data)
        return vectors
    except Exception as exc:
        raise EmbeddingServiceError(normalize_embedding_error(exc)) from exc


def test_embedding_connection(app_settings: AppSettings) -> EmbeddingDiagnostic:
    try:
        vectors = embed_texts(["RAG embedding connection test"], app_settings)
    except Exception as exc:
        if isinstance(exc, EmbeddingServiceError):
            message = str(exc)
        else:
            message = normalize_embedding_error(exc)
        return EmbeddingDiagnostic(
            ok=False,
            base_url=app_settings.embedding_base_url,
            model=app_settings.embedding_model,
            configured_dimensions=app_settings.embedding_dimensions,
            actual_dimensions=None,
            error_message=message,
        )
    actual_dimensions = len(vectors[0]) if vectors else 0
    return EmbeddingDiagnostic(
        ok=True,
        base_url=app_settings.embedding_base_url,
        model=app_settings.embedding_model,
        configured_dimensions=app_settings.embedding_dimensions,
        actual_dimensions=actual_dimensions,
    )
