from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from app.schemas import SearchRequest


def make_settings(**overrides):
    data = {
        "embedding_base_url": "https://example.test/v1",
        "embedding_api_key": "secret",
        "embedding_model": "text-embedding-3-small",
        "embedding_dimensions": 1536,
        "chunk_size": 1000,
        "chunk_overlap": 150,
        "rag_api_key": "rag-key",
    }
    data.update(overrides)
    return SimpleNamespace(**data)


def test_embedding_diagnostic_reports_actual_vector_dimension(monkeypatch):
    from app.services import embedding

    monkeypatch.setattr(embedding, "embed_texts", lambda texts, app_settings: [[0.1, 0.2, 0.3]])

    result = embedding.test_embedding_connection(make_settings())

    assert result.ok is True
    assert result.model == "text-embedding-3-small"
    assert result.base_url == "https://example.test/v1"
    assert result.configured_dimensions == 1536
    assert result.actual_dimensions == 3
    assert result.error_message == ""


def test_embedding_diagnostic_converts_404_to_readable_failure(monkeypatch):
    from app.services import embedding

    def fail_embed(_texts, _app_settings):
        raise RuntimeError("Error code: 404 - model not found")

    monkeypatch.setattr(embedding, "embed_texts", fail_embed)

    result = embedding.test_embedding_connection(make_settings())

    assert result.ok is False
    assert result.actual_dimensions is None
    assert result.error_message == "Embedding failed: model endpoint returned 404"


def test_embed_texts_batches_requests_to_respect_provider_limits(monkeypatch):
    from app.services import embedding

    calls = []

    class FakeEmbeddings:
        def create(self, model, input):
            calls.append(list(input))
            start = len(calls) * 100
            data = [SimpleNamespace(embedding=[float(start + index)]) for index, _text in enumerate(input)]
            return SimpleNamespace(data=data)

    class FakeOpenAI:
        def __init__(self, api_key, base_url):
            self.embeddings = FakeEmbeddings()

    monkeypatch.setattr(embedding, "OpenAI", FakeOpenAI)

    vectors = embedding.embed_texts([f"text {index}" for index in range(25)], make_settings())

    assert [len(call) for call in calls] == [10, 10, 5]
    assert vectors == [
        *[[float(100 + index)] for index in range(10)],
        *[[float(200 + index)] for index in range(10)],
        *[[float(300 + index)] for index in range(5)],
    ]


def test_debug_search_converts_embedding_failure_to_http_error(monkeypatch):
    from app.routes import search as search_routes
    from app.services.embedding import EmbeddingServiceError

    def fail_search(_db, _payload):
        raise EmbeddingServiceError("Embedding failed: model endpoint returned 404")

    monkeypatch.setattr(search_routes, "search", fail_search)

    with pytest.raises(HTTPException) as exc_info:
        search_routes.route_debug_search(
            SearchRequest(query="hello", knowledge_base_id="kb_1", top_k=5),
            None,
            object(),
        )

    assert exc_info.value.status_code == 502
    assert exc_info.value.detail == "Embedding failed: model endpoint returned 404"


def test_search_converts_embedding_failure_to_http_error(monkeypatch):
    from app.routes import search as search_routes
    from app.services.embedding import EmbeddingServiceError

    def fail_search(_db, _payload):
        raise EmbeddingServiceError("Embedding failed: model endpoint returned 404")

    monkeypatch.setattr(search_routes, "search", fail_search)

    with pytest.raises(HTTPException) as exc_info:
        search_routes.route_search(
            SearchRequest(query="hello", knowledge_base_id="kb_1", top_k=5),
            None,
            object(),
        )

    assert exc_info.value.status_code == 502
    assert exc_info.value.detail == "Embedding failed: model endpoint returned 404"
