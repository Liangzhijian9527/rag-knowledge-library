from types import SimpleNamespace


def test_delete_document_removes_qdrant_points_before_database_delete(monkeypatch):
    from app import rag_service

    document = SimpleNamespace(id="doc_1")
    calls = []

    class FakeDb:
        def get(self, _model, document_id):
            assert document_id == "doc_1"
            return document

        def delete(self, value):
            calls.append(("db_delete", value.id))

        def commit(self):
            calls.append(("commit", None))

    monkeypatch.setattr(rag_service, "delete_document_points", lambda document_id: calls.append(("qdrant", document_id)))

    rag_service.delete_document(FakeDb(), "doc_1")

    assert calls == [("qdrant", "doc_1"), ("db_delete", "doc_1"), ("commit", None)]


def test_search_filters_deleted_document_hits(monkeypatch):
    from app import rag_service
    from app.schemas import SearchRequest

    class FakeDb:
        def get(self, model, item_id):
            if item_id == "kb_1":
                return SimpleNamespace(id="kb_1")
            if item_id == "doc_live":
                return SimpleNamespace(id="doc_live")
            return None

    monkeypatch.setattr(rag_service, "get_app_settings", lambda _db: SimpleNamespace())
    monkeypatch.setattr(rag_service, "embed_texts", lambda _texts, _settings: [[0.1, 0.2]])
    monkeypatch.setattr(
        rag_service,
        "search_chunks",
        lambda _kb_id, _query_vector, _top_k: [
            {
                "score": 0.9,
                "payload": {
                    "chunk_id": "chunk_deleted",
                    "document_id": "doc_deleted",
                    "document_title": "Deleted",
                    "source_type": "web",
                    "content": "stale",
                },
            },
            {
                "score": 0.8,
                "payload": {
                    "chunk_id": "chunk_live",
                    "document_id": "doc_live",
                    "document_title": "Live",
                    "source_type": "web",
                    "content": "fresh",
                },
            },
        ],
    )

    response = rag_service.search(FakeDb(), SearchRequest(query="hello", knowledge_base_id="kb_1", top_k=5))

    assert [result.document_id for result in response.results] == ["doc_live"]

