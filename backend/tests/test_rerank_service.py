from types import SimpleNamespace

import pytest


def make_settings(**overrides):
    data = {
        "rerank_enabled": True,
        "rerank_base_url": "https://rerank.example.test",
        "rerank_api_key": "secret",
        "rerank_model": "rerank-model",
    }
    data.update(overrides)
    return SimpleNamespace(**data)


def test_rerank_results_orders_by_rerank_score_and_preserves_vector_score(monkeypatch):
    from app import rag_service
    from app.schemas import SearchRequest

    rerank_inputs = []

    class FakeDb:
        def get(self, _model, item_id):
            return SimpleNamespace(id=item_id)

    def fake_rerank(query, documents, app_settings):
        rerank_inputs.append((query, documents, app_settings.rerank_model))
        return [
            SimpleNamespace(index=1, score=0.95),
            SimpleNamespace(index=0, score=0.2),
        ]

    monkeypatch.setattr(rag_service, "get_app_settings", lambda _db: make_settings())
    monkeypatch.setattr(rag_service, "embed_texts", lambda _texts, _settings: [[0.1, 0.2]])
    monkeypatch.setattr(rag_service, "rerank_documents", fake_rerank)
    monkeypatch.setattr(
        rag_service,
        "search_chunks",
        lambda _kb_id, _query_vector, top_k: [
            {
                "score": 0.7,
                "payload": {
                    "chunk_id": "chunk_1",
                    "document_id": "doc_1",
                    "document_title": "One",
                    "source_type": "markdown",
                    "content": "first",
                },
            },
            {
                "score": 0.6,
                "payload": {
                    "chunk_id": "chunk_2",
                    "document_id": "doc_2",
                    "document_title": "Two",
                    "source_type": "markdown",
                    "content": "second",
                },
            },
        ][:top_k],
    )

    response = rag_service.search(FakeDb(), SearchRequest(query="question", knowledge_base_id="kb_1", top_k=2))

    assert rerank_inputs == [("question", ["first", "second"], "rerank-model")]
    assert [result.chunk_id for result in response.results] == ["chunk_2", "chunk_1"]
    assert response.results[0].score == 0.95
    assert response.results[0].rerank_score == 0.95
    assert response.results[0].vector_score == 0.6
    assert response.results[1].score == 0.2


def test_rerank_disabled_keeps_vector_score(monkeypatch):
    from app import rag_service
    from app.schemas import SearchRequest

    class FakeDb:
        def get(self, _model, item_id):
            return SimpleNamespace(id=item_id)

    def fail_if_called(*_args, **_kwargs):
        raise AssertionError("rerank should not be called")

    monkeypatch.setattr(rag_service, "get_app_settings", lambda _db: make_settings(rerank_enabled=False))
    monkeypatch.setattr(rag_service, "embed_texts", lambda _texts, _settings: [[0.1, 0.2]])
    monkeypatch.setattr(rag_service, "rerank_documents", fail_if_called)
    monkeypatch.setattr(
        rag_service,
        "search_chunks",
        lambda _kb_id, _query_vector, _top_k: [
            {
                "score": 0.7,
                "payload": {
                    "chunk_id": "chunk_1",
                    "document_id": "doc_1",
                    "document_title": "One",
                    "source_type": "markdown",
                    "content": "first",
                },
            }
        ],
    )

    response = rag_service.search(FakeDb(), SearchRequest(query="question", knowledge_base_id="kb_1", top_k=1))

    assert response.results[0].score == 0.7
    assert response.results[0].vector_score == 0.7
    assert response.results[0].rerank_score is None


def test_rerank_diagnostic_converts_404_to_readable_failure(monkeypatch):
    from app.services import rerank

    def fail_rerank(_query, _documents, _settings):
        raise RuntimeError("Error code: 404")

    monkeypatch.setattr(rerank, "rerank_documents", fail_rerank)

    result = rerank.test_rerank_connection(make_settings())

    assert result.ok is False
    assert result.error_message == "Rerank failed: model endpoint returned 404"


def test_rerank_requires_configuration():
    from app.services.rerank import is_rerank_configured

    assert is_rerank_configured(make_settings()) is True
    assert is_rerank_configured(make_settings(rerank_api_key="")) is False


def test_rerank_uses_dashscope_native_endpoint_and_output_results(monkeypatch):
    from app.services import rerank

    captured = {}

    class FakeResponse:
        def raise_for_status(self):
            return None

        def json(self):
            return {
                "output": {
                    "results": [
                        {"index": 1, "relevance_score": 0.8},
                        {"index": 0, "relevance_score": 0.3},
                    ]
                }
            }

    def fake_post(url, headers, json, timeout):
        captured["url"] = url
        captured["json"] = json
        return FakeResponse()

    monkeypatch.setattr(rerank.httpx, "post", fake_post)

    results = rerank.rerank_documents(
        "query",
        ["first", "second"],
        make_settings(rerank_base_url="https://dashscope.aliyuncs.com/compatible-mode/v1"),
    )

    assert captured["url"] == "https://dashscope.aliyuncs.com/api/v1/services/rerank/text-rerank/text-rerank"
    assert captured["json"] == {
        "model": "rerank-model",
        "input": {"query": "query", "documents": ["first", "second"]},
        "parameters": {"return_documents": False},
    }
    assert [(item.index, item.score) for item in results] == [(1, 0.8), (0, 0.3)]
